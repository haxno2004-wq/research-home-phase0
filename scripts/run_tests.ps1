$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
if (Test-Path ".venv\Scripts\python.exe") {
    & ".venv\Scripts\python.exe" -m unittest discover -s tests -v
} else {
    py -3.12 -m unittest discover -s tests -v
}
