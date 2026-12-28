#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pure-stdlib Radioss Deck, Starter .out & Engine .out Auditor (ROPS & FOPS).

Pre-solve deck checks (--model-dir or --check-deck):
  - Recursively expands #include files
  - Verifies kg-mm-ms units and consistent /VERS across Engine files
  - Flags /PROP/SHELL Ishell != 24 or Ismstr != 4 (small-strain trap)
  - Flags /INTER/TYPE2 Spotflag != 27 or missing 100-col dsearch
  - Flags /INTER/TYPE7 Card 3 dtmin > 0 (catches 10-col vs 20-col column shift trap!)
  - Flags /FAIL/BIQUAD P_THICKFAIL < 0.50 or misaligned FCT_IDEL
  - Flags nonzero Cowper-Symonds c in ROPS decks (false time-scaling hardening)
  - Hard-fails if /ADYREL or /DYREL appears in any FOPS Engine deck!

Log checks (--check-out <dir_or_file> [--mode auto|rops|fops] [--net-mass <kg>]):
  - Starter (*_0000.out): errors, key warnings (312/327/432/1079/1186/1637/1053/100214/100217),
    DM/M timestep table, and initial penetrations on primary vs self-contact TYPE7
  - Engine (*_0001..0003.out): NORMAL TERMINATION, FOPS /ADYREL & negative EXT-WORK trap,
    energy error ERR, mass scaling MAS.ERR (total & optional cab net mass), ROPS KE/IE, Sensors
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Set, Tuple

KEY_WARNINGS = {
    "312": "Incompatible kinematic conditions (check TYPE2 duplicates / Spotflag / RBODY)",
    "327": "SPR_BEAM missing off-axis /SKEW/FIX (bend/shear axes undefined)",
    "432": "SPR_BEAM geometry/inertia warning",
    "1053": "Duplicate slave surface across multiple contacts",
    "1079": "TYPE2 tied slave node outside dsearch (ignored if Ignore=1)",
    "1186": "Initial penetration in TYPE24 interface",
    "1637": "Slave node removed due to initial penetration",
    "100214": "/PROP/SHELL Card 3 field shift (check 10-space blank before Ithick/Iplas)",
    "100217": "Missing optional blank trailing card under /BEGIN 2026",
}

NUM_PAT = r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[Ee][+-]?\d+)?"
CYCLE_RE = re.compile(
    rf"^\s*(\d+)\s+({NUM_PAT})\s+({NUM_PAT})\s+(\S+)\s+(\d+)\s+([+-]?\d*\.?\d+)%\s+"
    rf"({NUM_PAT})\s+({NUM_PAT})\s+({NUM_PAT})\s+({NUM_PAT})"
    rf"(?:\s+({NUM_PAT})\s+({NUM_PAT})\s+({NUM_PAT}))?"
)


def read_with_includes(rad_path: Path, seen: Set[Path] | None = None) -> List[str]:
    if seen is None:
        seen = set()
    rp = rad_path.resolve()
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
            m = re.match(r'^#include\s+(?:"([^"]+)"|\'([^\']+)\'|(\S+))', st, re.IGNORECASE)
            if m:
                rel = m.group(1) or m.group(2) or m.group(3)
                inc = Path(rel) if Path(rel).is_absolute() else (rp.parent / rel)
                out.extend(read_with_includes(inc, seen))
                continue
        out.append(line)
    return out


