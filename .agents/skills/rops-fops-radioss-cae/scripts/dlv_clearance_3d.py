#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Exact 3D Signed-Distance Clearance Calculator vs Closed Watertight DLV Surface.

Reads Radioss cab topology (.inc/.rad), optional material/property thicknesses,
optional FOPS hammer brick nodes, and HyperView-exported deformed node coordinate
CSVs (`node.id,x y z`), verifies the DLV mesh is a closed watertight 2-manifold,
and evaluates exact solid-angle signed distance (negative = intrusion inside DLV,
positive = clearance outside DLV) plus shell-normal-projected t/2 inner-skin check.

Requires: numpy (pip install numpy)
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import numpy as np


def parse_prop_thicknesses(mat_prop_path: Optional[Path]) -> Dict[int, float]:
    if mat_prop_path is None or not mat_prop_path.exists():
        return {}
    thicks: Dict[int, float] = {}
    lines = mat_prop_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("/PROP/SHELL/"):
            pid = int(ln.split("/")[3].strip())
            data_lines: List[str] = []
            k = i + 1
            while k < len(lines) and not lines[k].startswith("/") and len(data_lines) < 4:
                if not lines[k].startswith("#"):
                    data_lines.append(lines[k])
                k += 1
            # data_lines: [0]=title, [1]=card1, [2]=card2, [3]=card3 (Thick at cols 20..40)
            if len(data_lines) >= 4 and len(data_lines[3]) >= 25:
                try:
                    thicks[pid] = float(data_lines[3][20:40].strip())
                except ValueError:
                    pass
            i = k
            continue
        i += 1
    return thicks


def load_topology(
    cab_path: Path,
    dlv_part: int,
    hammer_path: Optional[Path],
) -> Tuple[List[Tuple[int, int, int]], Set[int], Dict[int, Set[int]], Dict[int, int], Dict[int, List[Tuple[int, ...]]], Set[int]]:
    dlv_tris: List[Tuple[int, int, int]] = []
    dlv_edges: Counter = Counter()
    node_parts: Dict[int, Set[int]] = {}
    part_prop: Dict[int, int] = {}
    node_elems: Dict[int, List[Tuple[int, ...]]] = {}

    lines = cab_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    i = 0
    mode: Optional[str] = None
    cur_pid: Optional[int] = None
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("/PART/"):
            pid = int(ln.split("/")[2].strip())
            k = i + 1
            while k < len(lines) and lines[k].startswith("#"):
                k += 1
            k2 = k + 1
            while k2 < len(lines) and lines[k2].startswith("#"):
                k2 += 1
            toks = lines[k2].split() if k2 < len(lines) else []
            if toks:
                part_prop[pid] = int(toks[0])
            i = k2 + 1
            continue
        if ln.startswith(("/SHELL/", "/SH3N/")):
            mode = "SHELL"
            cur_pid = int(ln.split("/")[2].strip())
            i += 1
            continue
        if ln.startswith("/"):
            mode = None
            cur_pid = None
            i += 1
            continue
        if mode == "SHELL" and ln.strip() and not ln.startswith("#"):
            n1 = int(ln[10:20])
            n2 = int(ln[20:30])
            n3 = int(ln[30:40])
            n4 = int(ln[40:50]) if len(ln) >= 50 and ln[40:50].strip() else 0
            ns = (n1, n2, n3, n4) if n4 else (n1, n2, n3)
            if cur_pid == dlv_part:
                dlv_tris.append((n1, n2, n3))
                if n4:
                    dlv_tris.append((n1, n3, n4))
                for a, b in zip(ns, ns[1:] + ns[:1]):
                    dlv_edges[(min(a, b), max(a, b))] += 1
            else:
                for n in ns:
                    node_parts.setdefault(n, set()).add(cur_pid)  # type: ignore[arg-type]
                    lst = node_elems.setdefault(n, [])
                    if len(lst) < 6:
                        lst.append((cur_pid, *ns))  # type: ignore[arg-type]
        i += 1

    if not dlv_tris:
        raise ValueError(f"No shell elements found for DLV PART {dlv_part} in {cab_path}")
    valence = Counter(dlv_edges.values())
    if set(valence.keys()) != {2}:
        print(f"[WARN] DLV PART {dlv_part} edge valence is NOT strictly watertight 2-manifold: {dict(valence)}")

    hammer_nodes: Set[int] = set()
    if hammer_path is not None and hammer_path.exists():
        mode = None
        for ln in hammer_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if ln.startswith("/BRICK/"):
                mode = "BR"
                continue
            if ln.startswith("/"):
                mode = None
                continue
            if mode == "BR" and ln.strip() and not ln.startswith("#"):
                for s in range(10, 90, 10):
                    if s + 10 <= len(ln) and ln[s : s + 10].strip():
                        hammer_nodes.add(int(ln[s : s + 10]))

    dlv_nids = {n for tri in dlv_tris for n in tri}
    return dlv_tris, dlv_nids, node_parts, part_prop, node_elems, hammer_nodes


