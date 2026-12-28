#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Conformal 5-Block O-Grid Pure-Hex8 ISO 3449:2005 Fig. 2b FOPS Level II Hammer Generator.

Geometry (default Level II standard):
  - Flat impact face: Ø203 mm (inner flat radius 88.5 mm + R13 mm edge fillet -> r=101.5 mm at h=13 mm)
  - Conical bevel   : r=101.5 mm (h=13 mm) -> r=128.0 mm (h=75 mm)
  - Cylinder body   : Ø256 mm (r=128.0 mm) from h=75 mm to total height 584.0 mm
  - Mesh            : 3,190 nodes, 2,772 positive-Jacobian Hex8 elements
  - Mass calibration: exact Isolid=24 1-point center Jacobian volume -> exact density rho = m / V_1pt
                      (/RBODY Mass and J left blank so Radioss computes true 3D solid inertia!)

Supports both Y-up (default) and Z-up cab coordinate systems, optional automatic sloped-roof
minimum vertical clearance scanning (--cab-rad + --gap), pure /SET/GENERAL (HyperMesh 2026.1
strict compatibility), or legacy /GRNOD + /SURF/PART/EXT output.

Unit system: kg - mm - ms (Force=kN, Stress=GPa, Energy=J, Vel=mm/ms, g=0.00981 mm/ms^2)
"""

from __future__ import annotations

import argparse
import math
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set, Tuple

RULE = "#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|\n"
G_ACCEL = 0.00981  # mm/ms^2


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


def fmt_grnod_node(gid: int, title: str, ids: List[int]) -> str:
    out = [f"/GRNOD/NODE/{gid}\n", f"{title:<100s}\n"]
    for k in range(0, len(ids), 10):
        out.append("".join(f"{x:10d}" for x in ids[k : k + 10]) + "\n")
    return "".join(out)


def fmt_type7(
    iid: int,
    title: str,
    slav_id: int,
    mast_id: int,
    fric: float = 0.15,
    gapmin: float = 1.0,
    fscalegap: float = 0.80,
    stmin: float = 1.0,
    stfac: float = 1.0,
    inacti: int = 6,
    idel: int = 2,
    irem_gap: int = 2,
    iform: int = 2,
) -> str:
    # NOTE: Card 3 dtmin occupies 20 columns (cols 61-80) before Irem_gap (cols 81-90)!
    return (
        f"/INTER/TYPE7/{iid}\n"
        "#Title\n"
        f"{title:<100s}\n"
        "#  Slav_id   Mast_id      Istf      Ithe      Igap                Ibag      Idel     Icurv      Iadm\n"
        f"{slav_id:10d}{mast_id:10d}{4:10d}{0:10d}{2:10d}{'':10s}{0:10d}{idel:10d}{'':20s}\n"
        "#          Fscalegap             GAP_MAX             Fpenmax\n"
        f"{fscalegap:20.4f}{'':40s}\n"
        "#              Stmin               Stmax          %mesh_size               dtmin  Irem_gap   Irem_i2\n"
        f"{stmin:20.4f}{'':20s}{'':20s}{'':20s}{irem_gap:10d}{'':10s}\n"
        "#              Stfac                Fric              Gapmin              Tstart               Tstop\n"
        f"{stfac:20.4f}{fric:20.4f}{gapmin:20.4f}{'':40s}\n"
        "#      IBC                        Inacti                VisS                VisF              Bumult\n"
        f"{'000':>10s}{'':20s}{inacti:10d}{'':60s}\n"
        "#    Ifric    Ifiltr               Xfreq     Iform   sens_ID   fct_IDF            Ascale_F   fric_ID\n"
        f"{0:10d}{0:10d}{'':20s}{iform:10d}{'':50s}\n"
    )


def hammer_profile_radius(h_loc: float) -> float:
    """ISO 3449:2005 Fig. 2b exact outer radius for local axial height h_loc in [0, 584]."""
    if h_loc <= 0.0:
        return 88.5
    if h_loc < 13.0:
        dh = 13.0 - h_loc
        return 88.5 + math.sqrt(max(0.0, 13.0 * 13.0 - dh * dh))
    if h_loc < 75.0:
        t = (h_loc - 13.0) / (75.0 - 13.0)
        return 101.5 + t * (128.0 - 101.5)
    return 128.0


def hammer_h_local_at_r(r: float) -> float:
    """Inverse profile: local axial height of hammer underside at radial distance r."""
    if r <= 88.5:
        return 0.0
    if r <= 101.5:
        dr = r - 88.5
        return 13.0 - math.sqrt(max(0.0, 13.0 * 13.0 - dr * dr))
    if r <= 128.0:
        return 13.0 + (r - 101.5) * (75.0 - 13.0) / (128.0 - 101.5)
    return 9999.0


def hex_center_jacobian(p: List[Tuple[float, float, float]]) -> float:
    """Exact 1-point center Jacobian determinant * 8 (trilinear Hex8 volume matching Isolid=24)."""
    s_xi = [-1, 1, 1, -1, -1, 1, 1, -1]
    s_et = [-1, -1, 1, 1, -1, -1, 1, 1]
    s_zt = [-1, -1, -1, -1, 1, 1, 1, 1]
    gxi = [0.125 * sum(s_xi[i] * p[i][k] for i in range(8)) for k in range(3)]
    get = [0.125 * sum(s_et[i] * p[i][k] for i in range(8)) for k in range(3)]
    gzt = [0.125 * sum(s_zt[i] * p[i][k] for i in range(8)) for k in range(3)]
    det = (
        gxi[0] * (get[1] * gzt[2] - get[2] * gzt[1])
        - gxi[1] * (get[0] * gzt[2] - get[2] * gzt[0])
        + gxi[2] * (get[0] * gzt[1] - get[1] * gzt[0])
    )
    return det * 8.0


def build_ogrid_hammer(
    c1: float,
    c2: float,
    h_bot: float,
    up_axis: str = "Y",
    start_nid: int = 900002,
    start_eid: int = 900001,
) -> Tuple[List[Tuple[int, float, float, float]], List[Tuple[int, ...]], float, float, float]:
    """Build conformal 5-block O-Grid pure-Hex8 solid mesh for ISO 3449 Level II hammer."""
    nc = 6
    nr = 4
    core_frac = 0.52
    h_levels = [
        0.0, 2.5, 5.5, 9.0, 13.0, 23.0, 35.0, 48.0, 61.5, 75.0,
        110.0, 150.0, 195.0, 240.0, 285.0, 330.0, 375.0, 420.0, 465.0, 505.0, 545.0, 584.0,
    ]

    pts2d: List[Tuple[float, float]] = []
    core_id: Dict[Tuple[int, int], int] = {}
    for j in range(nc + 1):
        v = -core_frac + 2.0 * core_frac * j / nc
        for i in range(nc + 1):
            u = -core_frac + 2.0 * core_frac * i / nc
            core_id[(i, j)] = len(pts2d)
            pts2d.append((u, v))

    inner_loop = (
        [(i, 0) for i in range(nc)]
        + [(nc, j) for j in range(nc)]
        + [(nc - i, nc) for i in range(nc)]
        + [(0, nc - j) for j in range(nc)]
    )
    n_perim = len(inner_loop)
    ring_id: Dict[Tuple[int, int], int] = {}
    for idx_p, (ci, cj) in enumerate(inner_loop):
        u0, v0 = pts2d[core_id[(ci, cj)]]
        ang = math.atan2(v0, u0)
        u1, v1 = math.cos(ang), math.sin(ang)
        ring_id[(0, idx_p)] = core_id[(ci, cj)]
        for r in range(1, nr + 1):
            frac = r / nr
            ring_id[(r, idx_p)] = len(pts2d)
            pts2d.append((u0 + frac * (u1 - u0), v0 + frac * (v1 - v0)))

    quads2d: List[Tuple[int, int, int, int]] = []
    for j in range(nc):
        for i in range(nc):
            quads2d.append((core_id[(i, j)], core_id[(i + 1, j)], core_id[(i + 1, j + 1)], core_id[(i, j + 1)]))
    for r in range(nr):
        for p_idx in range(n_perim):
            pn = (p_idx + 1) % n_perim
            quads2d.append((ring_id[(r, p_idx)], ring_id[(r + 1, p_idx)], ring_id[(r + 1, pn)], ring_id[(r, pn)]))

    nodes: List[Tuple[int, float, float, float]] = []
    n_per_layer = len(pts2d)
    for k, hl in enumerate(h_levels):
        R = hammer_profile_radius(hl)
        hg = h_bot + hl
        for p_i, (u, v) in enumerate(pts2d):
            nid = start_nid + k * n_per_layer + p_i
            if up_axis == "Y":
                nodes.append((nid, c1 + R * u, hg, c2 + R * v))
            else:  # Z-up: center = (X, Y)
                nodes.append((nid, c1 + R * u, c2 + R * v, hg))

    coord_by_nid = {nid: (x, y, z) for nid, x, y, z in nodes}
    hexes: List[Tuple[int, ...]] = []
    tot_vol = 0.0
    min_vol = 1e30
    eid = start_eid
    for k in range(len(h_levels) - 1):
        b0 = start_nid + k * n_per_layer
        b1 = start_nid + (k + 1) * n_per_layer
        for q0, q1, q2, q3 in quads2d:
            n0, n1, n2, n3 = b0 + q0, b0 + q1, b0 + q2, b0 + q3
            n4, n5, n6, n7 = b1 + q0, b1 + q1, b1 + q2, b1 + q3
            vol = hex_center_jacobian([coord_by_nid[x] for x in (n0, n1, n2, n3, n4, n5, n6, n7)])
            if vol < 0.0:
                n1, n3 = n3, n1
                n5, n7 = n7, n5
                vol = hex_center_jacobian([coord_by_nid[x] for x in (n0, n1, n2, n3, n4, n5, n6, n7)])
            if vol <= 0.0:
                raise RuntimeError(f"Zero/negative Jacobian Hex8 elem {eid}: vol={vol}")
            tot_vol += vol
            if vol < min_vol:
                min_vol = vol
            hexes.append((eid, n0, n1, n2, n3, n4, n5, n6, n7))
            eid += 1

    up_idx = 1 if up_axis == "Y" else 2
    num_h = 0.0
    for _, n0, n1, n2, n3, n4, n5, n6, n7 in hexes:
        pts = [coord_by_nid[x] for x in (n0, n1, n2, n3, n4, n5, n6, n7)]
        v = hex_center_jacobian(pts)
        num_h += v * (sum(pt[up_idx] for pt in pts) / 8.0)
    cog_h = num_h / tot_vol
    return nodes, hexes, tot_vol, min_vol, cog_h


def _read_lines_with_includes(path: Path, seen: Set[Path] | None = None) -> List[str]:
    if seen is None:
        seen = set()
    rp = path.resolve()
    if rp in seen or not rp.exists():
        return []
    seen.add(rp)
    raw = rp.read_bytes()
    try:
        text = raw.decode("gbk")
    except UnicodeDecodeError:
        text = raw.decode("utf-8", errors="ignore")
    out: List[str] = []
    for line in text.splitlines():
        st = line.strip()
        if st.lower().startswith("#include"):
            toks = st.split(None, 1)
            if len(toks) == 2:
                rel = toks[1].strip().strip('"').strip("'")
                inc = Path(rel) if Path(rel).is_absolute() else (rp.parent / rel)
                out.extend(_read_lines_with_includes(inc, seen))
                continue
        out.append(line)
    return out


def scan_cab_for_gap(
    cab_path: Path,
    c1: float,
    c2: float,
    up_axis: str,
    target_gap: float,
    upper_offset_mm: float = 300.0,
    exclude_parts: Set[int] | None = None,
    prop_thick_override: Dict[int, float] | None = None,
) -> Tuple[float, List[int], str]:
    """Scan cab shell mesh (with optional #include files) to place hammer at exact vertical gap."""
    exclude = exclude_parts or set()
    lines = _read_lines_with_includes(cab_path)
    coords: Dict[int, Tuple[float, float, float]] = {}
    part_nodes: Dict[int, Set[int]] = defaultdict(set)
    part_props: Dict[int, int] = {}
    part_mats: Dict[int, int] = {}
    prop_thick: Dict[int, float] = dict(prop_thick_override or {})

    mode = None
    cur_pid = None
    n = len(lines)

    def next_data(idx: int, count: int) -> List[str]:
        res: List[str] = []
        j = idx + 1
        while j < n and len(res) < count:
            if not lines[j].startswith("#"):
                res.append(lines[j])
            j += 1
        return res

    for i, l in enumerate(lines):
        if l.startswith("/NODE"):
            mode = "NODE"
        elif l.startswith("/SHELL/") or l.startswith("/SH3N/"):
            mode = "SHELL"
            cur_pid = int(l.split("/")[2].strip())
        elif l.startswith("/"):
            mode = None
            if l.startswith("/PART/"):
                pid = int(l.split("/")[2].strip())
                d = next_data(i, 2)
                if len(d) >= 2:
                    pv = d[1].split()
                    part_props[pid] = int(pv[0]) if pv else 0
                    part_mats[pid] = int(pv[1]) if len(pv) > 1 else 0
            elif l.startswith("/PROP/SHELL/"):
                prid = int(l.split("/")[3].strip())
                d = next_data(i, 4)
                if len(d) >= 4:
                    th_str = d[3][20:40].strip()
                    if th_str:
                        try:
                            prop_thick[prid] = float(th_str)
                        except ValueError:
                            pass
        elif not l.startswith("#"):
            if mode == "NODE" and l[:10].strip().isdigit():
                nid = int(l[:10].strip())
                coords[nid] = (float(l[10:30]), float(l[30:50]), float(l[50:70]))
            elif mode == "SHELL" and cur_pid is not None and l[:10].strip().isdigit():
                toks = [int(t) for t in l.split()[1:] if t.isdigit()]
                part_nodes[cur_pid].update(toks[:4])

    # Auto-detect structural shell parts (exclude DLV-like elastic/unassigned if explicitly excluded)
    shell_parts = sorted(p for p in part_nodes if p not in exclude and part_mats.get(p, 0) != 0)
    if not shell_parts:
        raise RuntimeError(f"No structural shell parts found in {cab_path}")

    up_idx = 1 if up_axis == "Y" else 2
    h1_idx, h2_idx = (0, 2) if up_axis == "Y" else (0, 1)

    global_h_max = max(
        coords[nd][up_idx] for p in shell_parts for nd in part_nodes[p] if nd in coords
    )
    upper_parts = [
        p for p in shell_parts
        if any(coords[nd][up_idx] > global_h_max - upper_offset_mm for nd in part_nodes[p] if nd in coords)
    ]

    # Exact footprint check against hammer profile + shell half-thickness t/2
    h_bot_req = -1e18
    crit_msg = ""
    for p in shell_parts:
        thick = prop_thick.get(part_props.get(p, 0), 3.0)
        half_t = 0.5 * thick
        for nd in part_nodes[p]:
            if nd not in coords:
                continue
            pt = coords[nd]
            r = math.hypot(pt[h1_idx] - c1, pt[h2_idx] - c2)
            if r <= 135.0:
                hh = hammer_h_local_at_r(r)
                if hh > 1000.0:
                    continue
                req = (pt[up_idx] + half_t + target_gap) - hh
                if req > h_bot_req:
                    h_bot_req = req
                    crit_msg = (
                        f"PART {p} node {nd} "
                        f"(x={pt[0]:.1f}, y={pt[1]:.1f}, z={pt[2]:.1f}, r={r:.1f}, t/2={half_t:.2f}, h_ham={hh:.1f})"
                    )
    if h_bot_req < -1e17:
        raise RuntimeError(f"No cab nodes found under hammer footprint at ({c1}, {c2})")
    return h_bot_req, upper_parts, crit_msg


def parse_prop_thick_map(spec: str) -> Dict[int, float]:
    out: Dict[int, float] = {}
    if not spec:
        return out
    for item in spec.split(","):
        item = item.strip()
        if not item:
            continue
        k, v = item.split(":")
        out[int(k.strip())] = float(v.strip())
    return out


def generate_hammer_deck(
    out_path: Path,
    c1: float,
    c2: float,
    h_bot: float,
    up_axis: str = "Y",
    mass_kg: float = 227.0,
    energy_j: float = 11600.0,
    gap_mm: float = 10.0,
    label: str = "FOPS_Hammer_227kg",
    include_loads: bool = False,
    upper_parts: List[int] | None = None,
    use_set_general: bool = True,
    no_header: bool = False,
    version: int = 2022,
    mat_id: int = 901,
    prop_id: int = 903,
    part_id: int = 9001,
    rbody_id: int = 9001,
    start_nid: int = 900001,
    start_eid: int = 900001,
    include_mat_prop: bool = False,
) -> float:
    nodes, hexes, tot_vol, min_vol, cog_h = build_ogrid_hammer(
        c1, c2, h_bot, up_axis=up_axis, start_nid=start_nid + 1, start_eid=start_eid
    )
    rho = mass_kg / tot_vol
    v_imp = math.sqrt(2.0 * energy_j / mass_kg)
    v0 = -math.sqrt(max(0.0, v_imp * v_imp - 2.0 * G_ACCEL * gap_mm))

    master_nid = start_nid
    slave_nids = [nid for nid, _, _, _ in nodes]
    mx, my, mz = (c1, cog_h, c2) if up_axis == "Y" else (c1, c2, cog_h)

    lines: List[str] = ["#RADIOSS STARTER\n"]
    if not no_header:
        lines += [
            RULE,
            "/BEGIN\n",
            f"{label}\n",
            f"{version:10d}{0:10d}\n",
            f"{'kg':>20s}{'mm':>20s}{'ms':>20s}\n",
            f"{'kg':>20s}{'mm':>20s}{'ms':>20s}\n",
        ]
    lines += [
        RULE,
        f"## ISO 3449:2005 Fig. 2b Level II Pure-Hex8 Solid Hammer (O-Grid, {up_axis}-up)\n",
        f"## Center=({c1:.2f}, {c2:.2f}), {up_axis}_bot={h_bot:.3f} mm, CoG_{up_axis}={cog_h:.2f} mm\n",
        f"## Mass={mass_kg:.3f} kg | V_1pt={tot_vol:.1f} mm^3 | Calibrated RHO_I={rho:.10E} kg/mm^3\n",
        f"## Energy={energy_j:.1f} J | gap={gap_mm:.1f} mm | v_imp={v_imp:.5f} | v0={v0:.5f} mm/ms\n",
        RULE,
    ]

    if include_mat_prop:
        lines += [
            f"/MAT/ELAST/{mat_id}\n",
            "Steel_Hammer_227kg_Calibrated\n",
            "#              RHO_I\n",
            f"{rho:20.10E}\n",
            "#                  E                  nu\n",
            f"{212.0:20.4f}{0.288:20.4f}\n",
            RULE,
            f"/PROP/SOLID/{prop_id}\n",
            f"Solid_HEPH_Hammer_{prop_id}\n",
            "#   Isolid    Ismstr               Icpre  Itetra10     Inpts   Itetra4    Iframe                  dn\n",
            f"{24:10d}{4:10d}{'':10s}{1:10d}{'':60s}\n",
            "#                 qa                  qb                   h\n\n",
            "#         deltaT_min\n\n\n",
            RULE,
        ]

    lines += [
        "/NODE\n",
        "#  node_ID                  Xc                  Yc                  Zc\n",
        f"{master_nid:10d}{mx:20.8f}{my:20.8f}{mz:20.8f}\n",
    ]
    for nid, x, y, z in nodes:
        lines.append(f"{nid:10d}{x:20.8f}{y:20.8f}{z:20.8f}\n")
    lines.append(RULE)

    lines += [
        f"/PART/{part_id}\n",
        f"{label:<100s}\n",
        "#  prop_ID    mat_ID                         Thick\n",
        f"{prop_id:10d}{mat_id:10d}\n",
        RULE,
        f"/BRICK/{part_id}\n",
        "# brick_ID  node_ID1  node_ID2  node_ID3  node_ID4  node_ID5  node_ID6  node_ID7  node_ID8\n",
    ]
    for eid, n0, n1, n2, n3, n4, n5, n6, n7 in hexes:
        lines.append(f"{eid:10d}{n0:10d}{n1:10d}{n2:10d}{n3:10d}{n4:10d}{n5:10d}{n6:10d}{n7:10d}\n")
    lines.append(RULE)

    if use_set_general:
        lines.append(fmt_set_general(901, "FOPS_Hammer_RBODY_Slaves", "NODE", slave_nids) + RULE)
        lines.append(fmt_set_general(904, "FOPS_Hammer_Master_Node", "NODE", [master_nid]) + RULE)
        if include_loads:
            lines.append(fmt_set_general(902, "FOPS_Hammer_Part_Master", "PART", [part_id]) + RULE)
            u_parts = upper_parts or []
            lines.append(fmt_set_general(903, "FOPS_UpperCab_Slave_Parts", "PART", u_parts) + RULE)
            lines.append(fmt_set_general(905, "FOPS_SelfContact_Slave", "PART", u_parts) + RULE)
            lines.append(fmt_set_general(906, "FOPS_SelfContact_Master", "PART", u_parts) + RULE)
    else:
        lines.append(fmt_grnod_node(901, "FOPS_Hammer_RBODY_Slaves", slave_nids) + RULE)
        lines.append(fmt_grnod_node(904, "FOPS_Hammer_Master_Node", [master_nid]) + RULE)
        if include_loads:
            lines.append(f"/SURF/PART/EXT/902\n{'FOPS_Hammer_Ext_Surf':<100s}\n{part_id:10d}\n" + RULE)
            u_parts = upper_parts or []
            lines.append(f"/GRNOD/PART/903\n{'FOPS_UpperCab_Slave_Parts':<100s}\n" + "".join(f"{p:10d}" for p in u_parts[:10]) + "\n" + RULE)
            if len(u_parts) > 10:
                lines.append("".join(f"{p:10d}" for p in u_parts[10:]) + "\n")

    # Exact 100-col /RBODY Card 1 (Mass & J blank -> true 3D solid inertia!)
    lines.append(
        f"/RBODY/{rbody_id}\n"
        f"{label + '_RBODY':<100s}\n"
        "#  node_ID   sens_ID   Skew_ID    Ispher                Mass   grnd_ID     Ikrem      ICoG   surf_ID\n"
        f"{master_nid:10d}{'':50s}{901:10d}{'':10s}{3:10d}{'':10s}\n"
        "#               J_XX                J_YY                J_ZZ\n\n"
        "#               J_XY                J_YZ                J_XZ\n\n"
        "#  Ioptoff   Iexpams     Ifail\n\n"
        + RULE
    )

    if include_loads:
        vx, vy, vz = (0.0, v0, 0.0) if up_axis == "Y" else (0.0, 0.0, v0)
        lines += [
            "/INIVEL/TRA/1\n",
            f"{'FOPS_Hammer_InitVel_' + up_axis:<100s}\n",
            "#                 Vx                  Vy                  Vz  grnod_ID   skew_ID\n",
            f"{vx:20.6f}{vy:20.6f}{vz:20.6f}{904:10d}{0:10d}\n",
            "#            Tstart              Tstop\n\n",
            RULE,
            "/FUNCT/910\n",
            "Gravity_Constant_0p00981\n",
            "#                  X                   Y\n",
            f"{0.0:20.4f}{G_ACCEL:20.6f}\n",
            f"{1000.0:20.4f}{G_ACCEL:20.6f}\n",
            RULE,
            "/GRAV/1\n",
            f"{'FOPS_Hammer_Gravity_' + up_axis:<100s}\n",
            "#  fct_IDt       Dir   skew_ID sensor_ID  grnod_ID                       Ascale_x            Fscale_y\n",
            f"{910:10d}{up_axis:>10s}{0:10d}{0:10d}{904:10d}{'':10s}{1.0:20.4f}{-1.0:20.4f}\n",
            RULE,
            fmt_type7(260, "TYPE7_FOPS_Hammer_to_Cab", 903, 902, fric=0.15, gapmin=1.0, fscalegap=0.80, stmin=1.0, inacti=6, idel=2, irem_gap=2, iform=2),
            RULE,
            fmt_type7(261, "TYPE7_FOPS_UpperCab_Self", 905, 906, fric=0.15, gapmin=0.5, fscalegap=0.80, stmin=1.0, inacti=6, idel=2, irem_gap=2, iform=2),
            RULE,
            "/TH/NODE/20\n",
            "TH_FOPS_Hammer_Master\n",
            "#  var_ID1   var_ID2   var_ID3   var_ID4   var_ID5   var_ID6   var_ID7   var_ID8   var_ID9  var_ID10\n",
            "DEF\n",
            "#  node_ID   skew_ID                                         node_name\n",
            f"{master_nid:10d}{0:10d}{'Hammer_Master':<40s}\n",
            RULE,
            "/TH/RBODY/21\n",
            "TH_FOPS_Hammer_RBODY\n",
            "#  var_ID1   var_ID2   var_ID3   var_ID4   var_ID5   var_ID6   var_ID7   var_ID8   var_ID9  var_ID10\n",
            "DEF\n",
            "#  Obj_ID1\n",
            f"{rbody_id:10d}\n",
            RULE,
            "/TH/INTER/22\n",
            "TH_FOPS_Hammer_Contact\n",
            "#  var_ID1   var_ID2   var_ID3   var_ID4   var_ID5   var_ID6   var_ID7   var_ID8   var_ID9  var_ID10\n",
            "DEF\n",
            "#  Obj_ID1\n",
            f"{260:10d}\n",
            RULE,
        ]

    lines.append("/END\n")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("".join(lines), encoding="utf-8")

    print(f"[OK] Generated {out_path}")
    print(f"  Axis={up_axis}-up | Center=({c1:.2f}, {c2:.2f}) | {up_axis}_bot={h_bot:.3f} mm | CoG_{up_axis}={cog_h:.2f} mm")
    print(f"  Mesh: {len(nodes)} nodes, {len(hexes)} Hex8 elems | V_1pt={tot_vol:.1f} mm^3 | min_vol={min_vol:.1f} mm^3")
    print(f"  rho={rho:.10E} kg/mm^3 -> exact {mass_kg:.3f} kg | v_imp={v_imp:.5f} | v0={v0:.5f} mm/ms (gap={gap_mm:.1f} mm)")
    return rho


def main() -> None:
    parser = argparse.ArgumentParser(description="ISO 3449 Level II 227 kg Pure-Hex8 O-Grid FOPS Hammer Generator")
    parser.add_argument("--center", type=float, nargs=2, default=[0.0, 0.0], metavar=("C1", "C2"),
                        help="Horizontal center coords: (X Z) for Y-up, (X Y) for Z-up")
    parser.add_argument("--up-axis", choices=["Y", "Z"], default="Y", help="Vertical axis (default Y)")
    parser.add_argument("--bottom", type=float, default=None, help="Hammer underside coordinate along up-axis")
    parser.add_argument("--cab-rad", type=Path, default=None, help="Optional cab .inc/.rad to auto-scan exact gap")
    parser.add_argument("--gap", type=float, default=10.0, help="Target vertical clearance gap (mm), default 10.0")
    parser.add_argument("--exclude-parts", type=str, default="3785", help="Comma-separated part IDs to exclude (e.g. DLV)")
    parser.add_argument("--prop-thick", type=str, default="", help="Optional PROP:THICK fallback map e.g. '1:3.0,2:4.0'")
    parser.add_argument("--mass", type=float, default=227.0, help="Hammer mass (kg), default 227.0")
    parser.add_argument("--energy", type=float, default=11600.0, help="Impact energy (J), default 11600.0")
    parser.add_argument("--label", type=str, default="FOPS_Hammer_227kg", help="Run/part label")
    parser.add_argument("--include-loads", action="store_true", help="Include INIVEL, GRAV, TYPE7 contacts, TH")
    parser.add_argument("--include-mat-prop", action="store_true", help="Embed /MAT/ELAST & /PROP/SOLID inside output")
    parser.add_argument("--legacy-sets", action="store_true", help="Use /GRNOD + /SURF/PART/EXT instead of /SET/GENERAL")
    parser.add_argument("--no-header", action="store_true", help="Omit /BEGIN header (emit modular .inc)")
    parser.add_argument("--version", type=int, default=2022, help="Radioss /BEGIN version (default 2022)")
    parser.add_argument("--out", type=Path, required=True, help="Output .rad / .inc path")
    args = parser.parse_args()

    c1, c2 = args.center
    upper_parts: List[int] = []
    if args.cab_rad is not None:
        excl = {int(x) for x in args.exclude_parts.split(",") if x.strip().isdigit()}
        h_bot, upper_parts, crit = scan_cab_for_gap(
            args.cab_rad, c1, c2, args.up_axis, args.gap,
            exclude_parts=excl,
            prop_thick_override=parse_prop_thick_map(args.prop_thick),
        )
        print(f"  Controlling roof point: {crit}")
        print(f"  Upper cab contact parts ({len(upper_parts)}): {upper_parts}")
    elif args.bottom is not None:
        h_bot = args.bottom
    else:
        h_bot = 0.0

    inc_mp = args.include_mat_prop or (not args.no_header and not args.include_loads)
    generate_hammer_deck(
        out_path=args.out,
        c1=c1,
        c2=c2,
        h_bot=h_bot,
        up_axis=args.up_axis,
        mass_kg=args.mass,
        energy_j=args.energy,
        gap_mm=args.gap,
        label=args.label,
        include_loads=args.include_loads,
        upper_parts=upper_parts,
        use_set_general=not args.legacy_sets,
        no_header=args.no_header,
        version=args.version,
        include_mat_prop=inc_mp,
    )


if __name__ == "__main__":
    main()