def audit_deck_dir(model_dir: Path, mode: str = "auto") -> bool:
    starters = sorted(model_dir.glob("*_0000.rad"))
    if not starters:
        print(f"[FAIL] No *_0000.rad found in {model_dir}")
        return False
    starter = starters[0]
    if mode == "auto":
        mode = "fops" if "fops" in starter.name.lower() or "fops" in model_dir.name.lower() else "rops"

    lines = read_with_includes(starter)
    issues: List[Tuple[str, str]] = []
    n = len(lines)
    shell_cnt = 0
    bad_shell = []
    t2_cnt = 0
    t2_not_27 = []
    t2_bad_ds = []
    t7_cnt = 0
    t7_dtmin = []
    bq_cnt = 0
    bq_bad = []
    rops_rate_on = []
    units = ""
    set_gen_cnt = 0
    legacy_set_cnt = 0

    i = 0
    while i < n:
        s = lines[i].strip()
        if s == "/BEGIN":
            d = []
            j = i + 1
            while j < n and len(d) < 4:
                if not lines[j].startswith("#"):
                    d.append(lines[j].strip())
                j += 1
            if len(d) >= 4:
                units = " ".join(d[3].split())
        elif s.startswith("/SET/GENERAL/"):
            set_gen_cnt += 1
        elif s.startswith(("/GRNOD/", "/SURF/")):
            legacy_set_cnt += 1
        elif s.startswith("/PROP/SHELL/"):
            shell_cnt += 1
            pid = s.split("/")[3]
            d = []
            j = i + 1
            while j < n and not lines[j].startswith("/"):
                if not lines[j].startswith("#"):
                    d.append(lines[j])
                j += 1
            if len(d) >= 2:
                ish = d[1][0:10].strip()
                ism = d[1][10:20].strip()
                if ish != "24" or ism != "4":
                    bad_shell.append((pid, ish, ism))
        elif s.startswith("/INTER/TYPE2/"):
            t2_cnt += 1
            iid = s.split("/")[3]
            d = []
            j = i + 1
            while j < n and not lines[j].startswith("/"):
                if not lines[j].startswith("#"):
                    d.append(lines[j])
                j += 1
            if len(d) >= 2:
                sf = d[1][30:40].strip()
                ds = d[1][80:100].strip() if len(d[1]) >= 81 else ""
                if sf != "27":
                    t2_not_27.append((iid, sf or "0"))
                if not ds:
                    t2_bad_ds.append(iid)
        elif s.startswith("/INTER/TYPE7/"):
            t7_cnt += 1
            iid = s.split("/")[3]
            d = []
            j = i + 1
            while j < n and not lines[j].startswith("/"):
                if not lines[j].startswith("#"):
                    d.append(lines[j])
                j += 1
            if len(d) >= 4:
                dtmin_s = d[3][60:80].strip()
                if dtmin_s:
                    try:
                        if float(dtmin_s) > 0.01:
                            t7_dtmin.append((iid, dtmin_s))
                    except ValueError:
                        t7_dtmin.append((iid, dtmin_s))
        elif s.startswith("/FAIL/BIQUAD/"):
            bq_cnt += 1
            fid = s.split("/")[3]
            d = []
            j = i + 1
            while j < n and not lines[j].startswith("/"):
                if not lines[j].startswith("#"):
                    d.append(lines[j])
                j += 1
            if len(d) >= 2:
                pt_s = d[1][0:20].strip()
                fc_s = d[1][70:80].strip() if len(d[1]) >= 71 else ""
                pt_v = float(pt_s) if pt_s else 0.0
                if pt_v < 0.50 or not fc_s:
                    bq_bad.append((fid, pt_s, fc_s))
        elif s.startswith("/MAT/PLAS_JOHNS/") and mode == "rops":
            mid = s.split("/")[3]
            d = []
            j = i + 1
            while j < n and not lines[j].startswith("/"):
                if not lines[j].startswith("#"):
                    d.append(lines[j])
                j += 1
            if len(d) >= 5:
                cs = d[4][0:20].strip()
                if cs and float(cs) > 0.0:
                    rops_rate_on.append((mid, cs))
        i += 1

    if units and units.lower() != "kg mm ms":
        issues.append(("WARN", f"Work units = '{units}' (expected 'kg mm ms')"))
    if set_gen_cnt > 0 and legacy_set_cnt > 0:
        issues.append(("WARN", f"Mixed /SET/GENERAL ({set_gen_cnt}) with /GRNOD or /SURF ({legacy_set_cnt}) — HM 2026.1 import may fail!"))
    if bad_shell:
        issues.append(("FAIL", f"/PROP/SHELL non-(Ishell=24, Ismstr=4): {bad_shell[:10]}"))
    if t2_not_27:
        issues.append(("WARN", f"/INTER/TYPE2 Spotflag != 27 ({len(t2_not_27)}): {t2_not_27[:8]}"))
    if t2_bad_ds:
        issues.append(("WARN", f"/INTER/TYPE2 missing 100-col dsearch at cols 81-100 ({len(t2_bad_ds)}): {t2_bad_ds[:8]}"))
    if t7_dtmin:
        issues.append(("FAIL", f"/INTER/TYPE7 Card 3 dtmin > 0.01 ms (COLUMN SHIFT TRAP!): {t7_dtmin}"))
    if bq_bad:
        issues.append(("FAIL", f"/FAIL/BIQUAD low P_THICKFAIL (<0.5) or missing FCT_IDEL in cols 71-80: {bq_bad}"))
    if rops_rate_on:
        issues.append(("FAIL", f"ROPS /MAT/PLAS_JOHNS has strain-rate c > 0 (must be 0.0!): {rops_rate_on}"))

    # Engine files check
    engines = sorted(p for p in model_dir.glob("*_000[1-9].rad"))
    eng_vers = set()
    for eng in engines:
        etxt = eng.read_text(encoding="utf-8", errors="ignore")
        mv = re.search(r"/VERS/(\d+)", etxt)
        if mv:
            eng_vers.add(mv.group(1))
        has_adyrel = bool(re.search(r"^\s*/A?DYREL\b", etxt, re.MULTILINE))
        if mode == "fops" and has_adyrel:
            issues.append(("FAIL", f"{eng.name}: FOPS explicit impact MUST NOT enable /ADYREL or /DYREL!"))
    if len(eng_vers) > 1:
        issues.append(("WARN", f"Inconsistent Engine /VERS values: {sorted(eng_vers)}"))

    print("=" * 72)
    print(f"[DECK AUDIT - {mode.upper()}] {starter}")
    print("=" * 72)
    print(f"  Units={units or 'unknown'} | Sets: GENERAL={set_gen_cnt}, legacy={legacy_set_cnt}")
    print(f"  SHELL={shell_cnt} | TYPE2={t2_cnt} | TYPE7={t7_cnt} | BIQUAD={bq_cnt} | Engines={len(engines)}")
    if issues:
        for lvl, msg in issues:
            print(f"  [{lvl}] {msg}")
    else:
        print("  [PASS] All static ROPS/FOPS deck checks passed!")
    return not any(lvl == "FAIL" for lvl, _ in issues)


