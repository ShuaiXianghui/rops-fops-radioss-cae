---
name: rops-fops-radioss-cae
description: >-
  End-to-end Altair HyperMesh + Radioss (2022–2026) explicit CAE workflow for
  cab Roll-Over Protective Structures (ROPS, GB/T 17922-2014 / ISO 3471:2008)
  and Falling-Object Protective Structures (FOPS Level I/II, GB/T 17771-2010 /
  ISO 3449:2005). Use whenever the user wants to calculate ROPS/FOPS standard
  loads, set up or clean a Radioss cab deck, configure seam welds/BIQUAD/contacts/
  follower springs/4-Sensor stop chains, generate a pure-Hex8 227 kg ISO 3449
  hammer, audit Radioss Starter/Engine logs, parse binary T01 force-displacement
  energy curves, or debug ROPS/FOPS solver failures.
---

# ROPS & FOPS Explicit CAE Workflow (Altair Radioss)

Use this skill to take a cab mesh from HyperMesh export to a Starter-, `hmbatch`-,
and smoke-test-verified Altair Radioss deck covering both **ROPS 3-step continuous
crush (`GB/T 17922-2014 / ISO 3471:2008`)** and **FOPS Level I / II drop impact
(`GB/T 17771-2010 / ISO 3449:2005`)**.

## Unit System & Non-Negotiable Iron Rules

Always use **`kg - mm - ms`** (Force = `kN`, Stress/Modulus = `GPa`, Energy = `J`,
Velocity = `mm/ms` = `m/s`, Density = `kg/mm³`, Gravity = `0.00981 mm/ms²`).
Use `/BEGIN` version `2022` (or `2026` when matching HyperMesh 2026.1 exports).

Read these iron rules before touching any `.rad`/`.inc` file:

1. **1D Seam-Weld Springs (`SPR_BEAM`) MUST use `TYPE2 Spotflag = 27`**:
   - NEVER use `Spotflag = 25` on 1D spring weld tips (causes `>10 mm` joint
     slip/penetration). Use `Spotflag = 27`, `Ignore = 1`, exact **100-column
     `dsearch = 10.0000`** (cols `81–100`), plus a blank Card 2 line.
   - Deduplicate ALL `/INTER/TYPE2` slave nodes (nearest master `PART` wins),
     prune stray out-of-search boundary nodes (`0 × WARNING 1079`), and verify
     zero overlap with `/RBODY` slave nodes.
   - Bind off-axis `/SKEW/FIX/909` + `Inertia = 0.05` on `/PROP/SPR_BEAM`
     (clears `WARNING 327/432`), and clear HyperMesh default
     `DeltaMin/DeltaMax = ±1.25` to `0.0` (prevents premature weld snap).
2. **Ductile Steel BIQUAD + FOPS/ROPS Strain-Rate Separation**:
   - Use `/FAIL/BIQUAD` with `M_FLAG = 0`, `S_FLAG = 1`, **`P_THICKFAIL = 0.80`**,
     `FCT_IDEL = 1010` (cols `71–80` with 10-space blank in cols `61–70`),
     `EL_REF = 5.0 mm`: Q235 `C4=0.48` | Q355 `C4=0.38` | BS600 `C4=0.25` | BS700 `C4=0.20`.
   - **FOPS** enables Cowper-Symonds strain-rate hardening
     (`c = 0.040 / 0.035 / 0.025 / 0.020`); **ROPS** quasi-static MUST keep
     **`c = 0.0`** (prevents artificial time-scaling hardening).
   - Never attach `/FAIL/BIQUAD` to elastic `/MAT/ELAST` parts (DLV, rigs, hammer).
3. **Shell Properties & Exact 100-Column Card Alignment**:
   - Standardize ALL `/PROP/SHELL` cards to `Ishell = 24`, **`Ismstr = 4`**
     (never `1` or `2`), `Ish3n = 2`, `N = 5`, `Ithick = 1`, `Iplas = 1` (with
     10-space blank in cols `61–70` on Card 3 to clear `WARNING 100214`).
   - On **`/INTER/TYPE7` Card 3**, **`dtmin` is 20 chars (cols `61–80`)** before
     `Irem_gap` (cols `81–90`) — putting `2` in cols `61–70` sets `dtmin = 2.0 ms`
     and deletes EVERY cab node upon contact!
   - On **`/RBODY` Card 1**, `grnd_ID` sits at cols `61–70` and `ICoG` at cols `81–90`.
