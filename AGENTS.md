---
description: ROPS (GB/T 17922-2014 / ISO 3471:2008) & FOPS (GB/T 17771-2010 / ISO 3449:2005) Altair Radioss explicit CAE workspace rules.
---

# ROPS & FOPS Explicit CAE Workspace (`AGENTS.md`)

> Universal cross-agent instructions (read automatically by Antigravity, Codex, Cursor, Claude Code, Copilot, Gemini CLI, and Windsurf).
> For full step-by-step procedures, verified 100-column card templates, and bundled standalone Python scripts, load the workspace skill:
> **[.agents/skills/rops-fops-radioss-cae/SKILL.md](./.agents/skills/rops-fops-radioss-cae/SKILL.md)**

## 1. Read-Only Originals (NEVER Modify)
- Standard PDFs, historical test reports, CAD files, and raw HyperMesh exports (e.g., `1_cab_body.inc`, `2_rops_rig.inc`, `*_0000.rad`) — always keep originals strictly read-only and assemble cleaned modular `#include` decks inside a dedicated run directory (`sim_setup/` with `common/`, `run_fops_pos1/`, `run_fops_pos2/`, `run_rops/`).

## 2. Non-Negotiable Radioss ROPS/FOPS Iron Rules (`kg - mm - ms`, `/VERS/2022` or `2026`)
1. **Unit System**: Always `kg - mm - ms` (Force = `kN`, Stress/Modulus = `GPa`, Energy = `J`, Velocity = `mm/ms` = `m/s`, Density = `kg/mm³`, Gravity = `0.00981 mm/ms²`).
2. **1D Seam-Weld Springs (`/PROP/SPR_BEAM`)**: MUST use `/INTER/TYPE2` with **`Spotflag = 27`**, `Ignore = 1`, exact **100-column `dsearch = 10.0000`** (cols `81–100`), and a blank Card 2 line. Deduplicate ALL `TYPE2` slave nodes (nearest master `PART` wins), verify zero overlap with `/RBODY` slave nodes, bind an off-axis `/SKEW/FIX/909` (`Inertia = 0.05`) to clear `WARNING 327/432`, and clear HyperMesh default `DeltaMin/DeltaMax = ±1.25` to `0.0`.
3. **Ductile Steel BIQUAD & Strain-Rate Separation**:
   - Use `/FAIL/BIQUAD` with `M_FLAG = 0`, `S_FLAG = 1`, **`P_THICKFAIL = 0.80`**, `FCT_IDEL = 1010` (cols `71–80` with 10-space blank in cols `61–70`), `EL_REF = 5.0 mm`: Q235 `C4=0.48`, Q355 `C4=0.38`, BS600 `C4=0.25`, BS700 `C4=0.20`.
   - **FOPS** enables Cowper-Symonds strain-rate hardening (`c = 0.040 / 0.035 / 0.025 / 0.020`); **ROPS** quasi-static keeps **`c = 0.0`** (no artificial time-scaling hardening).
4. **Shell Properties**: Standardize `/PROP/SHELL` to `Ishell = 24`, **`Ismstr = 4`** (never `1` or `2`), `Ish3n = 2`, `N = 5`, `Ithick = 1`, `Iplas = 1` (with 10-space blank in cols `61–70` on Card 3 to clear `WARNING 100214`).
5. **Strict HyperMesh 2026.1 Hygiene & Exact Card Columns**:
   - Use **pure `/SET/GENERAL`** throughout the deck (never mix with `/GRNOD/*` or `/SURF/*` in one deck; use `/SURF/PART/EXT` only in standalone legacy decks), distinct slave/master IDs on `TYPE7`, and consolidate all `/MAT`, `/FAIL`, `/PROP`, `/SKEW`, `/FUNCT` cards into one include (`02_mat_prop_*.inc`).
   - On `/INTER/TYPE7` Card 3, **`dtmin` spans 20 columns (cols `61–80`)** before `Irem_gap` (cols `81–90`) — shifting `Irem_gap = 2` into `dtmin = 2.0 ms` deletes every cab node upon contact!
   - On `/RBODY` Card 1, `grnd_ID` sits at cols `61–70` and `ICoG` at cols `81–90`.
