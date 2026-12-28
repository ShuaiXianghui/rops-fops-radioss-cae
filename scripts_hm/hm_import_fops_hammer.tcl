# ==============================================================================
# HyperMesh 2022 / 2025 / 2026.1 GUI Importer for ISO 3449 Level II 227 kg Hammer
# Invokes tools/gen_fops_hammer_hex.py at user-specified center & bottom height,
# then imports via native Radioss block reader ({#radioss\radiossblk}).
# ==============================================================================

namespace eval ::FOPSHammerImport {
    variable up_axis "Y"
    variable c1 0.0
    variable c2 0.0
    variable bottom 0.0
    variable gap 10.0
    variable mass 227.0
    variable energy 11600.0
}

proc ::FOPSHammerImport::run_import {} {
    variable up_axis; variable c1; variable c2; variable bottom; variable gap; variable mass; variable energy
    set script_dir [file dirname [info script]]
    set py_gen [file join $script_dir ".." "tools" "gen_fops_hammer_hex.py"]
    if {![file exists $py_gen]} {
        tk_messageBox -title "Error" -icon error -message "Cannot locate $py_gen"
        return
    }
    set out_rad [file join [expr {[info exists ::env(TEMP)] ? $::env(TEMP) : "/tmp"}] "fops_hammer_227kg_import.rad"]
    if {[catch {exec python $py_gen --center $c1 $c2 --bottom $bottom --up-axis $up_axis --gap $gap --mass $mass --energy $energy --out $out_rad} msg]} {
        tk_messageBox -title "Generator Error" -icon error -message $msg
        return
    }
    *createstringarray 1 " "
    *feinputwithdata2 {#radioss\radiossblk} $out_rad 0 0 0 0 1 1 0 1 0
    tk_messageBox -title "FOPS Hammer Imported" -icon info -message "Imported pure-Hex8 hammer (mass=${mass} kg, gap=${gap} mm)\n$msg"
}

proc ::FOPSHammerImport::show_gui {} {
    if {[winfo exists .fops_ham]} { destroy .fops_ham }
    toplevel .fops_ham
    wm title .fops_ham "Import ISO 3449 Level II Pure-Hex8 Hammer"
    foreach {lbl var} {
        "Up Axis (Y or Z):" ::FOPSHammerImport::up_axis
        "Center Coord 1 (mm):" ::FOPSHammerImport::c1
        "Center Coord 2 (mm):" ::FOPSHammerImport::c2
        "Underside Height (mm):" ::FOPSHammerImport::bottom
        "Clearance Gap (mm):" ::FOPSHammerImport::gap
        "Mass (kg):" ::FOPSHammerImport::mass
        "Energy (J):" ::FOPSHammerImport::energy
    } {
        set f [frame .fops_ham.f_[string map {: "" " " _ ( "" ) ""} $lbl]]
        label $f.l -text $lbl -width 24 -anchor w
        entry $f.e -textvariable $var -width 16
        pack $f.l $f.e -side left
        pack $f -padx 10 -pady 2 -anchor w
    }
    button .fops_ham.b -text "Generate & Import Pure-Hex8 Hammer" -command ::FOPSHammerImport::run_import
    pack .fops_ham.b -pady 8
}

::FOPSHammerImport::show_gui
