$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
if (Test-Path ".venv\Scripts\python.exe") {
    & ".venv\Scripts\python.exe" -m pytest -q
} else {
    py -3.12 -m pytest -q
}
