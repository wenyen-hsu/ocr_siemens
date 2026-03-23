$ErrorActionPreference = "Stop"

param(
    [string]$HostName = "127.0.0.1",
    [int]$Port = 8000
)

Set-Location (Join-Path $PSScriptRoot "..")

$uvicorn = ".venv\Scripts\uvicorn.exe"
if (-not (Test-Path $uvicorn)) {
    throw ".venv not found. Run powershell -ExecutionPolicy Bypass -File scripts/setup-recommended.ps1 first."
}

& $uvicorn "local_doc_qa.webapp:app" "--host" $HostName "--port" $Port
