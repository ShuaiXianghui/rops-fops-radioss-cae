# ROPS & FOPS Explicit CAE Workflow & Agent Skill (Altair Radioss)

> **Altair HyperMesh + Altair Radioss (2022–2026.1)** standardized explicit simulation workflow, portable **AI Agent Skill**, **HyperMesh Tcl GUI scripts**, **verified 100-column Radioss templates**, and **pure-Python CLI tools** for cab **ROPS** (**`GB/T 17922-2014` / `ISO 3471:2008`**) and **FOPS Level I / II** (**`GB/T 17771-2010` / `ISO 3449:2005`**) certification simulations.

---

## Key Engineering Highlights

All modeling rules, column alignments, and templates in this repository are verified in **Altair Radioss 2026.1** (Starter `0 ERROR(S)`, HyperMesh `hmbatch` `0 errors`, and live Engine smoke tests) under the consistent **`kg - mm - ms`** unit system:

1. **1D Seam-Weld Springs (`/PROP/SPR_BEAM`)**: Upgrades all seam-weld `/INTER/TYPE2` ties to **`Spotflag = 27`**, `Ignore = 1`, exact **100-column `dsearch = 10.0000`** (cols `81–100`), and blank Card 2; deduplicates every shared slave node (nearest master `PART` wins); removes `/RBODY` overlaps; clears HyperMesh default `DeltaMin/DeltaMax = ±1.25 mm` to `0.0`; and binds an off-axis `/SKEW/FIX/909` (`Inertia = 0.05`) to eliminate `WARNING 327/432`.
2. **Ductile Steel Plasticity + BIQUAD Failure (FOPS vs ROPS Split)**: `/MAT/PLAS_JOHNS` + `/FAIL/BIQUAD` (`Q235 C4=0.48`, `Q355 C4=0.38`, `BS600 C4=0.25`, `BS700 C4=0.20`, `M_FLAG = 0`, `S_FLAG = 1`, **`P_THICKFAIL = 0.80`**, `FCT_IDEL = 1010`, `EL_REF = 5.0 mm`) with **strain-rate hardening ON for FOPS** (`c = 0.04/0.035/0.025/0.02`) and **`c = 0.0` for ROPS** quasi-static loading. Standardized QEPH shells (`Ishell = 24`, **`Ismstr = 4`**, `Ish3n = 2`, `N = 5`, `Ithick = 1`, `Iplas = 1`).
3. **Pure-Hex8 Solid ISO 3449 Fig. 2b FOPS Hammer (`227.000 kg`)**: Conformal 5-block O-Grid solid mesh (`3,190` nodes, `2,772` Hex8 elements, exact `Isolid = 24` 1-point volume-calibrated density, `Mass/J` blank on `/RBODY` for true 3D rotational inertia), automatic sloped-roof footprint clearance scan (`10.0 mm` exact gap including shell `t/2`), gravity-compensated launch velocity, `50.0 ms` explicit impact with **NO `/ADYREL`**.
4. **Upgraded ROPS 3-Step Continuous Rig**: 3-axis damped weak follower springs (`K1=K2=K3 = 0.01 kN/mm`, `C1=C2=C3 = 0.03 kN·ms/mm`) curing top-plate lateral swing, `/INTER/TYPE7` on `side1` with `sens_ID = 4` + `Fpenmax = 0.80` (replacing `TYPE24`), full-cab `TYPE7` self-contact, 4-Sensor dual-criterion stop chain (`RBODY` Force AND `WORK` Energy → `AND` → `NOT`), and optimized `585 ms` schedule (`285 / 465 / 585 ms`, `/ADYREL 262 / 447 / 572 ms`, `H3D/DT = 5.0 ms`).
5. **Strict HyperMesh 2026.1 Hygiene**: Pure **`/SET/GENERAL`** across all decks, consolidated `/MAT`/`/FAIL`/`/PROP` include, exact 100-column formatting on `/PROP/SHELL`, `/FAIL/BIQUAD`, `/INTER/TYPE2`, `/INTER/TYPE7` (20-char `dtmin`!), and `/RBODY` — plus a pure-Python big-endian binary `T01` parser that differentiates impulses `d(IMP)/dt` to force (`kN`) and integrates trapezoidal ROPS work `∫ F du` (`J`).

---

## Repository Structure

