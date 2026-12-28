# ==============================================================================
# HyperMesh 2022 / 2025 / 2026.1 One-Click ROPS/FOPS Material & Property Helper
# Unit System: kg - mm - ms (Force: kN, Stress/Modulus: GPa, Energy: J)
#
# Creates & imports via native Radioss reader ({#radioss\radiossblk}):
#   - Q235, Q355, BS600, BS700 (/MAT/PLAS_JOHNS + ductile /FAIL/BIQUAD)
#     with toggle for FOPS (strain-rate ON) vs ROPS (quasi-static c = 0.0)
#   - Q235e elastic (/MAT/ELAST, no BIQUAD) for DLV & rigid loading plates
#   - Standardized QEPH shells (Ishell=24, Ismstr=4, Ish3n=2, N=5, Ithick=1, Iplas=1)
#   - Off-axis /SKEW/FIX/909 + 1D seam-weld /PROP/SPR_BEAM (DeltaMin/Max = 0.0)
#   - ROPS 3-axis damped weak follower spring (K1..3=0.01 kN/mm, C1..3=0.03 kN*ms/mm)
# ==============================================================================

namespace eval ::ROPSFOPSMatGen {
    variable mode "FOPS"
    variable add_shells 1
    variable add_weld_spr 1
    variable add_follower_spr 1
    variable shell_list "2.0 2.5 3.0 4.0 5.0 6.0 8.0 10.0 12.0"
    variable rule "#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|\n"
}

proc ::ROPSFOPSMatGen::make_steel {mid name rho E nu sy uts ag c_rate} {
    variable rule
    set s "${rule}/MAT/PLAS_JOHNS/${mid}\n${name}\n#              RHO_I\n"
    append s [format "%20.6E\n" $rho]
    append s "#                  E                  Nu     Iflag        VP                Pmin\n"
    append s [format "%20.4f%20.3f%10d\n" $E $nu 1]
    append s "#              SIG_Y                 UTS                EUTS           EPS_p_max            SIG_max0\n"
    append s [format "%20.4f%20.4f%20.4f%20.6E\n" $sy $uts $ag 1.0e30]
    append s "#                  c           EPS_DOT_0       ICC   Fsmooth               F_cut               Chard\n"
    if {$c_rate > 0.0} {
        append s [format "%20.4f%20.4f%10d%10d%20.4f                    \n" $c_rate 0.001 1 1 1.0]
    } else {
        append s [format "%20.4f%20.4f%10d%10d                                        \n" 0.0 0.0 0 0]
    }
    append s "#                  m              T_melt              rhoC_p                 T_r\n\n"
    return $s
}

proc ::ROPSFOPSMatGen::make_biquad {fid c1 c2 c3 c4 c5 fct_idel} {
    variable rule
    set s "${rule}/FAIL/BIQUAD/${fid}\n"
    append s "#                 C1                  C2                  C3                  C4                  C5\n"
    append s [format "%20.4f%20.4f%20.4f%20.4f%20.4f\n" $c1 $c2 $c3 $c4 $c5]
    # Exact 100-col Card 2: 10-space blank in cols 61-70 before FCT_IDEL (cols 71-80)!
    append s "#        P_THICKFAIL    M_FLAG    S_FLAG          INST_START            FCT_IDEL              EI_REF\n"
    append s [format "%20.4f%10d%10d%20.4f          %10d%20.4f\n" 0.80 0 1 0.0 $fct_idel 5.0]
    append s "#              ICOUP               DCRIT                 EXP    FAILIP\n"
    append s [format "%20d%20.4f%20.4f%10d\n" 0 0.0 1.0 1]
    return $s
}

proc ::ROPSFOPSMatGen::make_shell_prop {pid thick} {
    variable rule
    set lbl [string map {. p} [format "%.1f" $thick]]
    set s "${rule}/PROP/SHELL/${pid}\nShell_QEPH_t${lbl}\n"
    append s "#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail\n"
    append s "        24         4         2         0                                        \n"
    append s "#                 Hm                  Hf                  Hr                  Dm                  Dn\n\n"
    # Exact 100-col Card 3: 10-space blank in cols 61-70 before Ithick (71-80) and Iplas (81-90)!
    append s "#        N                         Thick              Ashear              Ithick     Iplas      Ipos\n"
    append s [format "%10d          %20.4f                              %10d%10d          \n" 5 $thick 1 1]
    return $s
}