def load_coords_csv(csv_path: Path) -> Dict[int, Tuple[float, float, float]]:
    coords: Dict[int, Tuple[float, float, float]] = {}
    for ln in csv_path.read_text(encoding="utf-8", errors="ignore").splitlines()[1:]:
        if "," not in ln:
            continue
        nid_s, xyz_s = ln.split(",", 1)
        toks = xyz_s.split()
        if len(toks) >= 3:
            try:
                coords[int(nid_s.strip())] = (float(toks[0]), float(toks[1]), float(toks[2]))
            except ValueError:
                pass
    return coords


def build_dlv_tris(coords: Dict[int, Tuple[float, float, float]], dlv_tris: List[Tuple[int, int, int]]):
    tris = np.array([[coords[a], coords[b], coords[c]] for a, b, c in dlv_tris], dtype=np.float64)
    v0, v1, v2 = tris[:, 0, :], tris[:, 1, :], tris[:, 2, :]
    vol = float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))) / 6.0)
    if vol < 0:
        v1, v2 = v2.copy(), v1.copy()
        vol = -vol
    return v0, v1, v2, vol / 1e6


def point_to_tri_min_dist(p: np.ndarray, v0: np.ndarray, v1: np.ndarray, v2: np.ndarray) -> Tuple[float, np.ndarray]:
    ab = v1 - v0
    ac = v2 - v0
    ap = p - v0
    d1 = np.sum(ab * ap, axis=1)
    d2 = np.sum(ac * ap, axis=1)
    bp = p - v1
    d3 = np.sum(ab * bp, axis=1)
    d4 = np.sum(ac * bp, axis=1)
    cp = p - v2
    d5 = np.sum(ab * cp, axis=1)
    d6 = np.sum(ac * cp, axis=1)
    vc = d1 * d4 - d3 * d2
    vb = d5 * d2 - d1 * d6
    va = d3 * d6 - d5 * d4
    denom = 1.0 / np.maximum(va + vb + vc, 1e-30)
    out = v0 + ab * (vb * denom)[:, None] + ac * (vc * denom)[:, None]
    m6 = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0)
    m5 = (vb <= 0) & (d2 >= 0) & (d6 <= 0)
    m4 = (d6 >= 0) & (d5 <= d6)
    m3 = (vc <= 0) & (d1 >= 0) & (d3 <= 0)
    m2 = (d3 >= 0) & (d4 <= d3)
    m1 = (d1 <= 0) & (d2 <= 0)
    out[m6] = v1[m6] + ((d4[m6] - d3[m6]) / np.maximum((d4[m6] - d3[m6]) + (d5[m6] - d6[m6]), 1e-30))[:, None] * (v2[m6] - v1[m6])
    out[m5] = v0[m5] + (d2[m5] / np.maximum(d2[m5] - d6[m5], 1e-30))[:, None] * ac[m5]
    out[m4] = v2[m4]
    out[m3] = v0[m3] + (d1[m3] / np.maximum(d1[m3] - d3[m3], 1e-30))[:, None] * ab[m3]
    out[m2] = v1[m2]
    out[m1] = v0[m1]
    d2s = np.sum((p - out) ** 2, axis=1)
    idx = int(np.argmin(d2s))
    return float(math.sqrt(d2s[idx])), out[idx]


