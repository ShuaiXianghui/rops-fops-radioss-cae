#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pure-Python Radioss 2022/2026.1 Binary T01 Parser, CSV Exporter & ROPS Work Integrator.

Decodes big-endian Fortran unformatted binary T01 time-history files:
  - GLOBAL MODEL (IE, KE, Momentum, MASS, DT, RKE, EXT_WORK, HE, CE, CE_NORM, CE_FRIC, W_PLAS)
  - /TH/NODE   (gtype=0)   -> DX, DY, DZ, VX, VY, VZ, AX, AY, AZ
  - /TH/SPRING (gtype=6)   -> FX, FY, FZ, MX, MY, MZ, ... (direct spring forces in kN)
  - /TH/INTER  (gtype=101) -> IMP_FN*/IMP_FT* differentiated via d(IMP)/dt to FNX/FNY/FNZ (kN)
  - /TH/RBODY  (gtype=103) -> IMP_F*/IMP_M* differentiated via d(IMP)/dt to FX/FY/FZ (kN)

Also supports:
  --rops-energy : trapezoidal force-displacement integration W = integral(F du) in Joules (J)
                  with optional PASS/FAIL check against ISO 3471 targets (--target-force / --target-energy).
  --csv         : exports all parsed curves to UTF-8-SIG CSV for Excel / Python plotting.
