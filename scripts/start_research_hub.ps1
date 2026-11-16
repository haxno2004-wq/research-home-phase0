$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
$Python = Join-Path (Get-Location) ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) { $Python = "py" }
Write-Host "Starting HAXNO Research Hub on http://127.0.0.1:8001 ..."
& $Python -m uvicorn research_hub.app:app --host 127.0.0.1 --port 8001