def solid_angle_inside(p: np.ndarray, v0: np.ndarray, v1: np.ndarray, v2: np.ndarray) -> bool:
    r0 = v0 - p
    r1 = v1 - p
    r2 = v2 - p
    l0 = np.linalg.norm(r0, axis=1)
    l1 = np.linalg.norm(r1, axis=1)
    l2 = np.linalg.norm(r2, axis=1)
    num = np.sum(r0 * np.cross(r1, r2), axis=1)
    den = (
        l0 * l1 * l2
        + np.sum(r0 * r1, axis=1) * l2
        + np.sum(r1 * r2, axis=1) * l0
        + np.sum(r2 * r0, axis=1) * l1
    )
    omega = float(2.0 * np.arctan2(num, den).sum())
    return abs(omega) > 6.0


def node_shell_half_thick_proj(
    nid: int,
    d_vec: np.ndarray,
    coords: Dict[int, Tuple[float, float, float]],
    node_elems: Dict[int, List[Tuple[int, ...]]],
    part_prop: Dict[int, int],
    prop_thick: Dict[int, float],
) -> Optional[float]:
    d_len = float(np.linalg.norm(d_vec))
    if d_len < 1e-9 or nid not in node_elems:
        return None
    d_hat = d_vec / d_len
    best_proj = None
    for entry in node_elems[nid]:
        pid = int(entry[0])
        ns = entry[1:]
        th = prop_thick.get(part_prop.get(pid, -1), 0.0)
        if th <= 0.0 or any(n not in coords for n in ns[:3]):
            continue
        p0, p1, p2 = (np.array(coords[n], dtype=np.float64) for n in ns[:3])
        nrm = np.cross(p1 - p0, p2 - p0)
        nlen = float(np.linalg.norm(nrm))
        if nlen < 1e-12:
            continue
        nrm /= nlen
        proj = 0.5 * th * abs(float(np.dot(nrm, d_hat)))
        if best_proj is None or proj > best_proj:
            best_proj = proj
    return round(best_proj, 3) if best_proj is not None else None