4. **Strict HyperMesh 2026.1 Deck Hygiene**:
   - Use **pure `/SET/GENERAL`** throughout the deck (never mix with `/GRNOD/*`
     or `/SURF/*` in one deck; use `/SURF/PART/EXT` only in standalone legacy
     decks). Use distinct slave/master IDs on `TYPE7`, and consolidate all `/MAT`,
     `/FAIL`, `/PROP`, `/SKEW`, `/FUNCT` cards into one include (`02_mat_prop_*.inc`).
   - Check raw Master Model `.rad` files for **orphan `/NODE` entries** that
     HyperMesh left outside the cab `.inc` export (e.g., mount master nodes and
     newly added weld nodes).
5. **FOPS Level II Hammer = Pure-Hex8 Solid, Exact 10 mm Gap, NO `/ADYREL`**:
   - Generate conformal 5-block O-Grid pure-Hex8 ISO 3449 Fig. 2b hammer
     (`Ø203/R13 → Ø256×584 mm`, `3,190` nodes, `2,772` Hex8 elements) with exact
     `Isolid = 24` 1-point volume-calibrated density (`Mass/J` blank on `/RBODY`
     for true 3D rotational inertia).
   - Place hammer at exact **`10.0 mm`** minimum vertical clearance over sloped
     roof footprint (including shell `t/2`) with gravity-compensated `v0`.
   - Run **`50.0 ms`** explicit ballistic impact (`CST = 0.00080 ms`,
     `H3D/DT = 0.5 ms`, `TFILE = 0.1 ms`). **NEVER enable `/ADYREL` or `/DYREL`!**
6. **ROPS 3-Step Continuous Rig = Damped Follower Springs + 4-Sensor `TYPE7`**:
   - Use 3-axis damped weak follower springs (`/PROP/SPR_BEAM/16`:
     `K1=K2=K3 = 0.01 kN/mm`, `C1=C2=C3 = 0.03 kN·ms/mm`) to stop inactive
     plates from swinging laterally without dragging loads.
   - Use `/INTER/TYPE7` (NOT `TYPE24`) on `side1` with **`sens_ID = 4`** and
     `Fpenmax = 0.80`, driven by `/SENSOR/RBODY/1` (Force) AND `/SENSOR/WORK/2`
     (Energy) → `/SENSOR/AND/3` → `/SENSOR/NOT/4`.
   - Add full-cab `TYPE7` self-contact; use optimized **`585 ms`** quasi-static
     schedule (`285 / 465 / 585 ms`, `/ADYREL 262 / 447 / 572 ms`,
     `CST = 0.00095 ms`, `H3D/DT = 5.0 ms`).
7. **Never Modify Raw User Exports**:
   - Keep raw HyperMesh exports strictly read-only. Apply per-PART thickness/property
     overrides via `--part-prop-override PID:PROPID` in the cleaning pipeline and
     assemble modular `#include` directories (`common/`, `run_fops_pos1/`,
     `run_fops_pos2/`, `run_rops/`).

---

## Standard 6-Step Execution Procedure

### Step 1: Collect Inputs & Compute Standard Targets
Confirm with the user:
1. Machine operating mass `M (kg)` and category (`wheeled_earthmoving`, `tracked_earthmoving`, `grader`, or `roller`).
2. Coordinate system (commonly `X` longitudinal, `Y` up, `Z` lateral; or `Z` up — verify explicitly!).
3. FOPS level (`1`: `1,365 J / 45 kg`; `2`: `11,600 J / 227 kg`) and drop locations over DLV (primary roof guard bars + weakest roof plate).
4. Any modified PARTs or mount-hole boundary conditions (`/RBODY ICoG=3` + `/BCS` on 4 mount centers).

Compute exact loads, energies, drop heights, and gravity-compensated velocity with [standards_calc.py](./scripts/standards_calc.py):
```bash
python scripts/standards_calc.py -m 13700 -c wheeled_earthmoving --fops-level 2 --gap-mm 10
```
Full ISO 3471 / ISO 3449 formulas and tables: [iso3471_iso3449_parameters.md](./references/iso3471_iso3449_parameters.md).

### Step 2: Audit & Clean Raw HyperMesh Cab Export
Run [clean_cab_radioss.py](./scripts/clean_cab_radioss.py) (first `--dry-run`, then write into `sim_setup/common/`):
```bash
python scripts/clean_cab_radioss.py raw_cab.inc --master-rad raw_master_0000.rad \
    --part-prop-override 4004:12 --write-mat-prop --out-dir sim_setup/common
```
Automatically checks structural graph connectivity (catches floating unwelded parts!), merges orphan `/NODE` records from Master `.rad`, deduplicates `TYPE2` slave nodes, removes `/RBODY` overlaps, upgrades seam welds to 100-col `Spotflag=27`, strips `/MAT`/`/FAIL`/`/PROP`/XML dumps, and emits consolidated `02_mat_prop_fops.inc` + `02_mat_prop_rops.inc`.

