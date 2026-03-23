$ErrorActionPreference = "Stop"

param(
    [switch]$Ocr,
    [switch]$WithVlm,
    [switch]$Force,
    [string]$Python = "py -3.11"
)

$bootstrapArgs = @()
if ($Ocr) { $bootstrapArgs += "-Ocr" }
if ($Force) { $bootstrapArgs += "-Force" }
$bootstrapArgs += @("-Python", $Python)

& powershell -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "bootstrap-windows.ps1") @bootstrapArgs

$modelArgs = @()
if ($WithVlm) { $modelArgs += "-WithVlm" }

& powershell -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "setup-models.ps1") @modelArgs

Write-Host ""
Write-Host "Recommended setup complete."
Write-Host ""
Write-Host "Next steps:"
Write-Host "  1. powershell -ExecutionPolicy Bypass -File scripts/run-ui.ps1"
Write-Host "  2. Open http://127.0.0.1:8000"
Write-Host "  3. If port 8000 is busy, use: powershell -ExecutionPolicy Bypass -File scripts/run-ui.ps1 -Port 8765"