def analyze_set(
    cands: List[int],
    coords: Dict[int, Tuple[float, float, float]],
    dlv_pts: np.ndarray,
    v0: np.ndarray,
    v1: np.ndarray,
    v2: np.ndarray,
    node_parts: Dict[int, Set[int]],
    part_prop: Dict[int, int],
    prop_thick: Dict[int, float],
    node_elems: Dict[int, List[Tuple[int, ...]]],
    margin: float = 120.0,
    is_hammer: bool = False,
) -> Dict:
    if not cands:
        return {"count": 0, "n_inside": 0, "min_sd_mm": None}
    arr = np.array([coords[n] for n in cands], dtype=np.float64)
    bmin = dlv_pts.min(axis=0) - margin
    bmax = dlv_pts.max(axis=0) + margin
    sub_idx = np.where(np.all((arr >= bmin) & (arr <= bmax), axis=1))[0]
    if len(sub_idx) == 0:
        return {"count": 0, "n_inside": 0, "min_sd_mm": f">{margin:.1f}"}
    sub_pts = arr[sub_idx]
    sub_nids = [cands[i] for i in sub_idx]

    dmin_v = dlv_pts.min(axis=0) - 2.0
    dmax_v = dlv_pts.max(axis=0) + 2.0
    in_strict = np.all((sub_pts >= dmin_v) & (sub_pts <= dmax_v), axis=1)

    approx_d2 = np.empty(len(sub_pts), dtype=np.float64)
    for s in range(0, len(sub_pts), 500):
        blk = sub_pts[s : s + 500]
        diff = blk[:, None, :] - dlv_pts[None, :, :]
        approx_d2[s : s + 500] = np.min(np.sum(diff * diff, axis=2), axis=1)

    order = np.argsort(approx_d2)
    check_set = set(int(k) for k in order[:80])
    for k in np.where(in_strict)[0]:
        check_set.add(int(k))

    n_inside = 0
    best = (1e18, None, None, None)
    for k in sorted(check_set):
        p = sub_pts[k]
        nid = sub_nids[k]
        ins = solid_angle_inside(p, v0, v1, v2)
        dist, cp = point_to_tri_min_dist(p, v0, v1, v2)
        sd = -dist if ins else dist
        if ins:
            n_inside += 1
        if sd < best[0]:
            best = (sd, nid, p, cp)

    sd, nid, p, cp = best
    assert nid is not None and p is not None and cp is not None
    ps = [] if is_hammer else sorted(node_parts.get(nid, set()))
    thks = [prop_thick.get(part_prop.get(pid, -1), 0.0) for pid in ps]
    half_proj = None if is_hammer else node_shell_half_thick_proj(nid, p - cp, coords, node_elems, part_prop, prop_thick)
    sd_skin = round(float(sd) - half_proj, 2) if half_proj is not None else None
    return {
        "n_in_bbox": int(len(sub_idx)),
        "n_inside": int(n_inside),
        "min_sd_mm": round(float(sd), 2),
        "half_thick_proj_mm": half_proj,
        "min_skin_sd_mm": sd_skin,
        "node_id": int(nid),
        "parts": ps,
        "part_thicks_mm": thks,
        "xyz": [round(float(x), 1) for x in p],
        "closest_dlv_xyz": [round(float(x), 1) for x in cp],
    }


