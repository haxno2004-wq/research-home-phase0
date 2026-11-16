$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
$python = Join-Path (Get-Location) ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Environment missing. Run .\scripts\install.ps1 first." }
& $python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
