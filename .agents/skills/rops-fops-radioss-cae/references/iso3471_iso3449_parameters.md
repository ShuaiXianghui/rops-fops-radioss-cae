# ROPS (`GB/T 17922-2014 / ISO 3471:2008`) & FOPS (`GB/T 17771-2010 / ISO 3449:2005`) Reference Parameters

> Unit conversion in Radioss **`kg - mm - ms`**:
> Force `1 kN = 1000 N` | Energy `1 J = 1 kN·mm` | Velocity `1 mm/ms = 1 m/s` | Stress/Modulus `1 GPa = 1000 MPa` | Gravity `g = 0.00981 mm/ms²` (`9.81 m/s²`).

---

## 1. ROPS Performance Requirements — `GB/T 17922-2014` / `ISO 3471:2008` Table 1

Applies to earthmoving machinery and rough-terrain / telescopic handlers with machine operating mass $M > 700\text{ kg}$.

### Mandatory Sequential Loading Order (NO Repair Between Steps)
1. **Step 1 — Side (Lateral)**: Apply displacement until BOTH minimum force $F_{\text{side}}$ AND absorbed energy $U_{\text{side}}$ are reached, then unload.
2. **Step 2 — Top (Vertical)**: Apply vertical force up to $F_{\text{vert}}$, hold briefly for equilibrium, then unload.
3. **Step 3 — Longitudinal (Rear/Front)**: Apply longitudinal force up to $F_{\text{long}}$, hold briefly, then unload.

*(Note: Vertical force formula for ALL 4 categories below is $F_{\text{vert}} = 19.61 \cdot M$ in N, i.e., $0.01961 \cdot M$ in kN.)*

### Table 1 Formulas ($M$ in `kg`, $F$ in `N`, $U$ in `J`)

| Machine Category (`standards_calc.py --category`) | Mass Range (kg) | Side Force $F_{\text{side}}$ (N) | Side Energy $U_{\text{side}}$ (J) | Long Force $F_{\text{long}}$ (N) |
| :--- | :--- | :--- | :--- | :--- |
| **`wheeled_earthmoving`** (loaders, telehandlers, wheeled dozers) | $700 < M \le 10000$ | $6.0 M$ | $12500 (M/10000)^{1.25}$ | $4.8 M$ |
| | $10000 < M \le 128600$ | $60000 (M/10000)^{1.20}$ | $12500 (M/10000)^{1.25}$ | $48000 (M/10000)^{1.20}$ |
| | $M > 128600$ | $10.0 M$ | $2.37 M$ | $8.0 M$ |
| **`tracked_earthmoving`** (crawler dozers, loaders) | $700 < M \le 4630$ | $6.0 M$ | $13000 (M/10000)^{1.25}$ | $4.8 M$ |
| | $4630 < M \le 59500$ | $70000 (M/10000)^{1.20}$ | $13000 (M/10000)^{1.25}$ | $56000 (M/10000)^{1.20}$ |
| | $M > 59500$ | $10.0 M$ | $2.03 M$ | $8.0 M$ |
| **`grader`** (motor graders) | $700 < M \le 2140$ | $6.0 M$ | $15000 (M/10000)^{1.25}$ | $4.8 M$ |
| | $2140 < M \le 38010$ | $70000 (M/10000)^{1.20}$ | $15000 (M/10000)^{1.25}$ | $56000 (M/10000)^{1.20}$ |
| | $M > 38010$ | $8.0 M$ | $2.09 M$ | $6.4 M$ |
| **`roller`** (compactors / rollers) | $700 < M \le 10000$ | $5.0 M$ | $9500 (M/10000)^{1.25}$ | $4.0 M$ |
| | $10000 < M \le 53780$ | $50000 (M/10000)^{1.20}$ | $9500 (M/10000)^{1.25}$ | $40000 (M/10000)^{1.20}$ |
| | $M > 53780$ | $7.0 M$ | $1.45 M$ | $5.6 M$ |

### Worked Examples (`wheeled_earthmoving`)