```text
.
├── AGENTS.md                                      # Universal cross-agent workspace rules
├── .agents/skills/rops-fops-radioss-cae/          # Self-contained portable Agent Skill
│   ├── SKILL.md                                   # Core workflow, iron rules & 3-gate verification
│   ├── references/
│   │   ├── iso3471_iso3449_parameters.md          # GB/T 17922 / ISO 3471 & GB/T 17771 / ISO 3449 tables
│   │   ├── radioss_card_cheatsheet.md             # Verified 100-column Radioss 2022–2026.1 cards
│   │   ├── pitfalls_and_diagnostics.md            # 16 real-world pitfalls & Radioss error lookup
│   │   └── web_llm_portable_prompt.md             # Copy-paste system prompt pack for Web LLMs
│   └── scripts/                                   # 6 bundled standalone Python CLI utilities (synced with tools/)
├── scripts_hm/                                    # HyperMesh 2022–2026.1 Tcl GUI helpers
│   ├── hm_create_rops_fops_mat_prop.tcl           # One-click steel + BIQUAD + QEPH + weld/follower props
│   ├── hm_import_fops_hammer.tcl                  # GUI importer for pure-Hex8 227 kg ISO 3449 hammer
│   └── hm_mesh_timestep_check.tcl                 # Pre-export element quality & explicit timestep check
├── templates/                                     # Verified Radioss include, engine & hammer templates
│   ├── 01_materials/                              # Q235/Q355/BS600/BS700 + BIQUAD + ELAST (FOPS & ROPS)
│   ├── 02_properties/                             # QEPH shells t2..t12, /SKEW/FIX, seam-weld & follower SPR_BEAM, HEPH solid
│   ├── 03_contacts/                               # TYPE2 Spotflag=27/25 & TYPE7 (exact 20-col dtmin)
│   ├── 04_loads_sensors/                          # Pure /SET/GENERAL 4-Sensor stop chain & loading curves
│   ├── 05_engines/                                # ROPS 0001..0003.rad & FOPS 0001.rad (NO /ADYREL)
│   └── 06_impactors/                              # Ready-to-import 227.000 kg pure-Hex8 ISO 3449 Level II hammer
└── tools/                                         # Standalone Python & PowerShell CLI toolkit
    ├── standards_calc.py                          # ISO 3471 / ISO 3449 load, energy & drop-velocity calculator
    ├── gen_fops_hammer_hex.py                     # Pure-Hex8 ISO 3449 Level II hammer generator + auto-gap placement
    ├── clean_cab_radioss.py                       # Raw HM export cleaner, orphan-node merger & connectivity auditor
    ├── gen_rops_fops_deck.py                      # Modular ROPS/FOPS #include & Engine deck scaffolder
    ├── radioss_audit.py                           # Pure-stdlib pre-solve deck, Starter/Engine .out auditor
    ├── parse_t01.py                               # Binary T01 parser, CSV exporter, ROPS work integrator & CE_FRIC check
    ├── config_example.json                        # Generic sample vehicle configuration (13,700 kg)
    └── run_batch.ps1                              # Starter-gated Windows Radioss batch runner
```

---

## Using the Portable AI Agent Skill

| Environment / AI Tool | How to Load |
| :--- | :--- |
| **Antigravity / Codex / Cursor / OpenCode / Gemini CLI** | Clone this repo (`.agents/skills/rops-fops-radioss-cae/` + `AGENTS.md` are discovered automatically). For global installation in Antigravity across all projects, copy `.agents/skills/rops-fops-radioss-cae/` into `~/.gemini/config/skills/`. |
| **Claude Code** | Copy `.agents/skills/rops-fops-radioss-cae/` into `~/.claude/skills/rops-fops-radioss-cae/` (or `.claude/skills/` in your project). |
| **Web LLMs (ChatGPT / Claude / Gemini / DeepSeek / Qwen / Kimi)** | Paste [web_llm_portable_prompt.md](.agents/skills/rops-fops-radioss-cae/references/web_llm_portable_prompt.md) as system instructions and optionally attach the other three Markdown files in `references/`. |

---

## Quick CLI Examples

```bash
# 1. Calculate GB/T 17922 (ROPS) & GB/T 17771 (FOPS) targets (e.g. 13,700 kg wheeled telehandler)
python tools/standards_calc.py -m 13700 --gap-mm 10

# 2. Audit & clean a raw HyperMesh cab export (read-only original; merges orphan Master nodes,
#    checks connected components, deduplicates TYPE2, upgrades to Spotflag=27, overrides PART props)
python tools/clean_cab_radioss.py raw_cab.inc --master-rad raw_master_0000.rad \
    --part-prop-override 4004:12 --write-mat-prop --out-dir sim_setup/common

# 3. Generate a 227.000 kg pure-Hex8 ISO 3449 Level II hammer with exact 10.0 mm sloped-roof clearance
python tools/gen_fops_hammer_hex.py --center 673.1 30.0 \
    --cab-rad sim_setup/common/01_cab_mesh_welds_clean.inc --gap 10.0 \
    --include-loads --use-set-general --out sim_setup/run_fops_pos2/03_fops_pos2_hammer_loads.inc

# 4. Scaffold modular ROPS & FOPS decks from JSON config
python tools/gen_rops_fops_deck.py --config tools/config_example.json --out sim_setup

# 5. Pre-solve deck audit & Starter/Engine .out log diagnostics
python tools/radioss_audit.py --model-dir sim_setup/run_rops
python tools/radioss_audit.py --check-out sim_setup/run_rops --mode rops --net-mass 650

# 6. Parse binary T01 curves, check CE_FRIC energy balance, and integrate ROPS side energy
python tools/parse_t01.py sim_setup/run_rops/SAMPLE_ROPST01 \
    --rops-energy --axis Z --node 480832 --inter 199 \
    --target-force 87.542 --target-energy 18527.24 --csv curves.csv
```

---

## Requirements

- **Python 3.9+** (100% Python standard library — zero external pip dependencies required)
- **Altair HyperMesh 2022–2026.1** (optional, for `scripts_hm/*.tcl` and `hmbatch` checks)
- **Altair Radioss 2022–2026.1** (for solving generated `.rad` decks)
