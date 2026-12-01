<#
.SYNOPSIS
  Keeps scripts/relay.py running so the handoff moves while nobody is watching.

.DESCRIPTION
  Installs a shortcut in the user's Startup folder that starts the relay as a
  windowless loop (one cycle every $Minutes), then starts that loop right now.
  The relay writes everything to .handoff/ (relay.log, state.json, PAUSE), so a
  running loop is invisible on screen and readable in a file.

  A Task Scheduler entry was tried first: it registers and reports success but
  stays "Queued" on this machine and never launches the action, so it was removed.
  A Startup entry runs in the user's own session and actually starts.

    .\scripts\relay_task.ps1 install     # startup shortcut + start the loop now
    .\scripts\relay_task.ps1 status      # shortcut, live pid, last log line, board
    .\scripts\relay_task.ps1 run         # one cycle in this console
    .\scripts\relay_task.ps1 uninstall   # stop the loop (by pid) + remove shortcut

.PARAMETER Minutes
  Minutes between cycles, 5 or more (default 15).
#>
param(
    [Parameter(Position = 0)][ValidateSet("install", "uninstall", "status", "run")]
    [string]$Action = "status",
    [int]$Minutes = 15
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$relay = Join-Path $repo "scripts\relay.py"
$python = Join-Path $repo ".venv\Scripts\python.exe"
$pythonw = Join-Path $repo ".venv\Scripts\pythonw.exe"
$stateDir = Join-Path $repo ".handoff"
$pidFile = Join-Path $stateDir "loop.pid"
$logFile = Join-Path $stateDir "relay.log"
$shortcut = Join-Path ([Environment]::GetFolderPath("Startup")) "HAXNO-AgentRelay.lnk"
$taskName = "HAXNO-AgentRelay"

if (-not (Test-Path $relay)) { throw "relay.py not found at $relay" }
if (-not (Test-Path $python)) { throw "venv python not found at $python (create .venv first)" }
$exe = if (Test-Path $pythonw) { $pythonw } else { $python }
$loopArgs = @("`"$relay`"", "--loop", "--interval", "$($Minutes * 60)")

function Get-LoopProcess {
    # Only ever return a process whose command line really is this relay.
    if (-not (Test-Path $pidFile)) { return $null }
    $recorded = (Get-Content $pidFile -ErrorAction SilentlyContinue | Select-Object -First 1)
    if (-not $recorded) { return $null }
    $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$recorded" -ErrorAction SilentlyContinue
    if ($null -eq $proc) { return $null }
    if ($proc.CommandLine -notmatch "relay\.py") { return $null }
    return $proc
}

switch ($Action) {
    "install" {
        if ($Minutes -lt 5) { throw "use at least 5 minutes" }
        New-Item -ItemType Directory -Force -Path $stateDir | Out-Null

        $shell = New-Object -ComObject WScript.Shell
        $lnk = $shell.CreateShortcut($shortcut)
        $lnk.TargetPath = $exe
        $lnk.Arguments = ($loopArgs -join " ")
        $lnk.WorkingDirectory = $repo
        $lnk.WindowStyle = 7
        $lnk.Description = "HAXNO agent relay - keeps the Freebuff/opencode handoff moving"
        $lnk.Save()
        Write-Host "startup shortcut: $shortcut"

        $running = Get-LoopProcess
        if ($running) {
            Write-Host "loop already running (pid $($running.ProcessId)); left alone"
        } else {
            $proc = Start-Process -FilePath $exe -ArgumentList $loopArgs -WorkingDirectory $repo -WindowStyle Hidden -PassThru
            Set-Content -Path $pidFile -Value $proc.Id -Encoding ascii
            Start-Sleep -Seconds 3
            $alive = Get-Process -Id $proc.Id -ErrorAction SilentlyContinue
            if ($alive) {
                Write-Host "loop started (pid $($proc.Id)), one cycle every $Minutes min"
            } else {
                Write-Host "loop exited immediately - check $logFile"
            }
        }
        if (Get-Command Unregister-ScheduledTask -ErrorAction SilentlyContinue) {
            Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
        }
        if (Test-Path $logFile) { Write-Host ("last log: " + (Get-Content $logFile -Tail 1)) }
    }
    "uninstall" {
        $proc = Get-LoopProcess
        if ($proc) {
            Stop-Process -Id $proc.ProcessId -Force
            Write-Host "stopped relay loop (pid $($proc.ProcessId))"
        } else {
            Write-Host "no relay loop running"
        }
        Remove-Item $pidFile -ErrorAction SilentlyContinue
        if (Test-Path $shortcut) { Remove-Item $shortcut -Force; Write-Host "removed startup shortcut" }
        if (Get-Command Unregister-ScheduledTask -ErrorAction SilentlyContinue) {
            Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
        }
    }
    "status" {
        Write-Host ("shortcut: " + $(if (Test-Path $shortcut) { $shortcut } else { "not installed" }))
        $proc = Get-LoopProcess
        if ($proc) {
            Write-Host ("loop:     running, pid $($proc.ProcessId) since $($proc.CreationDate)")
        } else {
            Write-Host "loop:     not running"
        }
        if (Test-Path $logFile) { Write-Host ("last log: " + (Get-Content $logFile -Tail 1)) }
        & $python $relay status
    }
    "run" {
        & $python $relay --once
        exit $LASTEXITCODE
    }
}
