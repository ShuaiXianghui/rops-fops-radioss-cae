# HyperView 2026.1 Post-Processing, 3D DLV Clearance & Official Reporting Guide

> Standardized, confidential-free workflow for post-processing Altair Radioss
> ROPS (`GB/T 17922-2014 / ISO 3471:2008`) and FOPS Level I / II
> (`GB/T 17771-2010 / ISO 3449:2005`) explicit simulations and generating
> template-preserving Word (`.docx`) / PDF certification reports.

---

## 1. HyperView 2026.1 Headless / Scripted Batch Automation

Use `tools/hv_postprocess.py gen-tcl` and `run-hv` to automate contour captures
and nodal coordinate exports across multiple `.h3d` files without manual GUI clicks.

### 1.1 Launch & Exit Hang Prevention
- Launch command (Windows):
  ```powershell
  hw.exe -clientconfig "<Altair>/hwdesktop/hwpost.dat" -tcl "<script.tcl>"
  ```
- **Do NOT pass `-b` (batch flag)** when calling `sess CaptureScreen png ...` —
  HyperView requires an initialized graphics context for screen capture.
- **Sentinel-flag clean exit**: GUI `hw.exe` occasionally hangs at process exit
  even after `hwi CloseStack`. Always write a sentinel file (`HV_DONE.flag`) as
  the last line of the Tcl script, poll for that file in the caller (PowerShell
  or `hv_postprocess.py run-hv`), wait ~0.8 s for file flush, and cleanly kill
  the PID (`Stop-Process` / `proc.terminate()`).

### 1.2 Handle Lifecycle Across Multiple H3D Models
- Always assign **unique handle names** per case (e.g., `mdl_r_b`, `res_r_b`,
  `cnt_r_b`) and call `ReleaseHandle` on every handle (`SelectionSet`,
  `QueryCtrl`, `Legend`, `ContourCtrl`, `ResultCtrl`, `Model`) **before**
  calling `anim RemoveAllModels` — otherwise HyperView raises:
  `object with this name already exists`.

### 1.3 Orthonormal Row-Major View Matrices (`+Y`-up vs `+Z`-up)
Verify the cab's true vertical axis before capturing (never trust HyperView's
default `iso` button — it assumes `+Z`-up and places `+Y`-up cabs on their side!).

HyperView's row-major 4×4 `vctrl SetViewMatrix` maps model vectors `[x y z 1]`
to view space `[right, up, toward_camera, 1]`, so the upper-left 3×3 columns
are `[r, u, f]` with `f = normalize(eye_dir)`, `r = normalize(up_hint × f)`,
`u = f × r`:

```text
[ r.x  u.x  f.x  0 ]
[ r.y  u.y  f.y  0 ]
[ r.z  u.z  f.z  0 ]
[  0    0    0   1 ]
```

Always call `vctrl SetPerspectiveMode false` for orthographic DLV side/front
clearance shots so perspective foreshortening never distorts gaps.

Example verified **`+Y`-up** matrices (`X` longitudinal, `Y` up, `Z` lateral):
- Front-left isometric `(-0.85, +0.42, +1.0)`:
  `0.761939 0.197396 -0.616833 0 0 0.952420 0.304788 0 0.647648 -0.232230 0.725686 0 0 0 0 1`
- Front ortho `(-1, 0, 0)` (ROPS Step 1 lateral racking vs DLV):
  `0 0 -1 0 0 1 0 0 1 0 0 0 0 0 0 1`
- Side ortho `(0, 0, +1)` (FOPS impact & ROPS Step 2/3 vs DLV):
  `1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1`

Use `hv_postprocess.py gen-tcl` with `"up_axis": "Y"` or `"Z"` to compute these
automatically.

### 1.4 Verified HyperView 2026.1 API Traps
| Mistake | Verified API |
| :--- | :--- |
| `anim GetViewControlHandle vctrl` | **`win GetViewControlHandle vctrl`** |
| `res GetQueryCtrlHandle qc` | **`mdl GetQueryCtrlHandle qc`** |
| `$ss Remove "component == 3785"` | **`$ss Subtract "component == 3785"`** |
| Contour max includes hammer / rigid plates | **`cnt SetSelectionSet $eid_cab`** (element set subtracting DLV, rig plates, and hammer) |
| Stale legend max after switching `DataType` | Toggle **`cnt SetEnableState false`** → set selection/type/comp/avg → **`cnt SetEnableState true`** → **`anim Draw; anim Draw`**, then read `leg GetMin`/`leg GetMax` |
| Assuming `SetVisibility false` hides uncontoured hammer | In contour mode, excluded `No Result` parts may stay rendered in gray; either label captions honestly (e.g., "impactor shown gray") or use `mdl Mask` |

