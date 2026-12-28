# ==============================================================================
# HyperMesh Tcl Helper: Shell Mesh Quality & Explicit Time-Step Audit (ROPS/FOPS)
# Compatible with HyperMesh 2022 / 2025 / 2026.1 (Radioss User Profile)
# Checks:
#   - Min element length < 3.0 mm (explicit timestep red line)
#   - Aspect ratio > 5.0
#   - Warpage > 15.0 deg
#   - Jacobian < 0.6
#   - Estimates natural explicit dt for steel (c = 5423 mm/ms)
# ==============================================================================

namespace eval ::ROPSFOPSMeshCheck {
    variable min_len_limit 3.0
    variable max_ar_limit  5.0
    variable max_warp_limit 15.0
    variable min_jac_limit 0.6
    variable steel_c 5423.24
}

proc ::ROPSFOPSMeshCheck::run {} {
    variable min_len_limit
    variable max_ar_limit
    variable max_warp_limit
    variable min_jac_limit
    variable steel_c

    *clearmark elems 1
    *clearmark elems 2
    *createmark elems 1 "displayed"
    set total_elems [hm_marklength elems 1]
    if {$total_elems == 0} {
        *createmark elems 1 "all"
        set total_elems [hm_marklength elems 1]
    }
    if {$total_elems == 0} {
        tk_messageBox -title "ROPS/FOPS Mesh Check" -icon warning -message "No elements found in model."
        return
    }

    *clearmark elems 2
    *elementtestlength elems 1 $min_len_limit 2 1 2 0 "Min Length < $min_len_limit mm"
    set n_small [hm_marklength elems 2]

    *clearmark elems 2
    *elementtestaspect elems 1 $max_ar_limit 2 2 0 "Aspect > $max_ar_limit"
    set n_ar [hm_marklength elems 2]

    *clearmark elems 2
    *elementtestwarpage elems 1 $max_warp_limit 2 2 0 "Warpage > $max_warp_limit"
    set n_warp [hm_marklength elems 2]

    *clearmark elems 2
    *elementtestjacobian elems 1 $min_jac_limit 2 2 0 "Jacobian < $min_jac_limit"
    set n_jac [hm_marklength elems 2]

    set actual_min 9999.0
    foreach eid [hm_getmark elems 1] {
        set cfg [hm_getvalue elems id=$eid dataname=config]
        if {$cfg == 103 || $cfg == 104} {
            set lmin [hm_getvalue elems id=$eid dataname=minlength]
            if {$lmin > 0.0 && $lmin < $actual_min} {
                set actual_min $lmin
            }
        }
    }

    if {$actual_min < 9998.0} {
        set dt_nat [expr {0.9 * $actual_min / $steel_c}]
        set dt_rec [expr {max(0.0005, min(0.00095, 1.15 * $dt_nat))}]
    } else {
        set actual_min 0.0
        set dt_nat 0.0
        set dt_rec 0.00080
    }

    set msg [format "=== ROPS/FOPS Mesh & Time-Step Audit ===\nTotal checked elements: %d\n\nQuality Violations:\n  - Min edge < %.1f mm: %d\n  - Aspect ratio > %.1f: %d\n  - Warpage > %.1f deg: %d\n  - Jacobian < %.2f: %d\n\nTime-Step Estimate (Steel c=%.0f mm/ms):\n  - Actual L_min = %.3f mm\n  - Natural dt = %.6f ms\n  - Recommended /DT/NODA/CST: 0.00080 (FOPS) / 0.00095 (ROPS) | est <= %.6f ms\n\nReminder: Run Normals check before export!" \
        $total_elems $min_len_limit $n_small $max_ar_limit $n_ar $max_warp_limit $n_warp $min_jac_limit $n_jac $steel_c $actual_min $dt_nat $dt_rec]
    puts $msg
    tk_messageBox -title "ROPS/FOPS Mesh Check" -icon info -message $msg
    *clearmark elems 1
    *clearmark elems 2
}

::ROPSFOPSMeshCheck::run