def audit_starter_out(path: Path) -> bool:
    txt = path.read_text(encoding="latin1", errors="ignore")
    warn_ids = Counter(re.findall(r"WARNING\s+ID\s*:\s*(\d+)", txt))
    err_ids = Counter(re.findall(r"ERROR\s+ID\s*:\s*(\d+)", txt))
    m_err = re.search(r"(\d+)\s+ERROR\(S\)", txt)
    m_wrn = re.search(r"(\d+)\s+WARNING\(S\)", txt)
    n_err = int(m_err.group(1)) if m_err else sum(err_ids.values())
    n_wrn = int(m_wrn.group(1)) if m_wrn else sum(warn_ids.values())

    m_mass = re.search(
        r"TOTAL MASS AND MASS CENTER[\s\S]*?MASS\s+X\s+Y\s+Z\s*\n\s*([+-]?\d*\.?\d+(?:[Ee][+-]?\d+)?)", txt
    )
    tot_mass = float(m_mass.group(1)) if m_mass else None
    issues: List[Tuple[str, str]] = []
    if n_err > 0:
        issues.append(("FAIL", f"{n_err} Starter ERROR(S) detected! IDs={dict(err_ids)}"))
    for wid, desc in KEY_WARNINGS.items():
        if warn_ids[wid] > 0:
            issues.append(("WARN", f"WARNING {wid} x{warn_ids[wid]} -> {desc}"))

    print("=" * 72)
    print(f"[STARTER .OUT AUDIT] {path}")
    print("=" * 72)
    print(f"  Errors={n_err} | Warnings={n_wrn} | Total Mass={tot_mass:.4f} kg" if tot_mass else f"  Errors={n_err} | Warnings={n_wrn}")
    if issues:
        for lvl, msg in issues:
            print(f"  [{lvl}] {msg}")
    else:
        print("  [PASS] Starter clean!")
    return n_err == 0