### 1.5 Required Metrics Logged Per Peak Frame
For every ROPS step (`Step 1 / 2 / 3`) and every FOPS drop location (`Pos 1 / 2`),
always extract and log cab-only:
- `Displacement` (`Mag`, averaging `none`) in `mm`
- `Plastic Strain` (`Scalar value`, **both** `simple` and `none`) — remember
  `Simple` averages nodal jumps while `None` exposes corner peaks; check against
  BIQUAD deletions rather than extrapolating UTS
- `Von Mises` (`Scalar value`, averaging `simple`) in `GPa` (`×1000` for `MPa`)
- Full-model deformed nodal coordinates via `QueryCtrl` (`node.id node.coords`)

---

## 2. Exact 3D Watertight DLV Signed-Distance Clearance Analysis

Do **NOT** judge DLV compliance from 2D screenshots alone, and avoid HyperView's
`Minimum Distance` across `2,000 × 190,000` pairs (slow: `~100 s` per frame).

### 2.1 Fast Coordinate Export + Exact Solid-Angle Algorithm
1. In HyperView Tcl, export all deformed nodes (~`1 s` per frame):
   ```tcl
   $qc SetSelectionSet $nid_all
   $qc SetQuery "node.id node.coords"
   $qc WriteData "frame_coords.csv"
   ```
   Note: HyperView writes space-separated `x y z` inside CSV column 2
   (`242648,781.125 90.095 -447.787 `).
2. Run `tools/dlv_clearance_3d.py` to:
   - Verify the DLV shell surface is a **closed watertight 2-manifold** (every
     edge has valence `2`, positive outward signed volume).
   - Compute exact **solid-angle inside/outside test** (`|Ω| > 6.0` ⇒ inside,
     `≈ 4π`; otherwise outside, `≈ 0`) combined with exact **point-to-triangle
     Euclidean distance** (`sd < 0` = intrusion inside DLV, `sd > 0` = clearance
     outside DLV).
   - Evaluate normal-projected shell half-thickness on the closest nodes:
     `sd_skin = sd - (t / 2) * |n_shell · d_hat|`
     This properly distinguishes a **parallel panel** (`|n · d_hat| ≈ 1`, subtract
     full `t/2`) from an **edge-standing flat bar** (`|n · d_hat| ≈ 0`, bottom-edge
     nodes are already the true physical skin!).

### 2.2 Mandatory Checks & Evaluation Zones
Always export and evaluate:
- **`t = 0` static baseline**: separates pre-existing floor/seat bracket overlaps
  (e.g., seat mounting cross-beam inside DLV footbox) from upper-cab structural
  intrusion (`upper_cab` and `roof_zone` subsets).
- **Dynamic peak AND adjacent frames (`t_peak`, `t_peak ± 0.5 ms`)**: explicit
  impacts can graze deepest `0.3–0.5 ms` after the hammer velocity zero-crossing
  when a roof bar whips downward.
- **Rebound / residual end state (`t_end`)**: records elastic recovery separately
  from peak dynamic deflection.
- **FOPS impactor-to-DLV clearance**: verifies the hammer itself never enters DLV.

### 2.3 Verdict Integrity (Zero Sugarcoating)
Under **`GB/T 17771-2010 / ISO 3449:2005`** and **`GB/T 17922-2014 / ISO 3471:2008`**,
no structural component of the cab roof/guard may intrude into DLV at any instant:
- If `sd < 0` (even `-0.4` to `-0.7 mm` dynamic grazing by 1–2 edge nodes),
  **DO NOT** label the case a full "PASS". Report honestly as **marginal / minor
  dynamic intrusion (`临界轻微侵入`)**, separately stating rebound recovery and
  hammer clearance, and recommend increasing structural clearance to `≥ 15 mm`.
- If `0 < sd < 5 mm` (especially after subtracting `t/2`), flag **PASS with tight
  margin (`通过，裕度偏紧`)** considering real-world chassis/mount compliance.

---

## 3. Engineering Curves & Multi-Panel Comparison Figures

- **Binary `T01` physics**: `/TH/INTER` and `/TH/RBODY` store **impulse**
  (`∫ F dt`), never raw force. Use `tools/parse_t01.py` (`diff_impulse`) to
  differentiate to `kN` and trapezoidal-integrate `W = ∫ F du` (`J`).
- **Multi-step ROPS energy check**: For restart files (`T02`, `T03`), always
  evaluate step energy conservation relative to **start-of-file offsets**
  (`ΔE = E_end - E_0`, fixed in `parse_t01.py --check-energy-balance`).
