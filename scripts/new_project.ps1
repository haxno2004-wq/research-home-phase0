param(
    [Parameter(Mandatory = $true)]
    [string]$Id
)
# Scaffold a new monitored module from modules/_template.
# Usage:  .\scripts\new_project.ps1 -Id m6_newsletter
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$dest = Join-Path $root "modules\$Id"
if (Test-Path $dest) { throw "Module folder already exists: $dest" }

Copy-Item -Recurse (Join-Path $root "modules\_template") $dest
$manifestPath = Join-Path $dest "manifest.json"
$manifest = Get-Content $manifestPath -Raw | ConvertFrom-Json
$manifest.id = $Id
$manifest.name = $Id
$manifest.entrypoint = "modules.$Id.agent:run"
$manifest | ConvertTo-Json -Depth 5 | ForEach-Object {
    # UTF-8 WITHOUT BOM (PS5.1 'Set-Content -Encoding UTF8' adds a BOM that
    # breaks json.loads on the hub side).
    [System.IO.File]::WriteAllText($manifestPath, $_, (New-Object System.Text.UTF8Encoding($false)))
}

Write-Host "Created module '$Id' at $dest"
Write-Host "Next: edit modules\$Id\manifest.json (name/description/schedule) and"
Write-Host "      implement run() in modules\$Id\agent.py, then restart the dashboard."
