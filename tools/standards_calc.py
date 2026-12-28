#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GB/T 17922-2014 (ISO 3471:2008) ROPS & GB/T 17771-2010 (ISO 3449:2005) FOPS
Standard Load, Energy & Gravity-Compensated Impact Velocity Calculator.

Radioss consistent unit system: kg - mm - ms
  - Mass     : kg
  - Force    : kN (1 kN = 1000 N)
  - Energy   : J  (1 J = 1 kN*mm)
  - Velocity : mm/ms (= m/s)
  - Gravity  : 0.00981 mm/ms^2
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass


@dataclass
class RopsTargets:
    category: str
    category_cn: str
    mass_kg: float
    side_force_N: float
    side_energy_J: float
    vert_force_N: float
    long_force_N: float

    @property
    def side_force_kN(self) -> float:
        return self.side_force_N / 1000.0

    @property
    def vert_force_kN(self) -> float:
        return self.vert_force_N / 1000.0

    @property
    def long_force_kN(self) -> float:
        return self.long_force_N / 1000.0


@dataclass
class FopsTargets:
    level: int
    energy_J: float
    hammer_mass_kg: float
    drop_height_m: float
    impact_velocity_mm_ms: float
    gap_mm: float
    launch_velocity_mm_ms: float  # negative magnitude (downward)
    initial_ke_J: float


def calc_rops_iso3471(mass_kg: float, category: str = "wheeled_earthmoving") -> RopsTargets:
    """Compute minimum ROPS requirements per GB/T 17922-2014 / ISO 3471:2008 Table 1."""
    m = float(mass_kg)
    if m <= 700.0:
        raise ValueError(f"GB/T 17922 applies to machine mass > 700 kg; got {m} kg")

    f_vert = 19.61 * m

    if category == "wheeled_earthmoving":
        cat_cn = "Wheeled earthmoving (loaders, telehandlers, wheeled dozers)"
        if m <= 10000.0:
            f_side = 6.0 * m
            u_side = 12500.0 * (m / 10000.0) ** 1.25
            f_long = 4.8 * m
        elif m <= 128600.0:
            f_side = 60000.0 * (m / 10000.0) ** 1.20
            u_side = 12500.0 * (m / 10000.0) ** 1.25
            f_long = 48000.0 * (m / 10000.0) ** 1.20
        else:
            f_side = 10.0 * m
            u_side = 2.37 * m
            f_long = 8.0 * m
    elif category == "tracked_earthmoving":
        cat_cn = "Tracked earthmoving (crawler dozers, loaders)"
        if m <= 4630.0:
            f_side = 6.0 * m
            u_side = 13000.0 * (m / 10000.0) ** 1.25
            f_long = 4.8 * m
        elif m <= 59500.0:
            f_side = 70000.0 * (m / 10000.0) ** 1.20
            u_side = 13000.0 * (m / 10000.0) ** 1.25
            f_long = 56000.0 * (m / 10000.0) ** 1.20
        else:
            f_side = 10.0 * m
            u_side = 2.03 * m
            f_long = 8.0 * m
    elif category == "grader":
        cat_cn = "Motor grader"
        if m <= 2140.0:
            f_side = 6.0 * m
            u_side = 15000.0 * (m / 10000.0) ** 1.25
            f_long = 4.8 * m
        elif m <= 38010.0:
            f_side = 70000.0 * (m / 10000.0) ** 1.20
            u_side = 15000.0 * (m / 10000.0) ** 1.25
            f_long = 56000.0 * (m / 10000.0) ** 1.20
        else:
            f_side = 8.0 * m
            u_side = 2.09 * m
            f_long = 6.4 * m
    elif category == "roller":
        cat_cn = "Compactor / Roller"
        if m <= 10000.0:
            f_side = 5.0 * m
            u_side = 9500.0 * (m / 10000.0) ** 1.25
            f_long = 4.0 * m
        elif m <= 53780.0:
            f_side = 50000.0 * (m / 10000.0) ** 1.20
            u_side = 9500.0 * (m / 10000.0) ** 1.25
            f_long = 40000.0 * (m / 10000.0) ** 1.20
        else:
            f_side = 7.0 * m
            u_side = 1.45 * m
            f_long = 5.6 * m
    else:
        raise ValueError(f"Unsupported category: {category}")

    return RopsTargets(
        category=category,
        category_cn=cat_cn,
        mass_kg=m,
        side_force_N=f_side,
        side_energy_J=u_side,
        vert_force_N=f_vert,
        long_force_N=f_long,
    )