6. **FOPS Level II Hammer (227 kg, 11,600 J) — NO `/ADYREL`**:
   - Generate conformal 5-block O-Grid pure-Hex8 solid ISO 3449 Fig. 2b hammer (`tools/gen_fops_hammer_hex.py`) with exact `Isolid = 24` volume-calibrated density (`Mass/J` blank on `/RBODY` for true 3D inertia), exact **`10.0 mm`** vertical clearance over sloped roof footprint (`t/2` included), and gravity-compensated initial velocity `v0`.
   - Run `50.0 ms` explicit impact (`CST = 0.00080 ms`, `H3D/DT = 0.5 ms`, `TFILE = 0.1 ms`), **NEVER enable `/ADYREL` or `/DYREL`**.
7. **ROPS 3-Step Continuous Crush (Side → Top → Long)**:
   - Use 3-axis damped weak follower springs (`/PROP/SPR_BEAM/16`: `K1=K2=K3=0.01 kN/mm`, `C1=C2=C3=0.03 kN·ms/mm`) to eliminate top-plate swing without dragging loads.
   - Bind `/INTER/TYPE7` (NOT `TYPE24`) on `side1` with `sens_ID = 4` + `Fpenmax = 0.80` driven by the 4-Sensor dual-criterion chain (`RBODY/1` Force AND `WORK/2` Energy → `AND/3` → `NOT/4`).
   - Add full-cab `TYPE7` self-contact, use optimized `585 ms` schedule (`285 / 465 / 585 ms`, `/ADYREL 262 / 447 / 572 ms`, `CST = 0.00095 ms`, `H3D/DT = 5.0 ms`).
8. **Mandatory 3-Gate Verification Before Release**:
   - Every assembled deck MUST pass `tools/radioss_audit.py`, local **Radioss Starter (`0 ERROR(S)`)** (+ HyperMesh `hmbatch` `0 errors` when targeting GUI import), and a **2–5 ms Engine smoke test** confirming `0` deleted nodes, `|ERR|` adjusted for `CE_FRIC` `< 2%`, `HE/IE < 2%`, and `DM/M` checked against cab net structural mass (excluding rigid hammer/plates).
9. **Post-Processing & Official Reporting Integrity**:
   - Script HyperView 2026.1 with explicit orthonormal `+Y`/`+Z`-up `SetViewMatrix`, `SetPerspectiveMode false`, cab-only `cnt SetSelectionSet`, legend refresh (`SetEnableState false→true`), unique handle release, and sentinel-flag exit (`tools/hv_postprocess.py`).
   - Verify DLV clearance via exact 3D watertight solid-angle signed distance (`tools/dlv_clearance_3d.py`) checking `t=0` static baseline, `t_peak ± 0.5 ms`, rebound `t_end`, and normal-projected `t/2` skin distance; never claim PASS when `sd < 0` (report dynamic grazing honestly as marginal/minor intrusion).
   - Build official `.docx` reports strictly from a copy of the corporate template, update TOC/fields & export PDF via Word/WPS COM, and visually QA every PDF page before delivery.

## 3. Key Workspace Directories
- `.agents/skills/rops-fops-radioss-cae/` — Self-contained portable Agent Skill (copy this single folder to migrate to another computer or AI tool)
- `tools/` — Standalone Python CLI generators, cab cleaner, deck/log auditor, binary `T01` parser & ROPS work integrator, HyperView 2026.1 batch/PDF helper, exact 3D DLV clearance checker, PowerShell batch runner
- `scripts_hm/` — HyperMesh 2022–2026.1 Tcl GUI helpers (reader token `{#radioss\radiossblk}`)
- `templates/` — Verified materials, properties, contacts, sensors/loads, engines, and pure-Hex8 227 kg ISO 3449 hammer
