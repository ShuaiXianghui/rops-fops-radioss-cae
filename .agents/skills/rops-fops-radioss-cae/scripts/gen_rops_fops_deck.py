#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Modular Radioss 2022-2026.1 ROPS & FOPS Deck Scaffolder (Pure /SET/GENERAL).

Generates:
  - common/04_rops_loads_sensors.inc (4-Sensor dual-criterion chain, /BCS, /FUNCT_SMOOTH,
                                      /IMPDISP, /CLOAD, /TH; exact 100-col TYPE7 templates)
  - run_rops/<run>_0000.rad & _0001..0003.rad (optimized 585 ms schedule, H3D=5.0 ms, CST=0.00095)
  - run_fops_<case>/<case>_0000.rad & _0001.rad (50 ms ballistic, NO /ADYREL, H3D=0.5, CST=0.00080)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from standards_calc import calc_fops_iso3449, calc_rops_iso3471, format_summary

RULE = "#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|"


def fmt_set_general(sid: int, title: str, key: str, ids: List[int]) -> str:
    out = [
        f"/SET/GENERAL/{sid}",
        "#title",
        f"{title:<100s}",
        "#KEY             ID1       ID2       ID3       ID4       ID5       ID6       ID7       ID8       ID9",
    ]
    if not ids:
        out.append(f"{key:<10s}")
        return "\n".join(out)
    out.append(f"{key:<10s}" + "".join(f"{x:10d}" for x in ids[:9]))
    for k in range(9, len(ids), 9):
        out.append("          " + "".join(f"{x:10d}" for x in ids[k : k + 9]))
    return "\n".join(out)


def fmt_funct_smooth(fid: int, title: str, pts: List[Tuple[float, float]]) -> str:
    lines = [
        f"/FUNCT_SMOOTH/{fid}",
        title,
        "#           Ascale_x            Fscale_y            Ashift_x            Fshift_y",
        "",
        "#                  X                   Y",
    ]
    for x, y in pts:
        lines.append(f"{x:20.3f}{y:20.3f}")
    lines.append(RULE)
    return "\n".join(lines)


def fmt_type7_note(cid: int, title: str, slav_id: int, mast_id: int, sens_id: int = 0, fpenmax: float = 0.0) -> str:
    fp_str = f"{fpenmax:20.4f}" if fpenmax > 0 else " " * 20
    sens_str = f"{sens_id:10d}" if sens_id > 0 else " " * 10
    # Card 3 dtmin = 20 cols (61-80) before Irem_gap (81-90)
    return "\n".join([
        f"/INTER/TYPE7/{cid}",
        "#Title",
        f"{title:<100s}",
        "#  Slav_id   Mast_id      Istf      Ithe      Igap                Ibag      Idel     Icurv      Iadm",
        f"{slav_id:10d}{mast_id:10d}{4:10d}{0:10d}{2:10d}{'':10s}{0:10d}{1:10d}{'':20s}",
        "#          Fscalegap             GAP_MAX             Fpenmax",
        f"{0.80:20.4f}{'':20s}{fp_str}",
        "#              Stmin               Stmax          %mesh_size               dtmin  Irem_gap   Irem_i2",
        f"{1.00:20.4f}{'':20s}{'':20s}{'':20s}{0:10d}{'':10s}",
        "#              Stfac                Fric              Gapmin              Tstart               Tstop",
        f"{1.00:20.4f}{0.10:20.4f}{0.50:20.4f}{'':40s}",
        "#      IBC                        Inacti                VisS                VisF              Bumult",
        f"{'000':>10s}{'':20s}{6:10d}{'':60s}",
        "#    Ifric    Ifiltr               Xfreq     Iform   sens_ID   fct_IDF            Ascale_F   fric_ID",
        f"{0:10d}{0:10d}{'':20s}{2:10d}{sens_str}{'':40s}",
        RULE,
    ])


