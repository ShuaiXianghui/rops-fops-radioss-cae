# Altair Radioss (2022–2026.1) Verified 100-Column Card Cheatsheet — ROPS & FOPS

> **Unit System**: **`kg - mm - ms`** (`kN`, `GPa`, `J`, `mm/ms`, `kg/mm³`, `g = 0.00981 mm/ms²`).
> Every blank field below matters — Altair Radioss & HyperMesh 2026.1 (`hmbatch.exe`) enforce strict 10/20-column boundaries.

---

## 1. Steel Plasticity (`/MAT/PLAS_JOHNS`) & Ductile `/FAIL/BIQUAD`

- **FOPS dynamic impact**: enable Cowper-Symonds strain-rate hardening (`c > 0`, `EPS_DOT_0 = 0.0010`, `ICC = 1`, `Fsmooth = 1`, `F_cut = 1.0`).
- **ROPS quasi-static**: set **`c = 0.0`, `EPS_DOT_0 = 0.0`, `ICC = 0`, `Fsmooth = 0`** (no artificial time-scaling hardening!).

| Grade | `RHO_I` (kg/mm³) | `E` (GPa) | `Nu` | `SIG_Y` (GPa) | `UTS` (GPa) | `EUTS` | FOPS `c` | BIQUAD `C1/C2/C3/C4/C5` | `P_THICKFAIL` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- | ---: |
| **Q235** | `7.80E-06` | `212.0` | `0.288` | `0.30` | `0.46` | `0.25` | `0.0400` | `1.20 / 0.60 / 0.45 / 0.48 / 0.85` | `0.80` |
| **Q355** | `7.85E-06` | `206.0` | `0.280` | `0.38` | `0.55` | `0.25` | `0.0350` | `0.95 / 0.48 / 0.35 / 0.38 / 0.68` | `0.80` |
| **BS600** | `7.85E-06` | `206.0` | `0.280` | `0.60` | `0.65` | `0.15` | `0.0250` | `0.65 / 0.32 / 0.22 / 0.25 / 0.45` | `0.80` |
| **BS700** | `7.85E-06` | `206.0` | `0.280` | `0.70` | `0.75` | `0.15` | `0.0200` | `0.52 / 0.26 / 0.18 / 0.20 / 0.36` | `0.80` |

```radioss
/FUNCT/1010
BIQUAD_Mesh_Scale_ELREF5
#                  X                   Y
                 2.0                1.35
                 4.0                1.08
                 5.0                1.00
                 8.0                0.84
                12.0                0.72
                20.0                0.60
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/FAIL/BIQUAD/1
#                 C1                  C2                  C3                  C4                  C5
              1.2000              0.6000              0.4500              0.4800              0.8500
#        P_THICKFAIL    M_FLAG    S_FLAG          INST_START            FCT_IDEL              EI_REF
              0.8000         0         1              0.0000                1010              5.0000
#              ICOUP               DCRIT                 EXP    FAILIP
                   0              0.0000              1.0000         1
```
> **Column Trap**: On `/FAIL/BIQUAD` Card 2, cols `61–70` MUST be **10 blank spaces** so `FCT_IDEL = 1010` lands in cols `71–80`! Otherwise HyperMesh 2026.1 fails with `unsupported field exists for BIQUAD keyword: 1010`.

---

## 2. Shell & Solid Properties (`/PROP/SHELL`, `/PROP/SOLID`)

```radioss
/PROP/SHELL/1
t3
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0
#                 Hm                  Hf                  Hr                  Dm                  Dn

#        N                         Thick              Ashear              Ithick     Iplas      Ipos
         5                        3.0000                                       1         1
```
> **Column Trap**: On `/PROP/SHELL` Card 3, cols `61–70` MUST be **10 blank spaces** before `Ithick = 1` (cols `71–80`) and `Iplas = 1` (cols `81–90`) — fixes `WARNING 100214` across all shell properties!

```radioss
/PROP/SOLID/903
Solid_HEPH_Hammer_903
#   Isolid    Ismstr               Icpre  Itetra10     Inpts   Itetra4    Iframe                  dn
        24         4                   1
#                 qa                  qb                   h

#         deltaT_min


```
*(Include trailing blank lines under `/BEGIN 2026` to eliminate `WARNING 100217`!)*

---

## 3. Seam-Weld Springs (`/SKEW/FIX/909` + `/PROP/SPR_BEAM`) & ROPS Follower Springs

- **1D Seam-Weld Springs**: off-axis `/SKEW/FIX/909`, `Inertia = 0.05`, `K1..3 = 500`, `K4..6 = 5000`, **`DeltaMin/DeltaMax = 0.0`** (clear HyperMesh default `±1.25`!), `Ifail = 0`.
- **ROPS 3-Axis Damped Weak Follower Springs (`/PROP/SPR_BEAM/16`)**: `Mass = 1.0E-4`, `Inertia = 1.0E-3`, **`K1 = K2 = K3 = 0.01` kN/mm (10 N/mm)**, **`C1 = C2 = C3 = 0.03` kN·ms/mm** — completely damps top-plate lateral sway without resisting cab crush!

```radioss
/SKEW/FIX/909
Skew_SeamWeld_OffAxis
#                 Ox                  Oy                  Oz
            0.000000            0.000000            0.000000
#                 X1                  Y1                  Z1
            0.300000            0.700000            0.648074
#                 X2                  Y2                  Z2
            0.919145           -0.393919            0.000000
```

---

## 4. Tied Welds (`/INTER/TYPE2`) — Exact 100-Column `Spotflag = 27`