### Step 3: Generate Pure-Hex8 ISO 3449 Level II FOPS Hammers
Run [gen_fops_hammer_hex.py](./scripts/gen_fops_hammer_hex.py) for each drop position (auto-computes exact `10.0 mm` vertical clearance including shell `t/2`!):
```bash
python scripts/gen_fops_hammer_hex.py --center 673.1 30.0 \
    --cab-rad sim_setup/common/01_cab_mesh_welds_clean.inc --gap 10.0 \
    --include-loads --use-set-general --out sim_setup/run_fops_pos2/03_fops_pos2_hammer_loads.inc
```
Supports `--up-axis Y|Z`, `--mass`, `--energy`, `--legacy-sets` (`/SURF/PART/EXT`), and `--no-header` (default when `--include-loads` emits an `.inc`).

### Step 4: Assemble Modular ROPS & FOPS Decks
Generate Starter, 4-Sensor load/contact includes, and Engine files with [gen_rops_fops_deck.py](./scripts/gen_rops_fops_deck.py):
```bash
python scripts/gen_rops_fops_deck.py --config config.json --out sim_setup
```
Exact 100-column card layouts: [radioss_card_cheatsheet.md](./references/radioss_card_cheatsheet.md).

### Step 5: Mandatory 3-Gate Pre-Release Verification (Never Skip!)
1. **Static deck audit**:
   ```bash
   python scripts/radioss_audit.py --model-dir sim_setup/run_rops
   python scripts/radioss_audit.py --model-dir sim_setup/run_fops_pos1
   ```
   Confirm `kg-mm-ms`, zero small-strain `Ismstr != 4`, `Spotflag=27`, zero `TYPE7 dtmin` shift, `BIQUAD P_THICKFAIL >= 0.50`, ROPS `c=0.0` vs FOPS `c>0`, zero `/ADYREL` in FOPS.
2. **Radioss Starter (`0 ERROR(S)`) + HyperMesh `hmbatch` (`0 errors` when GUI import needed)**:
   Verify `0 ERROR(S)`, `0` initial penetrations on primary `TYPE7` interfaces (`side1/top1/long` & hammer-to-cab), exact `227.000 kg` hammer mass, `SEARCH DISTANCE = 10.0000`, and `0 × WARNING 312/327/1079/100214/100217`.
3. **2–5 ms Engine Smoke Test** (in a scratch copy):
   Confirm hammer strikes roof cleanly (`t ≈ 1.0 ms` at `10 mm` gap), **`0` deleted nodes**, `HE/IE < 2%`, friction-adjusted `|ERR| < 2%`, and `DM/M` checked against **cab net structural mass** (excluding rigid hammer/plates).

### Step 6: Post-Processing & Certification Check
```bash
python scripts/radioss_audit.py --check-out sim_setup/run_rops --mode rops --net-mass 650
python scripts/parse_t01.py sim_setup/run_rops/<name>T01 \
    --rops-energy --axis Z --node 480832 --inter 199 \
    --target-force 87.542 --target-energy 18527.24 --csv rops_curves.csv
python scripts/parse_t01.py sim_setup/run_fops_pos2/<name>T01 --csv fops_pos2_curves.csv
```
Pass/fail criteria:
- **ROPS (`GB/T 17922 / ISO 3471`)**: Side `-Z` reaches `F_side` AND `U_side`; Top `-Y` holds `F_vert`; Long `-X` holds `F_long`; **zero intrusion into DLV** throughout all 3 sequential steps (DLV allowed ≤ 15° rotation about SIP laterally/longitudinally).
- **FOPS (`GB/T 17771 / ISO 3449`)**: No punch-through of roof structure; **zero intrusion into DLV** during impact or rebound.

---

## References & Bundled Tools

- **Standard parameters & formulas**: [references/iso3471_iso3449_parameters.md](./references/iso3471_iso3449_parameters.md)
- **Verified 100-column Radioss cards**: [references/radioss_card_cheatsheet.md](./references/radioss_card_cheatsheet.md)
- **16 pitfalls, error codes & HM 2026.1 tips**: [references/pitfalls_and_diagnostics.md](./references/pitfalls_and_diagnostics.md)
- **Standalone prompt pack for Web LLMs**: [references/web_llm_portable_prompt.md](./references/web_llm_portable_prompt.md)
- **Bundled pure-Python CLI scripts**: `./scripts/` (`standards_calc.py`, `gen_fops_hammer_hex.py`, `clean_cab_radioss.py`, `gen_rops_fops_deck.py`, `radioss_audit.py`, `parse_t01.py`)