def write_starter(path: Path, run_name: str, version: int, includes: List[str], comment: str) -> None:
    content = "\n".join([
        "#RADIOSS STARTER",
        RULE,
        "/BEGIN",
        run_name,
        f"{version:10d}{0:10d}",
        f"{'kg':>20s}{'mm':>20s}{'ms':>20s}",
        f"{'kg':>20s}{'mm':>20s}{'ms':>20s}",
        RULE,
        f"## {comment}",
        *[f"#include {inc}" for inc in includes],
        RULE,
        "/END",
    ]) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_rops_engine(
    path: Path, run_name: str, step: int, version: int, tend: float, adyrel: float,
    cst: float, tfile_dt: float, h3d_dt: float, extra_lines: List[str]
) -> None:
    lines = [
        f"/RUN/{run_name}/{step}/",
        f"{tend:.3f}",
        "/STOP",
        "0.0                 0.0                 0.0                 1         1         0",
        "/MON/ON",
        "/PRINT/-500/55",
        f"/VERS/{version}",
        "/DT/NODA/CST/0",
        f"{0.9000:<20.4f}{cst:<20.6f}0.0",
        "/ADYREL",
        f"{adyrel:.3f}",
        "/TFILE/0",
        f"{tfile_dt:.4f}",
        "/H3D/DT",
        f"{0.0:<20.4f}{h3d_dt:<20.4f}",
        "/H3D/ELEM/EPSP",
        "/H3D/ELEM/VONM",
        "/H3D/NODA/DMASS",
        "/H3D/NODA/VEL",
        "/H3D/SHELL/EPSP/NPT=LOWER",
        "/H3D/SHELL/EPSP/NPT=UPPER",
        "/H3D/SHELL/TENS/STRESS/NPT=LOWER",
        "/H3D/SHELL/TENS/STRESS/NPT=UPPER",
        *extra_lines,
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_fops_engine(path: Path, run_name: str, version: int, tend: float, cst: float, tfile_dt: float, h3d_dt: float) -> None:
    lines = [
        f"/RUN/{run_name}/1/",
        f"{tend:.3f}",
        "/STOP",
        "0.0                 0.0                 0.0                 1         1         0",
        "/MON/ON",
        "/PRINT/-500/55",
        f"/VERS/{version}",
        "## FOPS explicit drop impact: NO /ADYREL or /DYREL!",
        "/DT/NODA/CST/0",
        f"{0.9000:<20.4f}{cst:<20.6f}0.0",
        "/TFILE/0",
        f"{tfile_dt:.4f}",
        "/H3D/DT",
        f"{0.0:<20.4f}{h3d_dt:<20.4f}",
        "/H3D/ELEM/EPSP",
        "/H3D/ELEM/VONM",
        "/H3D/NODA/DMASS",
        "/H3D/NODA/VEL",
        "/H3D/SHELL/EPSP/NPT=LOWER",
        "/H3D/SHELL/EPSP/NPT=UPPER",
        "/H3D/SHELL/TENS/STRESS/NPT=LOWER",
        "/H3D/SHELL/TENS/STRESS/NPT=UPPER",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Scaffold modular ROPS/FOPS Radioss decks from JSON config")
    parser.add_argument("-c", "--config", type=Path, required=True, help="JSON config file (see config_example.json)")
    parser.add_argument("-o", "--out", type=Path, required=True, help="Output simulation root directory")
    args = parser.parse_args()

    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    ver = int(cfg.get("radioss_version", 2022))
    rops_t = calc_rops_iso3471(cfg["machine_mass_kg"], cfg.get("machine_category", "wheeled_earthmoving"))
    fops_t = calc_fops_iso3449(cfg.get("fops", {}).get("level", 2), cfg.get("fops", {}).get("hammer_mass_kg"))
    print(format_summary(rops_t, fops_t))

    out_root = args.out
    common = out_root / "common"
    common.mkdir(parents=True, exist_ok=True)

    r = cfg["rops"]
    ids = r["ids"]
    t = r["timing_ms"]
    d = r["directions"]
    emit_contacts = r.get("emit_type7_contacts", False)

    loads_lines = [
        "#RADIOSS STARTER",
        f"## {cfg['project_name']} ROPS 3-Step Continuous Loading (Pure /SET/GENERAL)",
        f"## GB/T 17922-2014 / ISO 3471:2008 | M = {cfg['machine_mass_kg']:.1f} kg",
        f"##   Side: F >= {rops_t.side_force_kN:.3f} kN AND W >= {rops_t.side_energy_J:.2f} J"
        f" | Top: F >= {rops_t.vert_force_kN:.3f} kN | Long: F >= {rops_t.long_force_kN:.3f} kN",
        RULE,
        fmt_set_general(501, "ROPS_Side_Master", "NODE", [ids["side_master_node"]]), RULE,
        fmt_set_general(502, "ROPS_Top_Master",  "NODE", [ids["top_master_node"]]),  RULE,
        fmt_set_general(503, "ROPS_Long_Master", "NODE", [ids["long_master_node"]]), RULE,
        "/SENSOR/RBODY/1",
        "ROPS_Side_Force_Sens",
        "#             Tdelay",
        f"{0.0:20.1f}",
        "# rbody_ID       DIR                Fmin                Fmax                Tmin",
        f"{ids['side_rbody_id']:10d}{'TF':>10s}{'':20s}{rops_t.side_force_kN:20.3f}{1.0:20.2f}",
        RULE,
        "/SENSOR/WORK/2",
        "ROPS_Side_Work_Sens",
        "#             Tdelay",
        f"{0.0:20.1f}",
        "# node_ID1  node_ID2                Wmax                Tmin",
        f"{ids['side_master_node']:10d}{'':10s}{rops_t.side_energy_J:20.2f}{1.0:20.2f}",
        "#  sect_ID    int_ID  rbody_ID  rwall_ID",
        f"{'':20s}{ids['side_rbody_id']:10d}",
        RULE,
        "/SENSOR/AND/3",
        "ROPS_Side_AND",
        "#             Tdelay",
        f"{0.0:20.1f}",
        "# sens_ID1  sens_ID2",
        f"{2:10d}{1:10d}",
        RULE,
        "/SENSOR/NOT/4",
        "ROPS_Side_NOT_StopContact",
        "#             Tdelay",
        f"{0.0:20.1f}",
        "# sens_ID1",
        f"{3:10d}",
        RULE,
        "/BCS/10",
        "ROPS_Side_Guide_BC",
        "#  Tra rot   skew_ID  grnod_ID",
        f"{d['side_guide_tra']:>6s} 111{0:10d}{501:10d}",
        RULE,
    ]
    if emit_contacts:
        loads_lines += [
            fmt_type7_note(ids["side_contact_id"], "side1", ids["side_slave_set"], ids["side_master_set"], sens_id=4, fpenmax=0.80),
            fmt_type7_note(ids["top_contact_id"],  "top1",  ids["top_slave_set"],  ids["top_master_set"]),
            fmt_type7_note(ids["long_contact_id"], "long",  ids["long_slave_set"], ids["long_master_set"]),
        ]
    loads_lines += [
        fmt_funct_smooth(10, "ROPS_Side_Disp_Curve", [
            (0.0, 0.0), (1.0, 0.0), (t["step1_load_peak"], r["side_max_disp_mm"]), (t["step1_unload_end"], 0.0)
        ]),
        fmt_funct_smooth(11, "ROPS_Top_Force_Curve", [
            (0.0, 0.0), (t["step2_load_start"], 0.0), (t["step2_load_peak"], rops_t.vert_force_kN),
            (t["step2_hold_end"], rops_t.vert_force_kN), (t["step2_unload_end"], 0.0)
        ]),
        fmt_funct_smooth(12, "ROPS_Long_Force_Curve", [
            (0.0, 0.0), (t["step3_load_start"], 0.0), (t["step3_load_peak"], rops_t.long_force_kN),
            (t["step3_hold_end"], rops_t.long_force_kN), (t["step3_unload_end"], 0.0)
        ]),
        "/IMPDISP/1",
        "ROPS_Side_ImpDisp",
        "#   Ifunct       DIR     Iskew   Isensor   Gnod_id     Frame     Icoor",
        f"{10:10d}{d['side_dir']:>10s}{0:10d}{0:10d}{501:10d}{'':10s}{0:10d}",
        "#            Scale_x             Scale_y              Tstart               Tstop",
        f"{'':20s}{d['side_sign']:20.2f}{0.0:20.1f}",
        RULE,
        "/CLOAD/1",
        "ROPS_Top_Cload",
        "#funct_IDT       Dir   skew_ID sensor_ID  grnod_ID                       Ascalex             Fscaley",
        f"{11:10d}{d['top_dir']:>10s}{0:10d}{0:10d}{502:10d}{'':30s}{d['top_sign']:20.2f}",
        RULE,
        "/CLOAD/2",
        "ROPS_Long_Cload",
        "#funct_IDT       Dir   skew_ID sensor_ID  grnod_ID                       Ascalex             Fscaley",
        f"{12:10d}{d['long_dir']:>10s}{0:10d}{0:10d}{503:10d}{'':30s}{d['long_sign']:20.2f}",
        RULE,
        "/TH/NODE/20",
        "TH_ROPS_Plate_Masters",
        "#  var_ID1   var_ID2   var_ID3   var_ID4   var_ID5   var_ID6   var_ID7   var_ID8   var_ID9  var_ID10",
        "DEF",
        "#  node_ID   skew_ID                                         node_name",
        f"{ids['side_master_node']:10d}{0:10d}Side_Master",
        f"{ids['top_master_node']:10d}{0:10d}Top_Master",
        f"{ids['long_master_node']:10d}{0:10d}Long_Master",
        RULE,
        "/TH/INTER/21",
        "TH_ROPS_Contacts",
        "#  var_ID1   var_ID2   var_ID3   var_ID4   var_ID5   var_ID6   var_ID7   var_ID8   var_ID9  var_ID10",
        "DEF",
        "#  Obj_ID1   Obj_ID2   Obj_ID3",
        f"{ids['side_contact_id']:10d}{ids['top_contact_id']:10d}{ids['long_contact_id']:10d}",
        RULE,
        "/END",
    ]
    (common / "04_rops_loads_sensors.inc").write_text("\n".join(loads_lines) + "\n", encoding="utf-8")

    # ROPS run folder
    rops_dir = out_root / "run_rops"
    r_name = r["run_name"]
    write_starter(
        rops_dir / f"{r_name}_0000.rad", r_name, ver,
        [
            "../common/02_mat_prop_rops.inc",
            "../common/01_cab_mesh_welds_clean.inc",
            "../common/03_rops_rig_clean.inc",
            "../common/04_rops_loads_sensors.inc",
        ],
        f"{cfg['project_name']} ROPS 3-Step Continuous Crush (ISO 3471, M={cfg['machine_mass_kg']} kg)",
    )
    top_spr = " ".join(str(x) for x in ids.get("top_follower_springs", []))
    long_spr = " ".join(str(x) for x in ids.get("long_follower_springs", []))
    write_rops_engine(
        rops_dir / f"{r_name}_0001.rad", r_name, 1, ver,
        t["step1_end"], t["step1_adyrel"], r["dt_target_ms"], r["tfile_dt_ms"], r["h3d_dt_ms"],
        ["/BCS/ROT/XYZ", f"{ids['top_master_node']} {ids['long_master_node']}"],
    )
    write_rops_engine(
        rops_dir / f"{r_name}_0002.rad", r_name, 2, ver,
        t["step2_end"], t["step2_adyrel"], r["dt_target_ms"], r["tfile_dt_ms"], r["h3d_dt_ms"],
        [
            "/BCS/ROT/XYZ", f"{ids['top_master_node']} {ids['long_master_node']}",
            "/BCS/TRA/XZ", f"{ids['top_master_node']}",
            *(["/DEL/SPRING/1", top_spr] if top_spr else []),
        ],
    )
    write_rops_engine(
        rops_dir / f"{r_name}_0003.rad", r_name, 3, ver,
        t["step3_end"], t["step3_adyrel"], r["dt_target_ms"], r["tfile_dt_ms"], r["h3d_dt_ms"],
        [
            "/BCS/ROT/XYZ", f"{ids['long_master_node']}",
            "/BCS/TRA/YZ", f"{ids['long_master_node']}",
            *(["/DEL/SPRING/1", long_spr] if long_spr else []),
        ],
    )

    # FOPS run folders
    fops_cfg = cfg.get("fops", {})
    for case in fops_cfg.get("cases", []):
        cname = case["run_name"]
        fdir = out_root / f"run_{case['folder']}"
        write_starter(
            fdir / f"{cname}_0000.rad", cname, ver,
            [
                "../common/02_mat_prop_fops.inc",
                "../common/01_cab_mesh_welds_clean.inc",
                case["hammer_inc"],
            ],
            f"{cfg['project_name']} FOPS Level {fops_t.level} ({case['folder']}, {fops_t.energy_J:.0f} J)",
        )
        write_fops_engine(
            fdir / f"{cname}_0001.rad", cname, ver,
            fops_cfg.get("t_end_ms", 50.0),
            fops_cfg.get("dt_target_ms", 0.00080),
            fops_cfg.get("tfile_dt_ms", 0.10),
            fops_cfg.get("h3d_dt_ms", 0.50),
        )

    print(f"[OK] Scaffolded modular ROPS/FOPS suite under {out_root}")


if __name__ == "__main__":
    main()