```radioss
/INTER/TYPE2/1
SeamWeld_1DSpring_Spot27
# grnod_id   surf_id    Ignore  Spotflag     Level   Isearch     Idel2                       dsearch
      1001      1002         1        27         0         0         0                       10.0000

```
*(Cols `1–10` `grnod_id`, `11–20` `surf_id`, `21–30` `Ignore=1`, `31–40` `Spotflag=27`, `41–50` `Level`, `51–60` `Isearch`, `61–70` `Idel2`, `71–80` **blank**, `81–100` **`dsearch=10.0000`** + blank Card 2!)*

- Use `Spotflag = 25` (`Fscale_stiff = 1.0`) ONLY for direct shell-edge-to-shell-face ties with NO 1D springs.

---

## 5. General Contact (`/INTER/TYPE7`) — CRITICAL 20-Column `dtmin`

```radioss
/INTER/TYPE7/199
side1
#  Slav_id   Mast_id      Istf      Ithe      Igap                Ibag      Idel     Icurv      Iadm
       415       414         4         0         2                   0         1
#          Fscalegap             GAP_MAX             Fpenmax
              0.8000                                  0.8000
#              Stmin               Stmax          %mesh_size               dtmin  Irem_gap   Irem_i2
              1.0000                                                                     0
#              Stfac                Fric              Gapmin              Tstart               Tstop
              1.0000              0.1000              0.5000
#      IBC                        Inacti                VisS                VisF              Bumult
       000                             6
#    Ifric    Ifiltr               Xfreq     Iform   sens_ID   fct_IDF            Ascale_F   fric_ID
         0         0                                       2         4
```
> **CRITICAL Column Trap**: Card 3 has **FOUR 20-char fields** (`Stmin`, `Stmax`, `%mesh_size`, **`dtmin`** cols `61–80`) followed by TWO 10-char fields (`Irem_gap` cols `81–90`, `Irem_i2` cols `91–100`). A 10-char typo puts `Irem_gap = 2` into `dtmin = 2.0 ms`, silently deleting EVERY cab node on first contact!

| Contact Pair | `Fric` | `Gapmin` | `Fscalegap` | `Fpenmax` | `Idel` | `Irem_gap` | `sens_ID` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FOPS Hammer ↔ Upper Cab (`260`) | `0.15` | `1.0` | `0.80` | blank | `2` | `2` | `0` |
| FOPS Upper Cab Self (`261`) | `0.15` | `0.5` | `0.80` | blank | `2` | `2` | `0` |
| ROPS Side Plate (`199`) | `0.10` | `0.5` | `0.80` | `0.80` | `1` | `0` | **`4`** |
| ROPS Top / Long Plate (`200/201`) | `0.10` | `0.5` | `0.80` | blank | `1` | `0` | `0` |
| ROPS Full-Cab Self (`250`) | `0.15` | `0.5` | `0.80` | blank | `2` | `2` | `0` |

---

## 6. Rigid Body (`/RBODY`) — Exact 100-Column Card 1

```radioss
/RBODY/9001
FOPS_Hammer_227kg_RBODY
#  node_ID   sens_ID   Skew_ID    Ispher                Mass   grnd_ID     Ikrem      ICoG   surf_ID
    900001                                                         901                   3
#               J_XX                J_YY                J_ZZ

#               J_XY                J_YZ                J_XZ

#  Ioptoff   Iexpams     Ifail

```
*(Cols `1–10` `node_ID`, cols `11–60` **50 blanks** when `Mass` left blank, cols `61–70` `grnd_ID`, cols `71–80` blank, cols `81–90` `ICoG=3`, cols `91–100` blank.)*

---

## 7. Pure `/SET/GENERAL` & ROPS 4-Sensor Stop Chain

- Always use pure `/SET/GENERAL` (`KEY=PART` or `KEY=NODE`, max 9 IDs per line) — never mix `/SET/GENERAL` with `/GRNOD/*` or `/SURF/*` in one HyperMesh 2026.1 deck!
- Always give slave and master sides of self-contact **distinct `/SET/GENERAL` IDs** (e.g. `520` / `521`).
- 4-Sensor stop chain: `/SENSOR/RBODY/1` (`TF`, `Fmax = F_side`) + `/SENSOR/WORK/2` (`node_ID1`, `rbody_ID`, `Wmax = U_side`) → `/SENSOR/AND/3` (`2, 1`) → `/SENSOR/NOT/4` (`3`) bound to `side1` (`TYPE7/199`, `sens_ID = 4`).

---

## 8. Engine Files — FOPS vs ROPS Optimized Schedule

- **FOPS (`0001.rad`)**: `/RUN/<name>/1/ 50.000`, **NO `/ADYREL`!**, `/DT/NODA/CST/0 0.9000 0.000800 0.0`, `/TFILE/0 0.1000`, `/H3D/DT 0.0 0.5000`.
- **ROPS Step 1 (`0001.rad`)**: `285.000 ms`, `/ADYREL 262.000`, `/DT/NODA/CST/0 0.9000 0.000950 0.0`, `/TFILE/0 0.5000`, `/H3D/DT 0.0 5.0000`, `/BCS/ROT/XYZ` on top & long master nodes.
- **ROPS Step 2 (`0002.rad`)**: `465.000 ms`, `/ADYREL 447.000`, `/BCS/ROT/XYZ` (top+long), `/BCS/TRA/XZ` (top), `/DEL/SPRING/1` (delete top follower springs).
- **ROPS Step 3 (`0003.rad`)**: `585.000 ms`, `/ADYREL 572.000`, `/BCS/ROT/XYZ` (long), `/BCS/TRA/YZ` (long), `/DEL/SPRING/1` (delete long follower springs).