proc ::ROPSFOPSMatGen::build_deck {is_fops} {
    variable rule; variable add_shells; variable add_weld_spr; variable add_follower_spr; variable shell_list
    set deck "#RADIOSS STARTER\n${rule}/BEGIN\nROPS_FOPS_MatProp_Lib\n      2022         0\n"
    append deck "                  kg                  mm                  ms\n"
    append deck "                  kg                  mm                  ms\n${rule}"
    append deck "/FUNCT/1010\nBIQUAD_Mesh_Scale_ELREF5\n#                  X                   Y\n"
    append deck "                 2.0                1.35\n                 4.0                1.08\n"
    append deck "                 5.0                1.00\n                 8.0                0.84\n"
    append deck "                12.0                0.72\n                20.0                0.60\n"
    if {$is_fops} {
        set cs {0.040 0.035 0.025 0.020}
    } else {
        set cs {0.0 0.0 0.0 0.0}
    }
    append deck [make_steel 1 "Q235"  7.80e-6 212.0 0.288 0.30 0.46 0.25 [lindex $cs 0]]
    append deck [make_steel 2 "Q355"  7.85e-6 206.0 0.280 0.38 0.55 0.25 [lindex $cs 1]]
    append deck "${rule}/MAT/ELAST/3\nQ235e_Elastic_DLV_Rig\n#              RHO_I\n        7.800000E-06\n"
    append deck "#                  E                  nu\n            212.0000               0.288\n"
    append deck [make_steel 4 "BS600" 7.85e-6 206.0 0.280 0.60 0.65 0.15 [lindex $cs 2]]
    append deck [make_steel 5 "BS700" 7.85e-6 206.0 0.280 0.70 0.75 0.15 [lindex $cs 3]]
    append deck [make_biquad 1 1.20 0.60 0.45 0.48 0.85 1010]
    append deck [make_biquad 2 0.95 0.48 0.35 0.38 0.68 1010]
    append deck [make_biquad 4 0.65 0.32 0.22 0.25 0.45 1010]
    append deck [make_biquad 5 0.52 0.26 0.18 0.20 0.36 1010]
    if {$add_shells} {
        set pid 1
        foreach t $shell_list {
            append deck [make_shell_prop $pid $t]
            incr pid
        }
    }
    if {$add_weld_spr} {
        append deck "${rule}/SKEW/FIX/909\nSkew_SeamWeld_OffAxis\n"
        append deck "#                 Ox                  Oy                  Oz\n"
        append deck "            0.000000            0.000000            0.000000\n"
        append deck "#                 X1                  Y1                  Z1\n"
        append deck "            0.300000            0.700000            0.648074\n"
        append deck "#                 X2                  Y2                  Z2\n"
        append deck "            0.919145           -0.393919            0.000000\n"
        append deck "${rule}/PROP/SPR_BEAM/90\nSeamWeld_SPR_BEAM_OffAxis\n"
        append deck "#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2\n"
        append deck "              0.0015                0.05       909                   0         0         0         0\n"
        foreach kv {500.0 500.0 500.0 5000.0 5000.0 5000.0} {
            append deck "#                  K                   C                   A                   B                   D\n"
            append deck [format "%20.4f%20.4f%20.4f%20.4f%20.4f\n" $kv 0.0 0.0 0.0 0.0]
            append deck "#   fct_ID         H   fct_ID2   fct_ID3   fct_ID4                      DeltaMin            DeltaMax\n"
            append deck "         0         1                                                              0.0000              0.0000\n"
            append deck "#                  F                   E              Ascale              Hscale\n"
            append deck "              0.0000              0.0000              0.0000\n"
        }
    }
    if {$add_follower_spr} {
        append deck "${rule}/PROP/SPR_BEAM/16\nROPS_Follower_Damped_3Axis\n"
        append deck "#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2\n"
        append deck "        1.000000E-04        1.000000E-03\n"
        foreach idx {1 2 3} {
            append deck "#                 K$idx                  C$idx                  A$idx                  B$idx                  D$idx\n"
            append deck "              0.0100              0.0300\n"
            append deck "# fct_ID1$idx        H$idx  fct_ID2$idx  fct_ID3$idx  fct_ID4$idx                     DeltaMin$idx           DeltaMax$idx\n\n"
            append deck "#                 F$idx                  E$idx             Ascale$idx             Hscale$idx\n\n"
        }
        foreach idx {4 5 6} {
            append deck "#                 K$idx                  C$idx                  A$idx                  B$idx                  D$idx\n\n"
            append deck "# fct_ID1$idx        H$idx  fct_ID2$idx  fct_ID3$idx  fct_ID4$idx                     DeltaMin$idx           DeltaMax$idx\n\n"
            append deck "#                 F$idx                  E$idx             Ascale$idx             Hscale$idx\n\n"
        }
    }
    append deck "${rule}/END\n"
    return $deck
}

proc ::ROPSFOPSMatGen::import_now {} {
    variable mode
    set is_fops [expr {$mode eq "FOPS"}]
    set tmp [file join [expr {[info exists ::env(TEMP)] ? $::env(TEMP) : "/tmp"}] "rops_fops_mat_lib.rad"]
    set fh [open $tmp w]
    puts -nonewline $fh [build_deck $is_fops]
    close $fh
    *createstringarray 1 " "
    *feinputwithdata2 {#radioss\radiossblk} $tmp 0 0 0 0 1 1 0 1 0
    tk_messageBox -title "ROPS/FOPS Material Import" -icon info -message "Imported $mode library from $tmp"
}

proc ::ROPSFOPSMatGen::show_gui {} {
    if {[winfo exists .rf_matgen]} { destroy .rf_matgen }
    toplevel .rf_matgen
    wm title .rf_matgen "ROPS / FOPS Mat & Prop Library (kg-mm-ms)"
    radiobutton .rf_matgen.r1 -text "FOPS Dynamic (strain-rate c ON)" -variable ::ROPSFOPSMatGen::mode -value "FOPS"
    radiobutton .rf_matgen.r2 -text "ROPS Quasi-static (strain-rate c = 0.0)" -variable ::ROPSFOPSMatGen::mode -value "ROPS"
    checkbutton .rf_matgen.c1 -text "Add QEPH Shell Props (t2..t12, Ismstr=4)" -variable ::ROPSFOPSMatGen::add_shells
    checkbutton .rf_matgen.c2 -text "Add /SKEW/FIX/909 + Seam-Weld SPR_BEAM" -variable ::ROPSFOPSMatGen::add_weld_spr
    checkbutton .rf_matgen.c3 -text "Add ROPS 3-Axis Damped Follower SPR_BEAM" -variable ::ROPSFOPSMatGen::add_follower_spr
    button .rf_matgen.go -text "Import into Active HyperMesh Session" -command ::ROPSFOPSMatGen::import_now
    pack .rf_matgen.r1 .rf_matgen.r2 .rf_matgen.c1 .rf_matgen.c2 .rf_matgen.c3 .rf_matgen.go -anchor w -padx 12 -pady 4
}

::ROPSFOPSMatGen::show_gui