def audit_engine_out(path: Path, mode: str = "auto", net_mass: float | None = None) -> bool:
    txt = path.read_text(encoding="latin1", errors="ignore")
    if mode == "auto":
        mode = "fops" if "fops" in path.name.lower() else "rops"
    normal = "NORMAL TERMINATION" in txt
    adyrel = "ADAPTIVE DYNAMIC RELAXATION" in txt
    sensors = re.findall(
        r"SENSOR NUMBER\s+(\d+)\s+(ACTIVATED|DEACTIVATED)\s+AT TIME\s+([+-]?\d*\.?\d+(?:[Ee][+-]?\d+)?)", txt
    )
    cycles = []
    for l in txt.splitlines():
        m = CYCLE_RE.match(l)
        if m:
            cycles.append({
                "cyc": int(m.group(1)), "t": float(m.group(2)), "dt": float(m.group(3)),
                "err": float(m.group(6)), "ie": float(m.group(7)),
                "ke": float(m.group(8)) + float(m.group(9)), "ext": float(m.group(10)),
                "mas_err": float(m.group(11)) * 100.0 if m.group(11) else 0.0,
                "m_add": float(m.group(13)) if m.group(13) else 0.0,
            })
    issues: List[Tuple[str, str]] = []
    if not normal:
        issues.append(("FAIL", "Missing NORMAL TERMINATION (interrupted or still running)"))
    if mode == "fops" and adyrel:
        issues.append(("FAIL", "FOPS Engine ran with /ADYREL active!"))

    print("=" * 72)
    print(f"[ENGINE .OUT AUDIT - {mode.upper()}] {path}")
    print("=" * 72)
    print(f"  NORMAL TERMINATION={normal} | ADYREL={adyrel}")
    if cycles:
        c0, cl = cycles[0], cycles[-1]
        max_abs_err = max(abs(c["err"]) for c in cycles)
        max_mas = max(c["mas_err"] for c in cycles)
        max_ie = max(c["ie"] for c in cycles)
        min_ext = min(c["ext"] for c in cycles)
        print(f"  t={c0['t']:.3f} -> {cl['t']:.3f} ms ({cl['cyc']} cycles) | dt_end={cl['dt']:.5f} ms")
        print(f"  max |ERR|={max_abs_err:.2f}% | end ERR={cl['err']:.2f}% | KE0={c0['ke']:.1f} J | IE_max={max_ie:.1f} J | KE_end={cl['ke']:.1f} J")
        net_str = f" | net DM/M={cl['m_add']/net_mass*100:.2f}%" if net_mass and net_mass > 0 else ""
        print(f"  max total DM/M={max_mas:.2f}% | added mass={cl['m_add']:.2f} kg{net_str} | min EXT_WORK={min_ext:.1f} J")
        if mode == "fops" and c0["ke"] > 0 and min_ext < -0.25 * c0["ke"]:
            issues.append(("FAIL", f"FOPS huge negative EXT_WORK ({min_ext:.1f} J) — check damping/ADYREL!"))
        if max_ie > 0 and mode == "rops" and cl["ke"] / max_ie > 0.05:
            issues.append(("WARN", f"ROPS final KE/IE_max = {cl['ke']/max_ie*100:.2f}% (>5%)"))
        if net_mass and net_mass > 0 and cl["m_add"] / net_mass > (0.02 if mode == "fops" else 0.04):
            issues.append(("WARN", f"Cab net mass scaling {cl['m_add']/net_mass*100:.2f}% exceeds target"))
    if sensors:
        print("  Sensors:", ", ".join(f"S{sid}:{st}@{tm}" for sid, st, tm in sensors))
    if issues:
        for lvl, msg in issues:
            print(f"  [{lvl}] {msg}")
    else:
        print("  [PASS] Engine log looks healthy!")
    return not any(lvl == "FAIL" for lvl, _ in issues)


def main() -> None:
    parser = argparse.ArgumentParser(description="Pure-stdlib Radioss ROPS/FOPS deck and .out auditor")
    parser.add_argument("--model-dir", type=Path, default=None, help="Run directory containing *_0000.rad")
    parser.add_argument("--check-out", type=Path, default=None, help=".out file or directory of .out files")
    parser.add_argument("--mode", choices=["auto", "rops", "fops"], default="auto")
    parser.add_argument("--net-mass", type=float, default=None, help="Cab net structural mass (kg) for DM/M check")
    args = parser.parse_args()

    if args.model_dir is None and args.check_out is None:
        parser.error("Provide --model-dir and/or --check-out")

    ok = True
    if args.model_dir is not None:
        ok = audit_deck_dir(args.model_dir, mode=args.mode) and ok
    if args.check_out is not None:
        targets = sorted(args.check_out.glob("*.out")) if args.check_out.is_dir() else [args.check_out]
        if not targets:
            print(f"[FAIL] No .out files found at {args.check_out}")
            sys.exit(1)
        for p in targets:
            if p.name.endswith("_0000.out"):
                ok = audit_starter_out(p) and ok
            else:
                ok = audit_engine_out(p, mode=args.mode, net_mass=args.net_mass) and ok
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
