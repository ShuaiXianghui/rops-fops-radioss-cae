<#
.SYNOPSIS
    Starter-Gated Altair Radioss Batch Runner for ROPS & FOPS Simulation Suites
.DESCRIPTION
    1. Auto-detects Altair Radioss 2022-2026.1 radioss.bat if -RadiossBat is omitted.
    2. Runs Starter-only check + Python radioss_audit.py gate on every *_0000.rad deck.
    3. Launches multi-core Engine (-np 8 default) only after Starter passes 0 ERROR(S).
    4. Runs post-solve radioss_audit.py diagnostics on all generated .out logs.
.EXAMPLE
    .\run_batch.ps1 -SimDir .\sim_setup -StarterOnly
    .\run_batch.ps1 -SimDir .\sim_setup -Np 8
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$SimDir,
    [string]$RadiossBat = "",
    [int]$Np = 8,
    [switch]$StarterOnly
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$AuditPy = Join-Path $ScriptDir "radioss_audit.py"

if (-not $RadiossBat) {
    $Candidates = @(
        "C:\Program Files\Altair\2026.1\hwsolvers\scripts\radioss.bat",
        "D:\Program Files\Altair\2026.1\hwsolvers\scripts\radioss.bat",
        "C:\Program Files\Altair\2025.1\hwsolvers\scripts\radioss.bat",
        "D:\Program Files\Altair\2025.1\hwsolvers\scripts\radioss.bat",
        "C:\Program Files\Altair\2024.1\hwsolvers\scripts\radioss.bat",
        "C:\Program Files\Altair\2022.3\hwsolvers\scripts\radioss.bat"
    )
    foreach ($c in $Candidates) {
        if (Test-Path $c) { $RadiossBat = $c; break }
    }
}

if (-not $RadiossBat -or -not (Test-Path $RadiossBat)) {
    Write-Error "Radioss launcher not found. Specify -RadiossBat explicitly."
    exit 1
}

$AbsSimDir = (Resolve-Path $SimDir).Path
$Starters = Get-ChildItem -Path $AbsSimDir -Recurse -Filter "*_0000.rad" | Sort-Object FullName
if ($Starters.Count -eq 0) {
    Write-Error "No *_0000.rad files found under $AbsSimDir"
    exit 1
}

foreach ($rad in $Starters) {
    $caseDir = $rad.DirectoryName
    $radName = $rad.Name
    Write-Host "`n============================================================" -ForegroundColor Cyan
    Write-Host ">>> Job: $radName  ($caseDir)" -ForegroundColor Cyan
    Write-Host "============================================================" -ForegroundColor Cyan

    Push-Location $caseDir
    try {
        python $AuditPy --model-dir $caseDir
        if ($LASTEXITCODE -ne 0) { throw "Pre-solve static deck audit failed for $radName" }

        & $RadiossBat $radName -starter
        $starterOut = Join-Path $caseDir ($rad.BaseName + ".out")
        python $AuditPy --check-out $starterOut
        if ($LASTEXITCODE -ne 0) { throw "Starter check failed for $radName" }

        if ($StarterOnly) {
            Write-Host "[OK] Starter-only gate passed for $radName" -ForegroundColor Green
            continue
        }

        & $RadiossBat $radName -np $Np -engine
        python $AuditPy --check-out $caseDir
    } finally {
        Pop-Location
    }
}

Write-Host "`nAll requested Radioss batch jobs finished." -ForegroundColor Green
