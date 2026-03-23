$ErrorActionPreference = "Stop"

param(
    [switch]$Ocr,
    [switch]$Force,
    [string]$Python = "py -3.11"
)

function Write-Log {
    param([string]$Message)
    Write-Host "[bootstrap] $Message"
}

function Invoke-PythonCommand {
    param([string[]]$Args)
    $command = "$Python " + ($Args -join " ")
    Invoke-Expression $command
}

Set-Location (Join-Path $PSScriptRoot "..")

if ($Force -and (Test-Path ".venv")) {
    Write-Log "Removing existing .venv."
    Remove-Item -Recurse -Force ".venv"
}

if (-not (Test-Path ".venv")) {
    Write-Log "Creating virtual environment with $Python."
    Invoke-PythonCommand @("-m", "venv", ".venv")
}

$venvPython = ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    throw ".venv\Scripts\python.exe not found."
}

Write-Log "Upgrading pip toolchain."
& $venvPython -m pip install -U pip setuptools wheel

if ($Ocr) {
    Write-Log "Installing project with OCR extras."
    & $venvPython -m pip install -e ".[ocr]"
    Write-Log "Windows OCR also needs Poppler on PATH for scanned PDFs."
} else {
    Write-Log "Installing project."
    & $venvPython -m pip install -e .
}

if (-not (Test-Path ".env")) {
    Write-Log "Creating .env from .env.example."
    Copy-Item ".env.example" ".env"
}

Write-Log "Running basic CLI doctor check."
& ".venv\Scripts\local-doc-qa.exe" doctor

Write-Host ""
Write-Host "Bootstrap complete."
Write-Host ""
Write-Host "Next steps:"
Write-Host "  1. powershell -ExecutionPolicy Bypass -File scripts/setup-models.ps1"
Write-Host "  2. powershell -ExecutionPolicy Bypass -File scripts/run-ui.ps1"
Write-Host "  3. Open http://127.0.0.1:8000"
