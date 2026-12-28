#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Portable HyperMesh Radioss Cab Export Auditor & Cleaner (ROPS & FOPS).

Keeps raw HyperMesh exports strictly READ-ONLY and performs:
  1. Optional merging of orphan /NODE entries left in HyperMesh Master Model (*_0000.rad)
  2. Structural graph connected-component audit (shared nodes + TYPE2 + SPRING + RBODY)
     to detect floating/unwelded sub-parts
  3. Exact point-to-triangle deduplication of ALL /INTER/TYPE2 slave nodes (nearest master
     PART wins), /RBODY slave overlap removal, and stray > dsearch pruning
  4. Upgrades all 1D seam-weld /INTER/TYPE2 ties to Spotflag=27, Ignore=1, exact
     100-column dsearch=10.0000 (cols 81-100), and blank Card 2
  5. Optional per-PART property overrides (--part-prop-override PID:PROPID)
  6. Strips /MAT/, /FAIL/, /PROP/, XML connector dumps, and /END into clean .inc
  7. Optional emission of consolidated 02_mat_prop_fops.inc (c > 0) and 02_mat_prop_rops.inc (c = 0)
"""

from __future__ import annotations

import argparse
import math
from collections import defaultdict, deque
from pathlib import Path
from typing import Dict, List, Set, Tuple

RULE = "#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|\n"


def read_text_auto(path: Path, encoding: str = "auto") -> Tuple[str, str]:
    raw = path.read_bytes()
    if encoding != "auto":
        return raw.decode(encoding, errors="ignore"), encoding
    try:
        return raw.decode("gbk"), "gbk"
    except UnicodeDecodeError:
        return raw.decode("utf-8", errors="ignore"), "utf-8"


def fmt_set_general(sid: int, title: str, key: str, ids: List[int]) -> str:
    out = [
        f"/SET/GENERAL/{sid}\n",
        "#title\n",
        f"{title:<100s}\n",
        "#KEY             ID1       ID2       ID3       ID4       ID5       ID6       ID7       ID8       ID9\n",
    ]
    if not ids:
        out.append(f"{key:<10s}\n")
        return "".join(out)
    out.append(f"{key:<10s}" + "".join(f"{x:10d}" for x in ids[:9]) + "\n")
    for k in range(9, len(ids), 9):
        out.append("          " + "".join(f"{x:10d}" for x in ids[k : k + 9]) + "\n")
    return "".join(out)


def fmt_type2_spot27(iid: int, title: str, grnd_id: int, surf_id: int, dsearch: float = 10.0) -> str:
    card1 = f"{grnd_id:10d}{surf_id:10d}{1:10d}{27:10d}{0:10d}{0:10d}{0:10d}{'':10s}{dsearch:20.4f}"
    assert len(card1) == 100, f"TYPE2 Card 1 length {len(card1)} != 100"
    return (
        f"/INTER/TYPE2/{iid}\n"
        "#Title\n"
        f"{title:<100s}\n"
        "# grnod_id   surf_id    Ignore  Spotflag     Level   Isearch     Idel2                       dsearch\n"
        f"{card1}\n"
        "\n"
    )


def min_dist_sq(p: Tuple[float, float, float], pts: List[Tuple[float, float, float]]) -> float:
    px, py, pz = p
    best = 1e30
    for qx, qy, qz in pts:
        dx, dy, dz = px - qx, py - qy, pz - qz
        d2 = dx * dx + dy * dy + dz * dz
        if d2 < best:
            best = d2
    return best


def min_point_to_tris_dist(
    p: Tuple[float, float, float],
    tris: List[Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]],
) -> float:
    px, py, pz = p
    best_d2 = 1e30
    for a, b, c in tris:
        abx, aby, abz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        acx, acy, acz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        apx, apy, apz = px - a[0], py - a[1], pz - a[2]
        d1 = abx * apx + aby * apy + abz * apz
        d2 = acx * apx + acy * apy + acz * apz
        if d1 <= 0.0 and d2 <= 0.0:
            qx, qy, qz = a
        else:
            bpx, bpy, bpz = px - b[0], py - b[1], pz - b[2]
            d3 = abx * bpx + aby * bpy + abz * bpz
            d4 = acx * bpx + acy * bpy + acz * bpz
            if d3 >= 0.0 and d4 <= d3:
                qx, qy, qz = b
            else:
                vc = d1 * d4 - d3 * d2
                if vc <= 0.0 and d1 >= 0.0 and d3 <= 0.0:
                    v = d1 / (d1 - d3)
                    qx, qy, qz = a[0] + v * abx, a[1] + v * aby, a[2] + v * abz
                else:
                    cpx, cpy, cpz = px - c[0], py - c[1], pz - c[2]
                    d5 = abx * cpx + aby * cpy + abz * cpz
                    d6 = acx * cpx + acy * cpy + acz * cpz
                    if d6 >= 0.0 and d5 <= d6:
                        qx, qy, qz = c
                    else:
                        vb = d5 * d2 - d1 * d6
                        if vb <= 0.0 and d2 >= 0.0 and d6 <= 0.0:
                            w = d2 / (d2 - d6)
                            qx, qy, qz = a[0] + w * acx, a[1] + w * acy, a[2] + w * acz
                        else:
                            va = d3 * d6 - d5 * d4
                            if va <= 0.0 and (d4 - d3) >= 0.0 and (d5 - d6) >= 0.0:
                                w = (d4 - d3) / ((d4 - d3) + (d5 - d6))
                                qx, qy, qz = b[0] + w * (c[0] - b[0]), b[1] + w * (c[1] - b[1]), b[2] + w * (c[2] - b[2])
                            else:
                                denom = 1.0 / (va + vb + vc)
                                v = vb * denom
                                w = vc * denom
                                qx, qy, qz = a[0] + abx * v + acx * w, a[1] + aby * v + acy * w, a[2] + abz * v + acz * w
        ddx, ddy, ddz = px - qx, py - qy, pz - qz
        dist2 = ddx * ddx + ddy * ddy + ddz * ddz
        if dist2 < best_d2:
            best_d2 = dist2
    return math.sqrt(best_d2)


def write_consolidated_mat_prop(out_path: Path, is_fops: bool, hammer_rho: float = 7.8816123550e-06) -> None:
    c_rates = (0.0400, 0.0350, 0.0250, 0.0200) if is_fops else (0.0, 0.0, 0.0, 0.0)
    mode_txt = "FOPS dynamic impact (strain-rate c ON)" if is_fops else "ROPS quasi-static (strain-rate c=0)"

    def steel_mat(mid: int, name: str, rho: float, E: float, nu: float, sigy: float, uts: float, euts: float, c: float) -> str:
        rate_line = (
            f"{c:20.4f}{0.0010:20.4f}{1:10d}{1:10d}{1.0:20.4f}{'':20s}\n"
            if c > 0.0
            else f"{0.0:20.4f}{0.0:20.4f}{0:10d}{0:10d}{'':40s}\n"
        )
        return (
            f"/MAT/PLAS_JOHNS/{mid}\n{name:<100s}\n"
            "#              RHO_I\n"
            f"{rho:20.6E}\n"
            "#                  E                  Nu     Iflag        VP                Pmin\n"
            f"{E:20.4f}{nu:20.4f}{1:10d}\n"
            "#              SIG_Y                 UTS                EUTS           EPS_p_max            SIG_max0\n"
            f"{sigy:20.4f}{uts:20.4f}{euts:20.4f}{1.0e30:20.6E}\n"
            "#                  c           EPS_DOT_0       ICC   Fsmooth               F_cut               Chard\n"
            f"{rate_line}"
            "#                  m              T_melt              rhoC_p                 T_r\n\n" + RULE
        )

    def biquad(fid: int, c1: float, c2: float, c3: float, c4: float, c5: float) -> str:
        return (
            f"/FAIL/BIQUAD/{fid}\n"
            "#                 C1                  C2                  C3                  C4                  C5\n"
            f"{c1:20.4f}{c2:20.4f}{c3:20.4f}{c4:20.4f}{c5:20.4f}\n"
            "#        P_THICKFAIL    M_FLAG    S_FLAG          INST_START            FCT_IDEL              EI_REF\n"
            f"{0.8000:20.4f}{0:10d}{1:10d}{0.0:20.4f}{'':10s}{1010:10d}{5.0:20.4f}\n"
            "#              ICOUP               DCRIT                 EXP    FAILIP\n"
            f"{0:20d}{0.0:20.4f}{1.0:20.4f}{1:10d}\n" + RULE
        )

    def shell_prop(pid: int, name: str, thick: float) -> str:
        return (
            f"/PROP/SHELL/{pid}\n{name:<100s}\n"
            "#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail\n"
            f"{24:10d}{4:10d}{2:10d}{0:10d}{'':40s}\n"
            "#                 Hm                  Hf                  Hr                  Dm                  Dn\n\n"
            "#        N                         Thick              Ashear              Ithick     Iplas      Ipos\n"
            f"{5:10d}{'':10s}{thick:20.4f}{'':20s}{'':10s}{1:10d}{1:10d}{'':10s}\n" + RULE
        )

    def weld_spr_prop(pid: int, name: str) -> str:
        def dof_block(k: float) -> str:
            return (
                "#                  K                   C                   A                   B                   D\n"
                f"{k:20.4f}{0.0:20.4f}{0.0:20.4f}{0.0:20.4f}{0.0:20.4f}\n"
                "#   fct_ID         H   fct_ID2   fct_ID3   fct_ID4                      DeltaMin            DeltaMax\n"
                f"{0:10d}{1:10d}{'':50s}{0.0:20.4f}{0.0:20.4f}\n"
                "#                  F                   E              Ascale              Hscale\n"
                f"{0.0:20.4f}{0.0:20.4f}{0.0:20.4f}\n"
            )
        return (
            f"/PROP/SPR_BEAM/{pid}\n{name:<100s}\n"
            "#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2\n"
            f"{0.0015:20.4f}{0.05:20.4f}{909:10d}{'':10s}{0:10d}{0:10d}{0:10d}{0:10d}\n"
            + dof_block(500.0) * 3
            + dof_block(5000.0) * 3
            + "#                 Vo                  Wo                Fcut   Fsmooth\n\n"
            + "".join(f"#                 c{i}                  n{i}              alpha{i}               beta{i}\n\n" for i in range(1, 7))
            + RULE
        )

    shell_map = {1: ("t3", 3.0), 2: ("t4", 4.0), 3: ("t2", 2.0), 4: ("t6", 6.0), 5: ("t2p5", 2.5),
                 6: ("t12", 12.0), 7: ("t8", 8.0), 8: ("t10", 10.0), 10: ("t01", 0.1), 12: ("t5", 5.0), 15: ("t41", 4.0)}
    parts = [
        "#RADIOSS STARTER\n",
        f"## Consolidated Materials, Failure, Properties, Skew & Curves ({mode_txt})\n",
        "## Unit System: kg - mm - ms | Standardized ROPS/FOPS library\n",
        RULE,
        "/SKEW/FIX/909\nSkew_SeamWeld_OffAxis\n"
        "#                 Ox                  Oy                  Oz\n"
        f"{0.0:20.6f}{0.0:20.6f}{0.0:20.6f}\n"
        "#                 X1                  Y1                  Z1\n"
        f"{0.300000:20.6f}{0.700000:20.6f}{0.648074:20.6f}\n"
        "#                 X2                  Y2                  Z2\n"
        f"{0.919145:20.6f}{-0.393919:20.6f}{0.000000:20.6f}\n", RULE,
        "/FUNCT/1010\nBIQUAD_Mesh_Scale_ELREF5\n#                  X                   Y\n"
        f"{2.0:20.4f}{1.35:20.4f}\n{4.0:20.4f}{1.08:20.4f}\n{5.0:20.4f}{1.00:20.4f}\n"
        f"{8.0:20.4f}{0.84:20.4f}\n{12.0:20.4f}{0.72:20.4f}\n{20.0:20.4f}{0.60:20.4f}\n", RULE,
        steel_mat(1, "Q235",  7.80e-6, 212.0, 0.288, 0.30, 0.46, 0.25, c_rates[0]),
        steel_mat(2, "Q355",  7.85e-6, 206.0, 0.280, 0.38, 0.55, 0.25, c_rates[1]),
        "/MAT/ELAST/3\nQ235e_Elastic_DLV_Rig\n#              RHO_I\n"
        f"{7.80e-6:20.6E}\n#                  E                  nu\n{212.0:20.4f}{0.288:20.4f}\n" + RULE,
        steel_mat(4, "BS600", 7.85e-6, 206.0, 0.280, 0.60, 0.65, 0.15, c_rates[2]),
        steel_mat(5, "BS700", 7.85e-6, 206.0, 0.280, 0.70, 0.75, 0.15, c_rates[3]),
        biquad(1, 1.20, 0.60, 0.45, 0.48, 0.85),
        biquad(2, 0.95, 0.48, 0.35, 0.38, 0.68),
        biquad(4, 0.65, 0.32, 0.22, 0.25, 0.45),
        biquad(5, 0.52, 0.26, 0.18, 0.20, 0.36),
    ]
    for pid in sorted(shell_map):
        nm, th = shell_map[pid]
        parts.append(shell_prop(pid, nm, th))
    parts.append(weld_spr_prop(9, "SeamWeld_SPR_BEAM_9"))
    parts.append(weld_spr_prop(17, "SeamWeld_SPR_BEAM_17"))
    if is_fops:
        parts.append(
            "/MAT/ELAST/901\nSteel_Hammer_227kg_Calibrated\n#              RHO_I\n"
            f"{hammer_rho:20.10E}\n#                  E                  nu\n{212.0:20.4f}{0.288:20.4f}\n" + RULE
        )
        parts.append(
            "/PROP/SOLID/903\nSolid_HEPH_Hammer_903\n"
            "#   Isolid    Ismstr               Icpre  Itetra10     Inpts   Itetra4    Iframe                  dn\n"
            f"{24:10d}{4:10d}{'':10s}{1:10d}{'':60s}\n#                 qa                  qb                   h\n\n"
            "#         deltaT_min\n\n\n" + RULE
        )
    else:
        parts.append(
            "/PROP/SPR_BEAM/16\nsprbeam_ROPS_Follower_Damped\n"
            "#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2\n"
            f"{1.0e-4:20.6E}{1.0e-3:20.6E}\n"
            + "".join(
                f"#                 K{k}                  C{k}                  A{k}                  B{k}                  D{k}\n"
                f"{0.01:20.4f}{0.03:20.4f}\n"
                f"# fct_ID1{k}        H{k}  fct_ID2{k}  fct_ID3{k}  fct_ID4{k}                     DeltaMin{k}           DeltaMax{k}\n\n"
                f"#                 F{k}                  E{k}             Ascale{k}             Hscale{k}\n\n"
                for k in (1, 2, 3)
            )
            + "".join(
                f"#                 K{k}                  C{k}                  A{k}                  B{k}                  D{k}\n\n"
                f"# fct_ID1{k}        H{k}  fct_ID2{k}  fct_ID3{k}  fct_ID4{k}                     DeltaMin{k}           DeltaMax{k}\n\n"
                f"#                 F{k}                  E{k}             Ascale{k}             Hscale{k}\n\n"
                for k in (4, 5, 6)
            )
            + "#                 Vo                  Wo                Fcut   Fsmooth\n\n"
            + "".join(f"#                 c{i}                  n{i}              alpha{i}               beta{i}\n\n" for i in range(1, 7))
            + RULE
        )
    parts.append("/END\n")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("".join(parts), encoding="utf-8")
    print(f"  Saved {out_path}")


def check_connectivity(
    shell_parts: Set[int],
    node_to_parts: Dict[int, Set[int]],
    spring_elems: List[Tuple[int, int, int]],
    type2_info: List[Tuple[int, str, int, int]],
    cleaned_set_ids: Dict[int, List[int]],
    sets: Dict[int, Dict],
    rbody_sets: Dict[int, int],
) -> List[List[int]]:
    adj: Dict[int, Set[int]] = {p: set() for p in shell_parts}

    def link(a: int, b: int) -> None:
        if a in adj and b in adj and a != b:
            adj[a].add(b)
            adj[b].add(a)

    # 1) Shared nodes across shell parts
    for plist in node_to_parts.values():
        sp = [p for p in plist if p in adj]
        if len(sp) > 1:
            base = sp[0]
            for other in sp[1:]:
                link(base, other)

    # 2) Map spring nodes -> connected shell parts via TYPE2 ties
    node_to_master_parts: Dict[int, Set[int]] = defaultdict(set)
    for iid, _, grnd, surf in type2_info:
        mpids = sets.get(surf, {}).get("ids", []) if sets.get(surf, {}).get("key") == "PART" else []
        for nid in cleaned_set_ids.get(grnd, []):
            node_to_master_parts[nid].update(mpids)
            for p in node_to_parts.get(nid, ()):
                for mp in mpids:
                    link(p, mp)

    # 3) Bridge spring elements linking two nodes
    for _, n1, n2 in spring_elems:
        ps1 = set(node_to_parts.get(n1, ())) | set(node_to_master_parts.get(n1, ()))
        ps2 = set(node_to_parts.get(n2, ())) | set(node_to_master_parts.get(n2, ()))
        for a in ps1:
            for b in ps2:
                link(a, b)

    # 4) RBODY clusters
    for g in rbody_sets.values():
        pcluster: Set[int] = set()
        for nid in sets.get(g, {}).get("ids", []):
            pcluster.update(node_to_parts.get(nid, ()))
        pc = list(pcluster)
        for p in pc[1:]:
            link(pc[0], p)

    visited: Set[int] = set()
    comps: List[List[int]] = []
    for p in sorted(adj):
        if p in visited:
            continue
        q = deque([p])
        visited.add(p)
        comp = []
        while q:
            u = q.popleft()
            comp.append(u)
            for v in adj[u]:
                if v not in visited:
                    visited.add(v)
                    q.append(v)
        comps.append(sorted(comp))
    comps.sort(key=len, reverse=True)
    return comps


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit & clean HyperMesh Radioss cab export (read-only original)")
    parser.add_argument("input_cab", type=Path, help="Raw cab .inc or .rad export")
    parser.add_argument("--master-rad", type=Path, default=None, help="Optional Master Model .rad to merge orphan /NODEs")
    parser.add_argument("--out-dir", type=Path, default=Path("sim_setup/common"), help="Output directory")
    parser.add_argument("--out-name", type=str, default="01_cab_mesh_welds_clean.inc", help="Cleaned cab output filename")
    parser.add_argument("--dsearch", type=float, default=10.0, help="TYPE2 Spotflag=27 dsearch (mm), default 10.0")
    parser.add_argument("--part-prop-override", action="append", default=[], metavar="PID:PROPID",
                        help="Override a single PART's prop_ID (repeatable, e.g. 4004:12)")
    parser.add_argument("--encoding", default="auto", choices=["auto", "gbk", "utf-8"], help="Input text encoding")
    parser.add_argument("--write-mat-prop", action="store_true", help="Also emit consolidated 02_mat_prop_fops/rops.inc")
    parser.add_argument("--hammer-rho", type=float, default=7.8816123550e-06, help="Calibrated hammer density for FOPS mat")
    parser.add_argument("--dry-run", action="store_true", help="Audit only; do not write output files")
    args = parser.parse_args()

    overrides: Dict[int, int] = {}
    for item in args.part_prop_override:
        p_s, pr_s = item.split(":")
        overrides[int(p_s.strip())] = int(pr_s.strip())

    raw, used_enc = read_text_auto(args.input_cab, args.encoding)
    lines = raw.splitlines()
    print(f"[Audit] Reading {args.input_cab} ({len(lines)} lines, encoding={used_enc})")

    coords: Dict[int, Tuple[float, float, float]] = {}
    part_nodes: Dict[int, Set[int]] = defaultdict(set)
    node_to_parts: Dict[int, Set[int]] = defaultdict(set)
    shell_elems_raw: List[Tuple[int, List[int]]] = []
    spring_elems: List[Tuple[int, int, int]] = []
    sets: Dict[int, Dict] = {}
    type2_info: List[Tuple[int, str, int, int]] = []
    rbody_sets: Dict[int, int] = {}
    rbody_slaves: Set[int] = set()

    mode = None
    cur_pid = None
    cur_set = None
    n = len(lines)

    def next_data(idx: int, count: int) -> List[str]:
        res = []
        j = idx + 1
        while j < n and len(res) < count:
            if not lines[j].startswith("#"):
                res.append(lines[j])
            j += 1
        return res

    for i, l in enumerate(lines):
        if l.startswith("/NODE"):
            mode = "NODE"; cur_set = None
        elif l.startswith("/SHELL/") or l.startswith("/SH3N/"):
            mode = "SHELL"; cur_pid = int(l.split("/")[2].strip()); cur_set = None
        elif l.startswith("/SPRING/"):
            mode = "SPRING"; cur_pid = int(l.split("/")[2].strip()); cur_set = None
        elif l.startswith("/SET/GENERAL/"):
            mode = "SET"; cur_set = int(l.split("/")[3].strip())
            d = next_data(i, 1)
            sets[cur_set] = {"key": None, "ids": [], "title": d[0].strip() if d else f"set_{cur_set}"}
        elif l.startswith("/"):
            mode = None; cur_set = None
            if l.startswith("/INTER/TYPE2/"):
                iid = int(l.split("/")[3].strip())
                d = next_data(i, 2)
                g = int(d[1][0:10].strip())
                s = int(d[1][10:20].strip())
                type2_info.append((iid, d[0].strip(), g, s))
            elif l.startswith("/RBODY/"):
                rid = int(l.split("/")[2].strip())
                d = next_data(i, 2)
                g_str = d[1][60:70].strip() if len(d[1]) >= 70 else ""
                if g_str.isdigit():
                    rbody_sets[rid] = int(g_str)
        elif not l.startswith("#"):
            if mode == "NODE" and l[:10].strip().isdigit():
                nid = int(l[:10].strip())
                coords[nid] = (float(l[10:30]), float(l[30:50]), float(l[50:70]))
            elif mode == "SHELL" and cur_pid is not None and l[:10].strip().isdigit():
                toks = [int(t) for t in l.split()[1:] if t.isdigit()]
                if len(toks) >= 3:
                    nids = toks[:4] if len(toks) >= 4 else toks[:3]
                    shell_elems_raw.append((cur_pid, nids))
                    for nd in nids:
                        part_nodes[cur_pid].add(nd)
                        node_to_parts[nd].add(cur_pid)
            elif mode == "SPRING" and cur_pid is not None and l[:10].strip().isdigit():
                toks = [int(t) for t in l.split()[1:] if t.isdigit()]
                if len(toks) >= 2:
                    spring_elems.append((cur_pid, toks[0], toks[1]))
            elif mode == "SET" and cur_set is not None:
                toks = l.split()
                if toks:
                    if not toks[0].isdigit():
                        sets[cur_set]["key"] = toks[0]
                        toks = toks[1:]
                    for t in toks:
                        if t.isdigit():
                            sets[cur_set]["ids"].append(int(t))

    # Merge orphan /NODE records from optional Master rad
    master_nodes: List[Tuple[int, str]] = []
    if args.master_rad is not None:
        m_text, _ = read_text_auto(args.master_rad, args.encoding)
        in_mn = False
        for ml in m_text.splitlines():
            if ml.startswith("/NODE"):
                in_mn = True
            elif ml.startswith("/"):
                in_mn = False
            elif in_mn and not ml.startswith("#") and ml[:10].strip().isdigit():
                mnid = int(ml[:10].strip())
                if mnid not in coords:
                    coords[mnid] = (float(ml[10:30]), float(ml[30:50]), float(ml[50:70]))
                    master_nodes.append((mnid, ml))
        print(f"  Orphan /NODE merged from Master rad: {len(master_nodes)}")

    for g in rbody_sets.values():
        rbody_slaves.update(sets.get(g, {}).get("ids", []))

    # Build triangle & vertex caches for master PARTs
    master_part_ids: Set[int] = set()
    for _, _, _, s in type2_info:
        if sets.get(s, {}).get("key") == "PART":
            master_part_ids.update(sets[s]["ids"])
    part_tris: Dict[int, List] = defaultdict(list)
    for pid, nids in shell_elems_raw:
        if pid in master_part_ids and all(nd in coords for nd in nids):
            if len(nids) == 3:
                part_tris[pid].append((coords[nids[0]], coords[nids[1]], coords[nids[2]]))
            else:
                part_tris[pid].append((coords[nids[0]], coords[nids[1]], coords[nids[2]]))
                part_tris[pid].append((coords[nids[0]], coords[nids[2]], coords[nids[3]]))
    part_node_pts = {pid: [coords[m] for m in part_nodes[pid] if m in coords] for pid in master_part_ids}

    def dist_to_part(nid: int, mpid: int, fast_thresh: float = 0.0) -> float:
        if nid not in coords:
            return 1e9
        p = coords[nid]
        px, py, pz = p
        if fast_thresh > 0.0:
            ft2 = fast_thresh * fast_thresh
            for qx, qy, qz in part_node_pts.get(mpid, ()):
                dx, dy, dz = px - qx, py - qy, pz - qz
                if dx * dx + dy * dy + dz * dz <= ft2:
                    return math.sqrt(dx * dx + dy * dy + dz * dz)
        tris = part_tris.get(mpid, [])
        if not tris:
            return 1e9
        pad = max(20.0, args.dsearch * 2.0)
        near = [
            (a, b, c) for a, b, c in tris
            if (min(a[0], b[0], c[0]) - pad <= px <= max(a[0], b[0], c[0]) + pad
                and min(a[1], b[1], c[1]) - pad <= py <= max(a[1], b[1], c[1]) + pad
                and min(a[2], b[2], c[2]) - pad <= pz <= max(a[2], b[2], c[2]) + pad)
        ]
        if near:
            return min_point_to_tris_dist(p, near)
        mpts = part_node_pts.get(mpid, [])
        return math.sqrt(min_dist_sq(p, mpts)) if mpts else 1e9

    node_candidates: Dict[int, List[Tuple[int, int, int]]] = defaultdict(list)
    for iid, _, grnd, surf in type2_info:
        for nid in sets.get(grnd, {}).get("ids", []):
            node_candidates[nid].append((iid, grnd, surf))

    cleaned_set_ids = {grnd: list(sets.get(grnd, {}).get("ids", [])) for _, _, grnd, _ in type2_info}
    dup_count = 0
    for nid, cands in node_candidates.items():
        if len(cands) > 1:
            dup_count += 1
            best_iid, best_d = None, 1e30
            for iid, grnd, surf in cands:
                mpids = sets.get(surf, {}).get("ids", [])
                d = min((dist_to_part(nid, mp) for mp in mpids), default=1e9)
                if d < best_d:
                    best_d, best_iid = d, iid
            for iid, grnd, _ in cands:
                if iid != best_iid and nid in cleaned_set_ids[grnd]:
                    cleaned_set_ids[grnd].remove(nid)

    stray_nodes = []
    for iid, _, grnd, surf in type2_info:
        mpids = sets.get(surf, {}).get("ids", [])
        keep = []
        for nid in cleaned_set_ids[grnd]:
            d = min((dist_to_part(nid, mp, fast_thresh=max(0.0, args.dsearch - 1.0)) for mp in mpids), default=1e9)
            if d > args.dsearch:
                stray_nodes.append((iid, nid, d, mpids))
            else:
                keep.append(nid)
        cleaned_set_ids[grnd] = keep

    rbody_ov = 0
    for _, _, grnd, _ in type2_info:
        before = len(cleaned_set_ids[grnd])
        cleaned_set_ids[grnd] = [nid for nid in cleaned_set_ids[grnd] if nid not in rbody_slaves]
        rbody_ov += before - len(cleaned_set_ids[grnd])

    empty_set = {iid for iid, _, grnd, _ in type2_info if not cleaned_set_ids[grnd]}
    comps = check_connectivity(set(part_nodes.keys()), node_to_parts, spring_elems, type2_info, cleaned_set_ids, sets, rbody_sets)

    print(f"  Shell PARTs: {len(part_nodes)} | TYPE2 ties: {len(type2_info)} | Springs: {len(spring_elems)}")
    print(f"  TYPE2 duplicate slave nodes resolved: {dup_count}")
    print(f"  TYPE2 RBODY slave overlap removed   : {rbody_ov}")
    print(f"  TYPE2 stray nodes > {args.dsearch:.1f} mm pruned : {len(stray_nodes)}")
    print(f"  Connected components ({len(comps)}): main={len(comps[0]) if comps else 0} parts | separate={comps[1:]}")
    if overrides:
        print(f"  PART property overrides configured  : {overrides}")

    if args.dry_run:
        print("[DRY-RUN] Audit complete; no files written.")
        return

    type2_grnd_map = {grnd: (iid, cleaned_set_ids[grnd]) for iid, _, grnd, _ in type2_info}
    type2_map = {iid: (title, grnd, surf) for iid, title, grnd, surf in type2_info}
    out_lines: List[str] = [
        "#RADIOSS STARTER\n",
        "## Cleaned cab mesh & 1D seam welds (Spotflag=27, exact 100-col dsearch, deduplicated)\n",
        "## ALL /MAT, /FAIL, /PROP cards moved to consolidated 02_mat_prop_*.inc.\n",
        RULE,
    ]
    i = 0
    inserted_mn = False
    while i < n:
        l = lines[i]
        if l.startswith(("##CONNECTORS_XML_INFO_START", "##<Altair_XML_Export>")) or l.strip() == "#enddata":
            i += 1
            while i < n and not (lines[i].startswith("/") and not lines[i].startswith("/END")):
                i += 1
            continue
        if l.startswith("/SET/GENERAL/"):
            sid = int(l.split("/")[3].strip())
            j = i + 1
            while j < n and not lines[j].startswith("/"):
                j += 1
            if sid in type2_grnd_map:
                iid, keep_ids = type2_grnd_map[sid]
                if iid not in empty_set:
                    out_lines.append(fmt_set_general(sid, sets[sid]["title"], sets[sid]["key"] or "NODE", keep_ids) + RULE)
            else:
                out_lines.extend(lines[k] + "\n" for k in range(i, j))
            i = j
            continue
        if l.startswith("/INTER/TYPE2/"):
            iid = int(l.split("/")[3].strip())
            j = i + 1
            while j < n and not lines[j].startswith("/"):
                j += 1
            if iid not in empty_set:
                title, grnd, surf = type2_map[iid]
                out_lines.append(fmt_type2_spot27(iid, title, grnd, surf, args.dsearch) + RULE)
            i = j
            continue
        if l.startswith(("/MAT/", "/FAIL/", "/PROP/", "/END")):
            j = i + 1
            while j < n and not lines[j].startswith("/"):
                j += 1
            i = j
            continue
        if l.startswith("/PART/"):
            pid = int(l.split("/")[2].strip())
            j = i + 1
            while j < n and not lines[j].startswith("/"):
                j += 1
            if pid in overrides:
                new_prop = overrides[pid]
                data_seen = 0
                for k in range(i, j):
                    lk = lines[k]
                    if k > i and not lk.startswith("#"):
                        data_seen += 1
                        if data_seen == 2:
                            lk = f"{new_prop:10d}" + (lk[10:] if len(lk) >= 10 else "")
                    out_lines.append(lk + "\n")
                print(f"  Applied override: PART {pid} -> prop_ID {new_prop}")
            else:
                out_lines.extend(lines[k] + "\n" for k in range(i, j))
            i = j
            continue
        if l.startswith("/NODE") and not inserted_mn:
            j = i + 1
            while j < n and not lines[j].startswith("/"):
                j += 1
            out_lines.extend(lines[k] + "\n" for k in range(i, j))
            if master_nodes:
                out_lines.append("## Merged orphan /NODE entries from Master Model rad\n")
                for _, ml in master_nodes:
                    out_lines.append(ml + "\n")
                out_lines.append(RULE)
            inserted_mn = True
            i = j
            continue
        out_lines.append(l + "\n")
        i += 1
    out_lines.append(RULE + "/END\n")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    cab_out = args.out_dir / args.out_name
    cab_out.write_bytes("".join(out_lines).encode(used_enc, errors="ignore"))
    print(f"[OK] Saved cleaned cab: {cab_out}")

    if args.write_mat_prop:
        write_consolidated_mat_prop(args.out_dir / "02_mat_prop_fops.inc", is_fops=True, hammer_rho=args.hammer_rho)
        write_consolidated_mat_prop(args.out_dir / "02_mat_prop_rops.inc", is_fops=False)


if __name__ == "__main__":
    main()
