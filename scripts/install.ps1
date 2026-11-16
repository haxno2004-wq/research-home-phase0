$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
Write-Host "Installing HAXNO AI Command Center..."
if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw "Python launcher 'py' not found. Install Python 3.11/3.12 64-bit and tick Add Python to PATH."
}
if (-not (Test-Path ".venv")) { py -3 -m venv .venv }
$python = Join-Path (Get-Location) ".venv\Scripts\python.exe"
& $python -m pip install --upgrade pip
& $python -m pip install -r requirements.txt
if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env" }
& $python -m core.init_db
Write-Host ""
Write-Host "Install complete. Edit .env to configure optional free-tier cloud AI."
Write-Host "Launch with .\scripts\start_dashboard.ps1"
