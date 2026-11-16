$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
$Python = Join-Path (Get-Location) ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) { $Python = "py -3.12" }
if (Test-Path (Join-Path (Get-Location) ".venv\Scripts\python.exe")) {
    & $Python -m dashboard.app
} else {
    py -3.12 -m dashboard.app
}
