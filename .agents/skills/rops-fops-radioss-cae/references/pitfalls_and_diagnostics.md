# Battle-Tested ROPS & FOPS Pitfalls, Error Codes & HyperMesh 2026.1 Diagnostics

> Distilled from real-world cab ROPS (`GB/T 17922 / ISO 3471`) and FOPS Level II (`GB/T 17771 / ISO 3449`) calibration and solver runs in Altair HyperMesh + Radioss 2026.1.

---

## 1. Twenty-Two High-Impact Pitfalls (Never Repeat These!)

| # | Symptom / Failure | Root Cause | Verified Fix |
| ---: | :--- | :--- | :--- |
| 1 | **FOPS KE collapses `11,600 J → ~0 J` in 1 ms, `ERR = -99.9%`, `EXT-WORK ≈ -11,700 J`** | `/ADYREL` (Adaptive Dynamic Relaxation) accidentally left ON from `t = 0` in FOPS Engine! | **NEVER enable `/ADYREL` or `/DYREL` in FOPS explicit drop impact!** Use `radioss_audit.py` to hard-fail on `/ADYREL` in FOPS decks. |
| 2 | **Hammer passes straight through roof with `I-ENERGY = 0.0` (smoke test catch!)** | Typo on `/INTER/TYPE7` Card 3: 10-space blank instead of **20-space blank** puts `irem_gap = 2` into `dtmin = 2.0 ms`, deleting EVERY cab node on contact! | Keep exact **20-char `dtmin`** (cols `61–80`) before `Irem_gap` (cols `81–90`) and always run a 2–5 ms Engine smoke test checking `0` deleted nodes & rising `IE`! |
| 3 | **Weld seams slip/penetrate `10–30 mm` under crush or impact** | Using `/INTER/TYPE2 Spotflag = 25` on 1D seam-weld springs (`/PROP/SPR_BEAM`) | Upgrade ALL 1D spring weld `TYPE2` ties to **`Spotflag = 27`**, `Ignore = 1`, exact 100-col `dsearch = 10.0000`, blank Card 2. |
| 4 | **Engine blows up (`ERROR = 99.9%`, `K-ENERGY R → 1E25`)** | Duplicate `/INTER/TYPE2` slave nodes shared across two ties, or `TYPE2 ↔ RBODY` overlaps | Deduplicate EVERY `TYPE2` slave node (exact point-to-triangle nearest master `PART` wins) and remove all `/RBODY` slave overlaps via `clean_cab_radioss.py`. |
| 5 | **Weld beads randomly disappear during ROPS/FOPS crush** | HyperMesh Seam Connector defaults `/PROP/SPR_BEAM` `DeltaMin/DeltaMax = ±1.25 mm` with `Ifail = 0` | Clear `DeltaMin1..3` and `DeltaMax1..3` to `0.0` for non-failing elastic welds. |
| 6 | **ROPS top plate swings laterally during side push & lands off-center on cab** | Inactive plates held only by single-axis/undamped weak spring (`K1=10`, others `0`, `C=0`) | Upgrade `/PROP/SPR_BEAM/16` to **3-axis damped weak follower springs** (`K1=K2=K3 = 0.01 kN/mm`, `C1=C2=C3 = 0.03 kN·ms/mm`, `Mass=1e-4, Inertia=1e-3`). |
| 7 | **ROPS side loading never stops after meeting Force & Energy targets** | Side plate uses `/INTER/TYPE24` (cannot bind `sens_ID = 4` directly) or `/IMPDISP` has `Isensor = 0` | Replace `TYPE24` on `side1` with **`/INTER/TYPE7`** (`sens_ID = 4`, `Fpenmax = 0.80`) driven by the 4-Sensor chain (`RBODY` AND `WORK` → `AND` → `NOT`). |
| 8 | **ROPS solve takes 18,000+ s & fills disk with 3,200 H3D frames** | Excessive `1600 ms` total duration + `/H3D/DT = 0.5 ms` + mismatched `/VERS/2024` across Engine files | Use optimized **`585 ms`** rapid quasi-static schedule (`285 / 465 / 585 ms`, `/ADYREL 262 / 447 / 572 ms`), **`/H3D/DT = 5.0 ms`**, `TFILE = 0.5 ms`, auto-generated consistently. |
| 9 | **ROPS peak force artificially inflated above physical quasi-static test** | Leaving FOPS Cowper-Symonds strain-rate hardening (`c = 0.02–0.04`) enabled under accelerated `585 ms` ROPS loading | Keep two consolidated material files: **`02_mat_prop_fops.inc` (`c > 0`)** vs **`02_mat_prop_rops.inc` (`c = 0.0`)**. |
| 10 | **Premature element deletion / jagged shear cracks under tube bending** | `/FAIL/BIQUAD` with `P_THICKFAIL = 1e-6` (deletes whole shell at 1st IP!) or `0.50` / missing `10-space` blank before `FCT_IDEL` | Use ductile `M_FLAG = 0`, `S_FLAG = 1`, **`P_THICKFAIL = 0.80`**, `EL_REF = 5.0 mm`, `C4 = 0.48 / 0.38 / 0.25 / 0.20`, and exact cols `71–80` for `FCT_IDEL = 1010`. |
| 11 | **Missing `/NODE` `KeyError` or undefined mount master nodes on import** | HyperMesh leaves newly created weld nodes and RBODY mount masters inside the Master `*_0000.rad` instead of `1_cab_body.inc` | Always pass `--master-rad <raw_master_0000.rad>` to `clean_cab_radioss.py` so orphan `/NODE` entries are merged cleanly. |
| 12 | **Hidden excessive mass scaling on cab (`DM/M` looks small overall)** | Dividing added mass by `cab + 227 kg hammer` (or using `CST = 0.0016 ms` → `+376 kg` added mass!) | Evaluate `DM/M` against **cab net structural mass** (`--net-mass`): use `CST = 0.00080 ms` (FOPS, `< 0.5%` net) and `0.00095 ms` (ROPS, `< 2%` net). |
| 13 | **User panics because stress `542 MPa > Q235 UTS 460 MPa` or surface EPSP `0.406`** | `/MAT/PLAS_JOHNS` extrapolates hardening beyond `EUTS` (`EPS_p_max = 1E30`); unaveraged surface `None` includes sharp bending peak vs mid-plane membrane strain | Judge cracking ONLY by `/FAIL/BIQUAD` deletion & triaxiality; check `Averaging = Simple` / mid-plane membrane strain separately from corner `None` peaks. |
| 14 | **HyperGraph / `T01` force curve looks huge or monotonic** | Radioss `T01` stores **impulse** `∫ F dt` (kN·ms), NOT instantaneous force `F` (kN), in `/TH/INTER` and `/TH/RBODY`! | Differentiate `d(IMP)/dt` to get force in `kN` (`parse_t01.py` does this automatically, and `--rops-energy` integrates trapezoidal `∫ F du`). |
| 15 | **Floating unwelded sub-parts or shifting mount hole centers** | Missed weld connector on a modified bracket/rib, or `RBE2`/poor `ICoG` on mounting hole spiders | Run structural graph connected-component audit (`clean_cab_radioss.py`: only DLV should be separate!) and use `/RBODY` with **`ICoG = 3`** for 4 cab mount holes. |
| 16 | **HyperMesh 2026.1 (`hmbatch.exe`) fails on valid Radioss `.rad` import** | Mixing `/SET/GENERAL` with `/GRNOD`/`/SURF`, splitting `/MAT`+`/PROP` into a later include, or omitting `*templatefileset` in Tcl | Use **pure `/SET/GENERAL`**, consolidate all `/MAT`/`/FAIL`/`/PROP` in `02_mat_prop_*.inc`, and load `radioss2026.blk` via `*templatefileset` before `*feinputwithdata2`. |
| 17 | **HyperView 2026.1 screenshots come out sideways / upside-down** | Default `iso` orientation assumes `+Z`-up while many cab CAD exports are **`+Y`-up** | Verify true up-axis and set explicit orthonormal row-major `vctrl SetViewMatrix` (`[r, u, f]` cols) + `SetPerspectiveMode false` via `hv_postprocess.py gen-tcl`. |
| 18 | **HyperView `hw.exe` hangs forever at exit or fails `CaptureScreen` / Tcl API** | Using `-b` (no graphics context for `CaptureScreen`), omitting `ReleaseHandle` before `RemoveAllModels`, or calling `anim GetViewControlHandle` / `res GetQueryCtrlHandle` / `ss Remove` | Omit `-b`, write a sentinel flag file + poll & terminate PID cleanly, release handles with unique suffixes, and use **`win GetViewControlHandle`**, **`mdl GetQueryCtrlHandle`**, and **`ss Subtract`**. |
| 19 | **Contour legend shows hammer displacement (`147 mm`) or stale previous `DataType` max** | Unscoped contour reads rigid hammer/plates, and HyperView caches legend range across `SetDataType` calls | Scope contour via **`cnt SetSelectionSet $eid_cab`** (excluding DLV/rig/hammer) and toggle `SetEnableState false → true` + `anim Draw; anim Draw` before reading `leg GetMax`. |
| 20 | **2D side-view looks "OK" or `Minimum Distance` stalls (`~100 s/frame`) or trips on floor beam** | Perspective/Z-depth hides grazing contact (`-0.4~-0.7 mm` dynamic whip); HyperView `Minimum Distance` checks `2k×190k` pairs; floor cross-beam overlaps DLV footbox at `t=0` | Export deformed coords via `QueryCtrl WriteData` (~`1 s/frame`) and run `dlv_clearance_3d.py` checking `t=0` baseline, `upper_cab`, `t_peak ± 0.5 ms`, `t_end` rebound, and normal-projected `t/2` skin distance. |
| 21 | **Restart `T02/T03` `--check-energy-balance` prints bogus `-90%` error** | Comparing end-of-step `EXT_WORK` / `CE_FRIC` against initial single-step `IE[0]+KE[0]` instead of step deltas (`E_end - E_0`) | Always use start-of-file deltas (`d_sys - d_ext`, fixed in `parse_t01.py --check-energy-balance`). |
| 22 | **Official `.docx` loses seal/TOC or `Word.Application` COM fails (`-2146959355`)** | Rebuilding from blank `Document()`, deleting `Sec 0→1` `w:sectPr`, or assuming Microsoft Word is installed when only **WPS Writer** exists | Always copy the template in place (`shutil.copy2`), keep `sectPr` + signature table, use `tblHeader`/`cantSplit`/explicit page breaks, and auto-fallback `Word.Application → KWPS.Application` (`hv_postprocess.py export-pdf`) with `try/except` on `Quit()`. |