| Mass $M$ (kg) | Side $F_{\text{side}}$ (kN) | Side $U_{\text{side}}$ (J) | Top $F_{\text{vert}}$ (kN) | Long $F_{\text{long}}$ (kN) |
| ---: | ---: | ---: | ---: | ---: |
| `10,000` | `60.000` | `12,500.00` | `196.100` | `48.000` |
| `13,700` | `87.542` | `18,527.24` | `268.657` | `70.034` |
| `18,000` | `121.448` | `26,061.75` | `352.980` | `97.158` |

### DLV Acceptance Criteria (`ISO 3164`)
- No structural part of the cab, roof, or mounting plate may intrude into the **Deflection-Limiting Volume (DLV)** during any of the three loading steps or post-unload states.
- During lateral or longitudinal loading, the DLV is permitted to tilt/rotate up to **`15°`** about the seat index / pivoting axis per ISO 3471 (evaluate conservatively against rigid DLV first).
- Inspect bolted mounts / weld seams separately: no catastrophic detachment of cab from chassis mounts.

---

## 2. FOPS Performance Requirements — `GB/T 17771-2010` / `ISO 3449:2005`

| Acceptance Level | Energy $E$ (J) | Standard Drop Object | Nominal Mass $m$ (kg) | Drop Height $H$ (m) | Contact Velocity $v_{\text{imp}}$ (mm/ms) |
| :--- | ---: | :--- | ---: | ---: | ---: |
| **Level I** | `1,365` | Solid steel sphere | `45.0` | `3.092` | `7.7889` |
| **Level II** | `11,600` | Conical-nose steel cylinder (`Fig. 2b`) | `227.0` | `5.209` | `10.1095` |

### ISO 3449 Fig. 2b Level II Hammer Geometry (`227 kg`, Axis Symmetric)
- Flat contact face diameter: **`Ø203 mm`** (inner flat radius `r = 88.5 mm` transitioning through **`R13 mm`** edge fillet to `r = 101.5 mm` at `h = 13.0 mm`).
- Conical bevel: linear flare from `(r = 101.5 mm, h = 13.0 mm)` to `(r = 128.0 mm, h = 75.0 mm)`.
- Cylindrical body: outer diameter **`Ø256 mm`** (`r = 128.0 mm`) from `h = 75.0 mm` to total height **`584.0 mm`**.
- **True 3D rotational inertia** (pure-Hex8 solid mesh): `I_axial ≈ 1.83E6 kg·mm²`, `I_transverse ≈ 7.12E6 kg·mm²` — never substitute a thin shell with lumped mass and blank `J`!

### Gravity-Compensated Launch Velocity
To hit the roof at exact kinetic energy $E$ after crossing an initial air gap $h_{\text{gap}}$ (recommended **`10.0 mm`** above the highest sloped-roof surface point including shell `t/2` within footprint `r ≤ 135 mm`):

$$v_{\text{imp}} = \sqrt{\frac{2 E}{m}},\qquad v_0 = -\sqrt{v_{\text{imp}}^2 - 2 g h_{\text{gap}}}$$

For Level II (`E = 11,600 J`, `m = 227.0 kg`, `g = 0.00981 mm/ms²`, `h_gap = 10.0 mm`):
- $v_{\text{imp}} = 10.10953\text{ mm/ms}$
- $v_0 = -10.09982\text{ mm/ms}$ (`KE_0 = 11,577.7 J`, gains `+22.3 J` falling `10.0 mm` → exact **`11,600.0 J`** at first contact!)

### Drop-Point Selection & Pass/Fail Criteria
- Select **at least 2 impact locations** centered directly over the vertical projection of the DLV (e.g., **Pos1** over primary roof guard bars; **Pos2** over weakest/widest thin roof plate area inside DLV).
- **PASS** if and only if:
  1. The hammer does NOT punch through / completely sever the roof structure;
  2. No structural element or detached debris intrudes into the DLV at peak dynamic deflection OR during rebound.