def calc_fops_iso3449(
    level: int = 2,
    hammer_mass_kg: float | None = None,
    gap_mm: float = 10.0,
    g_m_s2: float = 9.81,
) -> FopsTargets:
    """Compute FOPS impact targets per GB/T 17771-2010 / ISO 3449:2005."""
    if level == 1:
        energy = 1365.0
        mass = 45.0 if hammer_mass_kg is None else float(hammer_mass_kg)
    elif level == 2:
        energy = 11600.0
        mass = 227.0 if hammer_mass_kg is None else float(hammer_mass_kg)
    else:
        raise ValueError("FOPS level must be 1 (1365 J) or 2 (11600 J)")

    if gap_mm < 0.0:
        raise ValueError("gap_mm must be >= 0")

    g_mm_ms2 = g_m_s2 * 1.0e-3
    height_m = energy / (mass * g_m_s2)
    v_imp = math.sqrt(2.0 * energy / mass)
    v_launch_sq = v_imp * v_imp - 2.0 * g_mm_ms2 * gap_mm
    if v_launch_sq <= 0.0:
        raise ValueError(f"gap_mm={gap_mm} exceeds free-fall height {height_m*1000:.1f} mm")
    v_launch = -math.sqrt(v_launch_sq)
    ke0 = 0.5 * mass * v_launch * v_launch

    return FopsTargets(
        level=level,
        energy_J=energy,
        hammer_mass_kg=mass,
        drop_height_m=height_m,
        impact_velocity_mm_ms=v_imp,
        gap_mm=gap_mm,
        launch_velocity_mm_ms=v_launch,
        initial_ke_J=ke0,
    )


def format_summary(rops: RopsTargets, fops: FopsTargets) -> str:
    return "\n".join([
        "=" * 68,
        "  ROPS / FOPS Standard Load Summary (Radioss unit: kg - mm - ms)",
        "=" * 68,
        f"  Machine Category : {rops.category_cn}",
        f"  Operating Mass M : {rops.mass_kg:.1f} kg",
        "-" * 68,
        "  [ROPS - GB/T 17922-2014 / ISO 3471:2008] Order: Side -> Top -> Long",
        f"    1) Side min force   F_side : {rops.side_force_kN:9.3f} kN  ({rops.side_force_N:.2f} N)",
        f"    2) Side min energy  U_side : {rops.side_energy_J:9.2f} J",
        f"    3) Top  min force   F_vert : {rops.vert_force_kN:9.3f} kN  ({rops.vert_force_N:.2f} N)",
        f"    4) Long min force   F_long : {rops.long_force_kN:9.3f} kN  ({rops.long_force_N:.2f} N)",
        "-" * 68,
        f"  [FOPS - GB/T 17771-2010 / ISO 3449:2005] Acceptance Level {fops.level}",
        f"    1) Impact energy    E      : {fops.energy_J:9.1f} J",
        f"    2) Hammer mass      m      : {fops.hammer_mass_kg:9.3f} kg",
        f"    3) Free-fall height H      : {fops.drop_height_m:9.3f} m",
        f"    4) Contact velocity v_imp  : {fops.impact_velocity_mm_ms:9.5f} mm/ms (m/s)",
        f"    5) Initial gap      h_gap  : {fops.gap_mm:9.2f} mm",
        f"    6) Launch velocity  v0     : {fops.launch_velocity_mm_ms:9.5f} mm/ms (KE0 = {fops.initial_ke_J:.2f} J)",
        "=" * 68,
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description="ROPS / FOPS Standard Load Calculator (GB/T 17922 & GB/T 17771)")
    parser.add_argument("-m", "--mass", type=float, default=13700.0, help="Machine operating mass (kg), default 13700")
    parser.add_argument(
        "-c",
        "--category",
        default="wheeled_earthmoving",
        choices=["wheeled_earthmoving", "tracked_earthmoving", "grader", "roller"],
        help="ISO 3471 machine category (default wheeled_earthmoving)",
    )
    parser.add_argument("--fops-level", type=int, default=2, choices=[1, 2], help="FOPS level (1 or 2, default 2)")
    parser.add_argument("--hammer-mass", type=float, default=None, help="Override hammer mass (kg)")
    parser.add_argument("--gap-mm", type=float, default=10.0, help="Initial hammer clearance gap (mm), default 10.0")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of formatted text")
    args = parser.parse_args()

    rops = calc_rops_iso3471(args.mass, args.category)
    fops = calc_fops_iso3449(args.fops_level, args.hammer_mass, gap_mm=args.gap_mm)

    if args.json:
        payload = {
            "rops": {
                **asdict(rops),
                "side_force_kN": round(rops.side_force_kN, 4),
                "vert_force_kN": round(rops.vert_force_kN, 4),
                "long_force_kN": round(rops.long_force_kN, 4),
            },
            "fops": asdict(fops),
        }
        print(json.dumps(payload, indent=2))
    else:
        print(format_summary(rops, fops))


if __name__ == "__main__":
    main()