"""

from __future__ import annotations

import argparse
import csv
import math
import struct
from pathlib import Path
from typing import Dict, List

GLOBAL_VAR_NAMES = [
    "IE", "KE", "XMOM", "YMOM", "ZMOM", "MASS", "DT", "RKE",
    "EXT_WORK", "HE", "CE", "G_VAR12", "CE_NORM", "CE_FRIC", "G_VAR15", "W_PLAS",
]

GROUP_TYPE_MAP = {
    0: ("NODE", ["DX", "DY", "DZ", "VX", "VY", "VZ", "AX", "AY", "AZ"]),
    6: ("SPRING", ["OFF", "FX", "FY", "FZ", "MX", "MY", "MZ", "DX", "DY", "DZ", "RX", "RY", "RZ", "IE", "LENGTH"]),
    101: ("INTER", ["IMP_FNX", "IMP_FNY", "IMP_FNZ", "IMP_FTX", "IMP_FTY", "IMP_FTZ"]),
    103: ("RBODY", ["IMP_FX", "IMP_FY", "IMP_FZ", "IMP_MX", "IMP_MY", "IMP_MZ", "RB_V7", "RB_V8", "RB_V9"]),
}


def diff_impulse(times: List[float], imp: List[float]) -> List[float]:
    n = len(times)
    out = [0.0] * n
    for i in range(1, n):
        dt = times[i] - times[i - 1]
        out[i] = (imp[i] - imp[i - 1]) / dt if dt > 0 else 0.0
    return out


def read_fortran_records(path: Path) -> List[bytes]:
    data = path.read_bytes()
    pos = 0
    recs: List[bytes] = []
    n = len(data)
    while pos + 8 <= n:
        rlen = struct.unpack(">I", data[pos : pos + 4])[0]
        if pos + 8 + rlen > n:
            break
        payload = data[pos + 4 : pos + 4 + rlen]
        rlen2 = struct.unpack(">I", data[pos + 4 + rlen : pos + 8 + rlen])[0]
        if rlen != rlen2:
            break
        recs.append(payload)
        pos += 8 + rlen
    return recs


def parse_t01(path: Path) -> Dict:
    recs = read_fortran_records(path)
    if len(recs) < 5:
        raise ValueError(f"T01 file too short or unsupported: {path}")

    ver = struct.unpack(">i", recs[0][:4])[0]
    run_title = recs[0][4:].decode("ascii", errors="ignore").strip()
    date_info = recs[1].decode("ascii", errors="ignore").strip()
    n_parts, n_mats, n_props, n_subsets, n_th_groups, n_glob_vars = struct.unpack(">6i", recs[2][:24])

    idx = 4
    th_parts = []
    for _ in range(n_parts):
        p_rec = recs[idx]
        idx += 1
        pid = struct.unpack(">i", p_rec[:4])[0]
        pname = p_rec[4:44].decode("ascii", errors="ignore").strip()
        n_pvars = struct.unpack(">i", p_rec[56:60])[0] if len(p_rec) >= 60 else 0
        if n_pvars > 0:
            pv_rec = recs[idx]
            idx += 1
            pvar_ids = struct.unpack(f">{len(pv_rec)//4}i", pv_rec)
            th_parts.append((pid, pname, n_pvars, pvar_ids))
    idx += n_mats + n_props + 2 * n_subsets

    th_groups = []
    for _ in range(n_th_groups):
        g_hdr = recs[idx]
        idx += 1
        gid, gtype, _zero, n_objs, n_vars = struct.unpack(">5i", g_hdr[:20])
        gname = g_hdr[20:].decode("ascii", errors="ignore").strip()
        objs = []
        for _ in range(n_objs):
            o_rec = recs[idx]
            idx += 1
            oid = struct.unpack(">i", o_rec[:4])[0]
            oname = o_rec[4:].decode("ascii", errors="ignore").strip()
            objs.append((oid, oname))
        v_rec = recs[idx]
        idx += 1
        var_ids = struct.unpack(f">{len(v_rec)//4}i", v_rec)

        type_label, default_names = GROUP_TYPE_MAP.get(gtype, (f"TYPE{gtype}", []))
        var_names = [default_names[k] if k < len(default_names) else f"V{var_ids[k]}" for k in range(n_vars)]
        th_groups.append({
            "id": gid, "type_code": gtype, "type": type_label, "name": gname,
            "objects": objs, "n_vars": n_vars, "var_names": var_names,
            "data": {oid: {vn: [] for vn in var_names} for oid, _ in objs},
        })

    times: List[float] = []
    glob_names = [GLOBAL_VAR_NAMES[k] if k < len(GLOBAL_VAR_NAMES) else f"G_VAR{k+1}" for k in range(n_glob_vars)]
    globals_data: Dict[str, List[float]] = {gn: [] for gn in glob_names}
    has_part_rec = 1 if th_parts else 0
    step_stride = 2 + has_part_rec + n_th_groups

    while idx + step_stride <= len(recs):
        t_rec = recs[idx]
        if len(t_rec) != 4:
            break
        t_val = struct.unpack(">f", t_rec)[0]
        g_rec = recs[idx + 1]
        g_vals = struct.unpack(f">{len(g_rec)//4}f", g_rec)
        times.append(t_val)
        for k, gn in enumerate(glob_names):
            globals_data[gn].append(g_vals[k] if k < len(g_vals) else 0.0)
        for gi, grp in enumerate(th_groups):
            d_rec = recs[idx + 2 + has_part_rec + gi]
            d_vals = struct.unpack(f">{len(d_rec)//4}f", d_rec)
            nv = grp["n_vars"]
            for oi, (oid, _) in enumerate(grp["objects"]):
                base = oi * nv
                for vi, vn in enumerate(grp["var_names"]):
                    val = d_vals[base + vi] if (base + vi) < len(d_vals) else 0.0
                    grp["data"][oid][vn].append(val)
        idx += step_stride

    for grp in th_groups:
        if grp["type"] == "INTER":
            for oid in grp["data"]:
                d = grp["data"][oid]
                for src, dst in [("IMP_FNX", "FNX"), ("IMP_FNY", "FNY"), ("IMP_FNZ", "FNZ"),
                                 ("IMP_FTX", "FTX"), ("IMP_FTY", "FTY"), ("IMP_FTZ", "FTZ")]:
                    if src in d:
                        d[dst] = diff_impulse(times, d[src])
        elif grp["type"] == "RBODY":
            for oid in grp["data"]:
                d = grp["data"][oid]
                for src, dst in [("IMP_FX", "FX"), ("IMP_FY", "FY"), ("IMP_FZ", "FZ"),
                                 ("IMP_MX", "MX"), ("IMP_MY", "MY"), ("IMP_MZ", "MZ")]:
                    if src in d:
                        d[dst] = diff_impulse(times, d[src])

    return {"file": str(path), "version": ver, "title": run_title, "date_info": date_info,
            "times": times, "globals": globals_data, "groups": th_groups}


def export_csv(parsed: Dict, csv_path: Path) -> None:
    headers = ["TIME"]
    cols: List[List[float]] = [parsed["times"]]
    for gn, vals in parsed["globals"].items():
        if gn in ("IE", "KE", "HE", "CE", "CE_NORM", "CE_FRIC", "RKE", "EXT_WORK", "MASS", "DT", "W_PLAS"):
            headers.append(f"GLOBAL_{gn}")
            cols.append(vals)
    for grp in parsed["groups"]:
        for oid, _ in grp["objects"]:
            tag = f"{grp['type']}_{oid}"
            for vn, vals in grp["data"][oid].items():
                headers.append(f"{tag}_{vn}")
                cols.append(vals)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(headers)
        for i in range(len(parsed["times"])):
            w.writerow([f"{col[i]:.6g}" for col in cols])


def print_summary(parsed: Dict, check_balance: bool = False) -> None:
    times = parsed["times"]
    g = parsed["globals"]
    print("=" * 74)
    print(f"[T01 Time-History Summary] {parsed['file']}")
    print("=" * 74)
    if not times:
        print("  (No sampled time steps found)")
        return
    print(f"  Radioss Info : {parsed['date_info']} (Format {parsed['version']})")
    print(f"  Samples      : {len(times)} pts | Range: {times[0]:.3f} -> {times[-1]:.3f} ms")

    if "IE" in g and "KE" in g:
        ie_max = max(g["IE"])
        ie_t = times[g["IE"].index(ie_max)]
        ke0 = g["KE"][0]
        he_max = max(g["HE"]) if "HE" in g else 0.0
        ce_end = g["CE"][-1] if "CE" in g else 0.0
        ce_fric = g["CE_FRIC"][-1] if "CE_FRIC" in g else 0.0
        ext_end = g["EXT_WORK"][-1] if "EXT_WORK" in g else 0.0
        print(f"  Energy       : KE0={ke0:.1f} J | IE_max={ie_max:.1f} J (@ {ie_t:.2f} ms) | IE_end={g['IE'][-1]:.1f} J")
        print(f"                 HE_max={he_max:.1f} J ({he_max/ie_max*100 if ie_max else 0:.2f}% IE) | CE_end={ce_end:.1f} J | CE_FRIC={ce_fric:.1f} J | EXT_end={ext_end:.1f} J")
        if check_balance:
            ie0 = g["IE"][0]
            ke0 = g["KE"][0]
            ce_f0 = g["CE_FRIC"][0] if "CE_FRIC" in g else 0.0
            ext0 = g["EXT_WORK"][0] if "EXT_WORK" in g else 0.0
            d_sys = (g["IE"][-1] - ie0) + (g["KE"][-1] - ke0) + (ce_fric - ce_f0)
            d_ext = ext_end - ext0
            e_ref = max(abs(g["IE"][-1]), abs(ie0 + ke0), abs(d_ext), 1.0)
            err_adj = ((d_sys - d_ext) / e_ref) * 100.0
            print(f"  Balance Check: CE_FRIC-adjusted step error = {err_adj:+.2f}% | CE_NORM_end = {g['CE_NORM'][-1] if 'CE_NORM' in g else 0.0:.2f} J")

    print("-" * 74)
    for grp in parsed["groups"]:
        print(f"  Group [{grp['type']}] {grp['name']} (ID={grp['id']}, objs={len(grp['objects'])}):")
        for oid, oname in grp["objects"]:
            d = grp["data"][oid]
            label = f"Obj {oid}" + (f" ({oname})" if oname else "")
            if grp["type"] == "NODE":
                for axis in ("X", "Y", "Z"):
                    key = f"D{axis}"
                    if key in d and max(abs(v) for v in d[key]) > 1e-3:
                        vmin, vmax = min(d[key]), max(d[key])
                        print(f"    {label} [{axis}]: D=[{vmin:.2f}, {vmax:.2f}] mm | end={d[key][-1]:.2f} mm")
            elif grp["type"] == "SPRING":
                fx_max = max(d["FX"], key=abs)
                v_max = max(math.hypot(d["FY"][k], d["FZ"][k]) for k in range(len(times)))
                print(f"    {label}: FX_peak={fx_max:.2f} kN | Shear_peak={v_max:.2f} kN")
            elif grp["type"] == "INTER":
                fn = [math.sqrt(d["FNX"][i]**2 + d["FNY"][i]**2 + d["FNZ"][i]**2) for i in range(len(times))]
                print(f"    {label}: FN_peak={max(fn):.2f} kN (@ {times[fn.index(max(fn))]:.2f} ms)")
            elif grp["type"] == "RBODY":
                ft = [math.sqrt(d["FX"][i]**2 + d["FY"][i]**2 + d["FZ"][i]**2) for i in range(len(times))]
                print(f"    {label}: F_peak={max(ft):.2f} kN (@ {times[ft.index(max(ft))]:.2f} ms)")
    print("=" * 74)


def compute_rops_energy(
    parsed: Dict,
    axis: str,
    node_id: int,
    inter_id: int | None,
    rbody_id: int | None,
    target_force: float | None,
    target_energy: float | None,
) -> None:
    times = parsed["times"]
    disp = None
    force_comp = None
    force_mag = None
    src_label = ""

    for grp in parsed["groups"]:
        if grp["type"] == "NODE" and node_id in grp["data"]:
            disp = grp["data"][node_id][f"D{axis}"]
        if inter_id is not None and grp["type"] == "INTER" and inter_id in grp["data"]:
            d = grp["data"][inter_id]
            force_comp = d[f"FN{axis}"]
            force_mag = [math.sqrt(d["FNX"][i]**2 + d["FNY"][i]**2 + d["FNZ"][i]**2) for i in range(len(times))]
            src_label = f"INTER {inter_id}"
        if rbody_id is not None and grp["type"] == "RBODY" and rbody_id in grp["data"]:
            d = grp["data"][rbody_id]
            force_comp = d[f"F{axis}"]
            force_mag = [math.sqrt(d["FX"][i]**2 + d["FY"][i]**2 + d["FZ"][i]**2) for i in range(len(times))]
            src_label = f"RBODY {rbody_id}"

    if disp is None or force_comp is None or force_mag is None:
        raise ValueError(f"Could not find NODE {node_id} and {'INTER ' + str(inter_id) if inter_id else 'RBODY ' + str(rbody_id)} in T01")

    # Trapezoidal integration over loading leg (up to max |displacement|)
    abs_d = [abs(x) for x in disp]
    peak_i = abs_d.index(max(abs_d))
    w_comp = 0.0
    w_mag = 0.0
    for i in range(1, peak_i + 1):
        du = abs_d[i] - abs_d[i - 1]
        if du > 0:
            w_comp += 0.5 * (abs(force_comp[i]) + abs(force_comp[i - 1])) * du
            w_mag += 0.5 * (force_mag[i] + force_mag[i - 1]) * du
    f_comp_peak = max(abs(force_comp[i]) for i in range(peak_i + 1))
    f_mag_peak = max(force_mag[i] for i in range(peak_i + 1))

    print("-" * 74)
    print(f"[ROPS Force-Displacement Integration] NODE {node_id} (D{axis}) vs {src_label}")
    print(f"  Max |D{axis}|          : {abs_d[peak_i]:.2f} mm (@ t={times[peak_i]:.2f} ms)")
    print(f"  Component F{axis}_peak  : {f_comp_peak:.2f} kN | Resultant Fmag_peak : {f_mag_peak:.2f} kN")
    print(f"  Work (component)   : {w_comp:.1f} J  | Work (resultant)    : {w_mag:.1f} J")
    if target_force is not None:
        print(f"  Target Force       : {target_force:.3f} kN -> {'PASS' if f_comp_peak >= target_force else 'FAIL'} (comp) / {'PASS' if f_mag_peak >= target_force else 'FAIL'} (res)")
    if target_energy is not None:
        print(f"  Target Energy      : {target_energy:.2f} J -> {'PASS' if w_comp >= target_energy else 'FAIL'} (comp) / {'PASS' if w_mag >= target_energy else 'FAIL'} (res)")
    print("=" * 74)


def main() -> None:
    parser = argparse.ArgumentParser(description="Parse Radioss binary T01 & integrate ROPS work")
    parser.add_argument("t01_file", type=Path, help="Input T01 file")
    parser.add_argument("--csv", type=Path, default=None, help="Optional CSV output path")
    parser.add_argument("--check-energy-balance", action="store_true", help="Print CE_FRIC-adjusted energy balance")
    parser.add_argument("--rops-energy", action="store_true", help="Compute ROPS trapezoidal integral W = int F du")
    parser.add_argument("--axis", choices=["X", "Y", "Z"], default="Z", help="Loading axis for --rops-energy")
    parser.add_argument("--node", type=int, default=None, help="Master node ID for displacement")
    parser.add_argument("--inter", type=int, default=None, help="Contact interface ID for force")
    parser.add_argument("--rbody", type=int, default=None, help="RBODY ID for force")
    parser.add_argument("--target-force", type=float, default=None, help="Target min force (kN)")
    parser.add_argument("--target-energy", type=float, default=None, help="Target min energy (J)")
    args = parser.parse_args()

    parsed = parse_t01(args.t01_file)
    print_summary(parsed, check_balance=args.check_energy_balance)
    if args.rops_energy:
        if args.node is None or (args.inter is None and args.rbody is None):
            parser.error("--rops-energy requires --node and either --inter or --rbody")
        compute_rops_energy(parsed, args.axis, args.node, args.inter, args.rbody, args.target_force, args.target_energy)
    if args.csv:
        export_csv(parsed, args.csv)
        print(f"[OK] Exported CSV -> {args.csv}")


if __name__ == "__main__":
    main()