def parse_hv_raw(path: Optional[Path]) -> Dict:
    out: Dict = {"metrics": {}, "frames": {}, "info": {}, "caps": []}
    if path is None or not path.exists():
        return out
    for ln in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if ln.startswith("METRIC|"):
            _, tag, dt, dc, avg, mn, mx = ln.split("|")
            out["metrics"][tag] = {
                "data_type": dt,
                "component": dc,
                "avg": avg,
                "min": mn.replace("MIN=", "").strip(),
                "max": mx.replace("MAX=", "").strip(),
            }
        elif ln.startswith("FRAME|"):
            parts = ln.split("|")
            out["frames"][parts[1]] = "|".join(parts[2:])
        elif ln.startswith("INFO|"):
            parts = ln.split("|")
            out["info"][parts[1]] = parts[2]
        elif ln.startswith("CAP|"):
            out["caps"].append(ln.split("|", 1)[1])
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Exact 3D signed-distance clearance to closed watertight DLV mesh")
    parser.add_argument("--cab-rad", type=Path, required=True, help="Cleaned cab .inc/.rad containing DLV shells")
    parser.add_argument("--dlv-part", type=int, default=3785, help="DLV PART ID (default: 3785)")
    parser.add_argument("--mat-prop", type=Path, default=None, help="Optional consolidated /PROP/SHELL include for t/2 check")
    parser.add_argument("--hammer-inc", type=Path, default=None, help="Optional FOPS hammer .inc/.rad with /BRICK nodes")
    parser.add_argument("--up-axis", choices=["Y", "Z"], default="Y", help="Vertical up axis (default: Y)")
    parser.add_argument("--upper-cut", type=float, default=None, help="Threshold along up-axis separating upper cab from static floor")
    parser.add_argument("--roof-cut", type=float, default=None, help="Threshold along up-axis isolating roof zone")
    parser.add_argument("--margin", type=float, default=120.0, help="BBox prefilter margin in mm (default: 120)")
    parser.add_argument("--coords", type=Path, nargs="*", default=[], help="One or more HyperView node.coords CSV files")
    parser.add_argument("--coords-dir", type=Path, default=None, help="Directory of *.csv coordinate exports")
    parser.add_argument("--hv-raw", type=Path, default=None, help="Optional hv_metrics_raw.txt to merge into JSON")
    parser.add_argument("--out", type=Path, required=True, help="Output JSON summary path")
    args = parser.parse_args()

    csv_files: List[Path] = list(args.coords)
    if args.coords_dir is not None:
        csv_files.extend(sorted(args.coords_dir.glob("*.csv")))
    if not csv_files:
        parser.error("Provide at least one CSV via --coords or --coords-dir")

    up_idx = 1 if args.up_axis == "Y" else 2
    prop_thick = parse_prop_thicknesses(args.mat_prop)
    dlv_tris, dlv_nids, node_parts, part_prop, node_elems, hammer_nodes = load_topology(
        args.cab_rad, args.dlv_part, args.hammer_inc
    )

    results: Dict[str, Dict] = {}
    for csv_p in csv_files:
        name = csv_p.stem
        coords = load_coords_csv(csv_p)
        missing = [n for n in dlv_nids if n not in coords]
        if missing:
            raise ValueError(f"{csv_p.name} missing {len(missing)} DLV nodes (first: {missing[:5]})")
        dlv_pts = np.array([coords[n] for n in sorted(dlv_nids)], dtype=np.float64)
        v0, v1, v2, vol_L = build_dlv_tris(coords, dlv_tris)

        all_cab = [n for n in coords if n in node_parts and n not in dlv_nids and n not in hammer_nodes]
        entry: Dict = {
            "dlv_vol_L": round(vol_L, 4),
            "all_cab": analyze_set(all_cab, coords, dlv_pts, v0, v1, v2, node_parts, part_prop, prop_thick, node_elems, args.margin),
        }
        if args.upper_cut is not None:
            upper = [n for n in all_cab if coords[n][up_idx] > args.upper_cut]
            entry["upper_cab"] = analyze_set(upper, coords, dlv_pts, v0, v1, v2, node_parts, part_prop, prop_thick, node_elems, args.margin)
        if args.roof_cut is not None:
            roof = [n for n in all_cab if coords[n][up_idx] > args.roof_cut]
            entry["roof_zone"] = analyze_set(roof, coords, dlv_pts, v0, v1, v2, node_parts, part_prop, prop_thick, node_elems, args.margin)
        if hammer_nodes:
            hc = [n for n in hammer_nodes if n in coords]
            if hc:
                entry["hammer"] = analyze_set(hc, coords, dlv_pts, v0, v1, v2, node_parts, part_prop, prop_thick, node_elems, args.margin, is_hammer=True)
        results[name] = entry

        summary = f"[{name}] vol={vol_L:.2f}L | all={entry['all_cab']['min_sd_mm']} (in={entry['all_cab']['n_inside']}, p={entry['all_cab'].get('parts')})"
        if "upper_cab" in entry:
            u = entry["upper_cab"]
            summary += f" | upper={u['min_sd_mm']} (skin={u.get('min_skin_sd_mm')}, in={u['n_inside']}, p={u.get('parts')})"
        if "roof_zone" in entry:
            r = entry["roof_zone"]
            summary += f" | roof={r['min_sd_mm']} (in={r['n_inside']}, p={r.get('parts')})"
        if "hammer" in entry:
            summary += f" | hammer={entry['hammer']['min_sd_mm']}"
        print(summary, flush=True)

    payload = {"hyperview": parse_hv_raw(args.hv_raw), "dlv_clearance": results}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[OK] Saved -> {args.out}")


if __name__ == "__main__":
    main()