- **Matplotlib standards**:
  - `300 DPI`, Chinese/English sans-serif font (`Microsoft YaHei`, `SimHei`,
    `DejaVu Sans`), `axes.unicode_minus = False`.
  - Distinguish **step-relative displacement** (`ΔDY`, `ΔDX` reset at step start)
    from **cumulative total displacement** (`DY_min`, `DX_min` from `t = 0`) on
    axis labels and legends.
  - On dual-axis plots, place legends **below the axes**
    (`loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2`) so curves are never
    occluded.
  - Draw dashed green regulatory target lines (e.g., `F_side`, `U_side`).
- **Multi-panel HyperView composites (`PIL`)**:
  - Trim excess outer pure-white margins with small padding (`pad=12`) so legends
    and triads stay completely intact while models fill each frame.
  - Paste A (pre-mod) and B (post-mod) at identical orthographic scale and canvas
    size (`(a) 改进前结构` | `(b) 改进后结构`), 2×2 grids for disp + plastic strain.

---

## 4. Template-Preserving Official Word (`.docx`) & PDF Report

### 4.1 Preserve Official Template Structure In Place
- **Never** rebuild an official corporate report from a blank `docx.Document()`.
- Always **`shutil.copy2(template.docx, output.docx)`** first and edit in place to
  keep official stamps/seals, header control codes (`form_id / rev`), section
  breaks (`w:sectPr` separating cover/TOC from numbered body pages), footer
  `PAGE`/`NUMPAGES` fields, corporate paragraph styles, and the final signature
  table untouched.
- Never delete the paragraph holding the `Sec 0 → Sec 1` `w:sectPr`; locate and
  keep the signature table handle **before** removing placeholder body nodes.
- Keep unconfirmed metadata (e.g., cropped entrustment ID, blank sample serial,
  reviewer/approver signatures) clearly marked and explicitly remind the user to
  verify/fill before formal issuance.

### 4.2 Recommended Report Structure & Pagination Discipline
1. Cover page (entrustment ID, center ID, sample name/model/serial, test type,
   standard basis, stamp/date) + client info + auto-updating TOC.
2. **一 目的** (explicitly distinguish weakened redesign baseline vs historical
   tested-passed generation — never conflate different design generations!).
3. **二 分析对象** (mass delta, modified PART IDs/materials/thicknesses/welds,
   CAD modification composite).
4. **三 分析方法** & **四 分析参数** (Table 1: regulatory targets & time
   schedule; Table 2: Johnson-Cook + BIQUAD parameters noting ROPS `c = 0` vs
   FOPS `c > 0`).
5. **五 分析结果**:
   - `5.1 有限元模型` (PART/element/weld counts, `0 ERROR`, `HE/IE`, `|ERR|`, FEM setup figure)
   - `5.2 结果汇总` (Table 3: ROPS A-vs-B; Table 4: FOPS A-vs-B — **strictly
     no split tables** across page breaks!)
   - `5.3 响应曲线与结果云图` (sequential `图1..图N`, upright `+Y`-up side-by-side panels)
6. **六 结论与建议** (start on a clean final page together with the signature
   table; state clear PASS / MARGINAL / FAIL verdicts and actionable pre-test
   engineering improvements).

Table formatting XML essentials:
- Repeat header (`w:tblHeader`) and prevent row splitting (`w:cantSplit`).
- Fixed table layout (`w:tblLayout w:type="fixed"`) with matching `w:tblGrid`
  and cell `w:tcW` widths summing to page content width (~`16.0–16.2 cm` on A4).
- Place explicit page breaks before wide/tall tables (`Table 1`, `Table 3`,
  `Table 4`) and before the conclusion chapter when needed to eliminate orphan
  headers or sparse 3-line trailing pages.

### 4.3 Dual COM Field Update & PDF Export (`Word.Application` / `KWPS.Application`)
Use `tools/hv_postprocess.py export-pdf <report.docx>` — it automatically tries
Microsoft Word (`Word.Application`) and falls back to WPS Writer
(`KWPS.Application`) on Windows:
1. Updates all `StoryRanges` fields (including headers & footers).
2. Runs `TablesOfContents(i).Update()` → `Repaginate()` → `UpdatePageNumbers()`.
3. Saves `.docx` and exports PDF via `ExportAsFixedFormat(pdf_path, 17)`.
4. Wraps `doc.Close(False)` and `app.Quit()` in `try/except` (WPS occasionally
   closes its RPC channel before `Quit()` returns even though the PDF wrote cleanly).

### 4.4 Mandatory Page-by-Page PDF Visual QA Gate
Always render/read **every page** of the exported PDF before delivering:
- Cover metadata, seal position, header control ID & report number, footer
  `Page X of Y`.
- TOC page numbers match actual heading pages 1-to-1.
- Zero leftover template placeholders (`XXXX`, `20xx`).
- Zero split/orphaned summary tables (`Table 1`–`Table 4`).
- All figures upright, legible, unclipped, zero legend overlap.
- Cohesive final page holding the conclusion + signature table.