---

## 2. Radioss 2022–2026.1 Starter Error & Warning Quick Lookup

| Code | Meaning | Resolution |
| :--- | :--- | :--- |
| `ERROR 158 / 274 / 2087` | `/RBODY` column-shift error (`grnd_ID` not in cols `61–70`) | Use 50 blanks between `node_ID` (`1–10`) and `grnd_ID` (`61–70`). |
| `ERROR 178 / 179` | Empty `/PART` (`prop_ID = 0` or `mat_ID = 0`) | Delete unused placeholder PART cards. |
| `ERROR 402` | Elements reference undefined `/PART` | Add matching `/PART` pointing to valid `/PROP` & `/MAT`. |
| `ERROR 1078` | `/INTER/TYPE2` slave node outside `dsearch` with `Ignore = 0` | Deduplicate stray nodes + set `Ignore = 1`, `dsearch = 10.0`. |
| `ERROR 1104` | Plain `/SURF/PART` used on solid `/BRICK` PART | Use pure `/SET/GENERAL` (`KEY=PART`) or `/SURF/PART/EXT`. |
| `WARNING 312` | Incompatible kinematic conditions | Deduplicate `TYPE2` slave nodes & check `Spotflag = 27` vs `/RBODY` overlaps. |
| `WARNING 327 / 432` | Missing local skew or collinear axis / inertia on `/PROP/SPR_BEAM` | Bind off-axis `/SKEW/FIX/909` + `Inertia = 0.05`. |
| `WARNING 343` | Initial penetrations in `TYPE7` | Normal on shell self-contact (`250`/`261`) with `Inacti = 6`; **MUST be `0`** on primary `TYPE7` (`199..201`, `260`)! |
| `WARNING 448` | `/RBODY` master connected to 1D `/SPRING` | Expected & harmless on bolt/mount spiders with `ICoG = 3`. |
| `WARNING 477` | Variable gap > min master edge/2 | Normal when rigid plate edge length is small relative to thick cab flange (`gapmin=0.5`, `Fscalegap=0.80`); verify in smoke test. |
| `WARNING 1053` | Duplicate slave surface across multiple contacts | Split overlapping slave sets cleanly. |
| `WARNING 1079` | `TYPE2` slave node outside `dsearch` (`Ignore = 1`) | Reassign/prune stray overhang nodes; tiny edge overhang (`~0.5 mm`) may still print harmlessly under `Spotflag = 27`. |
| `WARNING 1186 / 1637` | Initial penetration / deleted slave in `TYPE24` | Switch primary rig contacts to `TYPE7` with `Inacti = 6` and verify `0` gap penetration. |
| `WARNING 100214` | `/PROP/SHELL` Card 3 field shift (`Ithick/Iplas`) | Insert 10-space blank in cols `61–70` before `Ithick` & `Iplas`. |
| `WARNING 100217` | Missing trailing blank optional card under `/BEGIN 2026` | Add trailing blank lines on `/PROP/SOLID`, `/INIVEL/TRA`, and `/INTER/TYPE2`. |

---

## 3. HyperMesh 2026.1 Tcl & Solver Invocation Notes

- **Tcl Import Sequence**:
  ```tcl
  *templatefileset "<Altair>/hwdesktop/templates/feoutput/radioss/radioss2026.blk"
  *createstringarray 1 " "
  *feinputwithdata2 {#radioss\radiossblk} $rad_path 0 0 0 0 1 1 0 1 0
  ```
- **Tcl Square-Bracket Trap**: NEVER write `[mm]` or `[kN]` inside double-quoted Tcl strings — Tcl tries to execute `mm` as a command! Always write `(mm)` / `(kN)`.
- **Encoding**: HyperMesh exports with Chinese component names on Windows commonly use **`gbk`** encoding — always decode/encode with `gbk` (never `latin1` or lossy overwrite).
- **Direct Solver Binary Trap**: Always launch Radioss through `hwsolvers\scripts\radioss.bat` (`-starter` or `-np 8 -engine`), never `s_2026.1_win64.exe` directly (missing `RAD_CFG_PATH`).
