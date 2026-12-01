<#
.SYNOPSIS
  Runs scripts/relay.py on a timer so the handoff keeps moving while nobody watches.

.DESCRIPTION
  Registers one per-user scheduled task ("HAXNO-AgentRelay") that calls the relay
  once every $Minutes. The relay does nothing when the board has no worker queued,
  and everything lives in .handoff/ (PAUSE, relay.log, state.json).

    .\scripts\relay_task.ps1 install     # create/replace the task
    .\scripts\relay_task.ps1 status      # is it registered, when does it run
    .\scripts\relay_task.ps1 run         # one cycle right now, in this console
    .\scripts\relay_task.ps1 uninstall   # remove the task

.PARAMETER Minutes
  Timer interval, 5 minutes or more (default 15).
#>
param(
    [Parameter(Position = 0)][ValidateSet("install", "uninstall", "status", "run")]
    [string]$Action = "status",
    [int]$Minutes = 15
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$task = "HAXNO-AgentRelay"
$relay = Join-Path $repo "scripts\relay.py"
$python = Join-Path $repo ".venv\Scripts\python.exe"
$pythonw = Join-Path $repo ".venv\Scripts\pythonw.exe"

if (-not (Test-Path $relay)) { throw "relay.py not found at $relay" }
if (-not (Test-Path $python)) { throw "venv python not found at $python (create .venv first)" }

switch ($Action) {
    "install" {
        if ($Minutes -lt 5) { throw "use at least 5 minutes" }
        # pythonw keeps the console window from flashing every cycle; the relay
        # logs to .handoff/relay.log instead of stdout.
        $exe = if (Test-Path $pythonw) { $pythonw } else { $python }
        $command = "`"$exe`" `"$relay`""
        schtasks.exe /create /tn $task /tr $command /sc minute /mo $Minutes /f | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "schtasks /create failed with $LASTEXITCODE" }
        Write-Host "registered $task every $Minutes min: $command"
        Write-Host "stop it any time with: .\scripts\relay_task.ps1 uninstall"
    }
    "uninstall" {
        schtasks.exe /delete /tn $task /f | Out-Null
        if ($LASTEXITCODE -ne 0) { Write-Host "$task was not registered" } else { Write-Host "removed $task" }
    }
    "status" {
        schtasks.exe /query /tn $task /fo list
        if ($LASTEXITCODE -ne 0) { Write-Host "$task is not registered" }
        & $python $relay status
    }
    "run" {
        & $python $relay --once
        exit $LASTEXITCODE
    }
}
