# =============================================================================
# start.ps1 — 八卦推演 One-click launcher for Windows (PowerShell)
# =============================================================================
# Usage (open PowerShell in this folder):
#   .\start.ps1           — start both backend + frontend
#   .\start.ps1 backend   — backend only
#   .\start.ps1 frontend  — frontend only
#   .\start.ps1 stop      — stop all running services
#   .\start.ps1 install   — install all dependencies only
#
# First-time only — allow this script to run:
#   Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
# =============================================================================

param(
    [string]$Mode = "all"
)

$ErrorActionPreference = "Stop"

$ScriptDir   = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir  = $ScriptDir
$FrontendDir = Join-Path $ScriptDir "frontend"
$VenvDir     = Join-Path $ScriptDir ".venv"
$EnvFile     = Join-Path $ScriptDir ".env"
$EnvExample  = Join-Path $ScriptDir ".env.example"
$UserdataDir = Join-Path $env:USERPROFILE ".bagua\userdata"

$BackendPort  = 8888
$FrontendPort = 5173

$PidDir          = Join-Path $env:TEMP "bagua_run"
New-Item -ItemType Directory -Path $PidDir -Force | Out-Null
$BackendPidFile  = Join-Path $PidDir "backend.pid"
$FrontendPidFile = Join-Path $PidDir "frontend.pid"
$BackendLog      = Join-Path $PidDir "backend.log"
$FrontendLog     = Join-Path $PidDir "frontend.log"
$BackendErrorLog = Join-Path $PidDir "backend.error.log"
$FrontendErrorLog= Join-Path $PidDir "frontend.error.log"
$LauncherLog     = Join-Path $PidDir "launcher.log"
$StopRequestFile = Join-Path $PidDir "stop.request"
$OriginalLocation = Get-Location
$BackendStarted = $false
$FrontendStarted = $false

# ─── Colours ──────────────────────────────────────────────────
function Write-Green  { param($msg) Write-Host "[✓] $msg" -ForegroundColor Green }
function Write-Yellow { param($msg) Write-Host "[!] $msg" -ForegroundColor Yellow }
function Write-Red    { param($msg) Write-Host "[✗] $msg" -ForegroundColor Red }
function Write-Cyan   { param($msg) Write-Host "[→] $msg" -ForegroundColor Cyan }

function Show-Banner {
    Write-Host ""
    Write-Host "  ╔══════════════════════════════════════════════╗" -ForegroundColor Cyan
    Write-Host "  ║          八 卦 推 演  BaGua System           ║" -ForegroundColor Cyan
    Write-Host "  ║  八字 · 六爻 · 奇门遁甲 · 风水 · 择日       ║" -ForegroundColor Cyan
    Write-Host "  ╚══════════════════════════════════════════════╝" -ForegroundColor Cyan
    Write-Host ""
}

# ─── Dependency checks ────────────────────────────────────────
function Get-PythonExe {
    foreach ($exe in @("python", "python3", "py")) {
        try {
            $ver = & $exe --version 2>&1
            if ($ver -match "Python (\d+\.\d+)") {
                $major, $minor = $Matches[1].Split(".")
                if ([int]$major -ge 3 -and [int]$minor -ge 10) {
                    Write-Cyan "Python $($Matches[1]) found ($exe)"
                    return $exe
                }
            }
        } catch {}
    }
    Write-Red "Python 3.10+ not found. Download from https://www.python.org/downloads/"
    Write-Yellow "Tip: tick 'Add Python to PATH' during install"
    throw "Python 3.10+ is required"
}

function Test-FrontendNodeVersion {
    param([string]$VersionText)
    # Match the installed Vite engine: ^20.19.0 || >=22.12.0.
    if ($VersionText -notmatch '^v?(\d+)\.(\d+)\.(\d+)$') { return $false }
    $nodeMajor = [int]$Matches[1]
    $nodeMinor = [int]$Matches[2]
    return (($nodeMajor -eq 20 -and $nodeMinor -ge 19) -or
            ($nodeMajor -eq 22 -and $nodeMinor -ge 12) -or $nodeMajor -gt 22)
}

function Assert-Node {
    try {
        $ver = node --version 2>&1
        if (-not (Test-FrontendNodeVersion ([string]$ver))) {
            throw "Vite requires Node.js 20.19+ (20.x) or 22.12+; found $ver"
        }
        Write-Cyan "Node $ver found"
    } catch {
        Write-Red "A compatible Node.js (20.19+ in 20.x or 22.12+) was not found. Download from https://nodejs.org/"
        throw
    }
}

function Get-NpmCmd {
    try {
        # Resolve npm before changing into frontend/.  This prevents an incomplete
        # project-local node_modules/npm from shadowing the npm bundled with Node.
        $command = Get-Command "npm.cmd" -CommandType Application -ErrorAction Stop |
            Where-Object { $_.Source -notlike "$FrontendDir\node_modules\*" } |
            Select-Object -First 1
        if ($null -eq $command) { throw "npm.cmd could not be resolved" }
        return $command.Source
    }
    catch {
        Write-Red "npm not found (should come with Node.js)"
        throw
    }
}

function Assert-Npm {
    $npmCmd = Get-NpmCmd
    & $npmCmd --version | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "npm version check failed" }
}

# ─── Install ─────────────────────────────────────────────────
function Install-Backend {
    $pyExe = Get-PythonExe
    Write-Cyan "Installing Python dependencies..."
    Set-Location $BackendDir
    $env:PYTHONUTF8 = "1"

    if (-not (Test-Path (Join-Path $VenvDir "Scripts\python.exe"))) {
        & $pyExe -m venv $VenvDir
        if ($LASTEXITCODE -ne 0) { throw "virtual environment creation failed" }
        Write-Green "Created project virtual environment at $VenvDir (account data is unchanged)"
    }

    $venvPython = Join-Path $VenvDir "Scripts\python.exe"
    & $venvPython -X utf8 -m pip install --upgrade pip -q
    if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed" }
    & $venvPython -X utf8 -m pip install -r requirements.txt -q
    if ($LASTEXITCODE -ne 0) { throw "backend dependency installation failed" }
    & $venvPython -X utf8 (Join-Path $ScriptDir "scripts\check_backend_dependencies.py")
    if ($LASTEXITCODE -ne 0) { throw "backend dependency verification failed" }
    & $venvPython -X utf8 -m pip check
    if ($LASTEXITCODE -ne 0) { throw "backend dependency constraints conflict" }
    Write-Green "Backend dependencies installed"
}

function Ensure-BackendDependencies {
    $venvPython = Join-Path $VenvDir "Scripts\python.exe"
    if (Test-Path -LiteralPath $venvPython) {
        & $venvPython -X utf8 (Join-Path $ScriptDir "scripts\check_backend_dependencies.py")
        if ($LASTEXITCODE -eq 0) {
            & $venvPython -X utf8 -m pip check
            if ($LASTEXITCODE -eq 0) { return }
        }
        Write-Yellow "Installed backend packages differ from the project requirements; synchronizing..."
    }
    Install-Backend
}

function Install-Frontend {
    Write-Cyan "Installing Node dependencies..."
    $npmCmd = Get-NpmCmd
    Set-Location $FrontendDir
    & $npmCmd ci --no-fund
    if ($LASTEXITCODE -ne 0) { throw "frontend dependency installation failed" }
    & node (Join-Path $ScriptDir "scripts\check_frontend_dependencies.cjs")
    if ($LASTEXITCODE -ne 0) { throw "frontend dependency verification failed" }
    Write-Green "Frontend dependencies installed"
}

function Ensure-FrontendDependencies {
    & node (Join-Path $ScriptDir "scripts\check_frontend_dependencies.cjs")
    if ($LASTEXITCODE -ne 0) {
        Write-Yellow "Installed frontend packages differ from package-lock.json; synchronizing..."
        Install-Frontend
    }
}

function Install-All {
    $null = Get-PythonExe
    Assert-Node
    Assert-Npm
    Install-Backend
    Install-Frontend
    Write-Green "All dependencies ready"
}

# ─── .env setup ──────────────────────────────────────────────
function Setup-Env {
    if (-not (Test-Path $EnvFile)) {
        if (Test-Path $EnvExample) {
            Copy-Item $EnvExample $EnvFile
            Write-Yellow ".env not found — created from .env.example"
            Write-Yellow "Configure the AI provider in $EnvFile or the server model settings; never share API keys in logs."
        }
    }
}

# ─── Wait for port ───────────────────────────────────────────
function Wait-ForPort {
    param([int]$Port, [string]$Label, [int]$Retries = 25)
    Write-Cyan "Waiting for $Label on :$Port ..."
    for ($i = 0; $i -lt $Retries; $i++) {
        try {
            $r = Invoke-WebRequest "http://localhost:$Port/health" -TimeoutSec 1 -UseBasicParsing -EA Stop
            Write-Green "$Label is up → http://localhost:$Port"
            return $true
        } catch {
            try {
                $tcp = New-Object System.Net.Sockets.TcpClient
                $tcp.Connect("localhost", $Port)
                $tcp.Close()
                Write-Green "$Label is up → http://localhost:$Port"
                return $true
            } catch {}
        }
        Start-Sleep -Seconds 1
    }
    Write-Yellow "$Label did not respond in ${Retries}s — check logs"
    return $false
}

# ─── Kill by PID file ────────────────────────────────────────
function Save-ProcessRecord {
    param([System.Diagnostics.Process]$Process, [string]$PidFile)
    $Process.Id | Out-File -LiteralPath $PidFile -Encoding ascii
    [pscustomobject]@{
        pid = $Process.Id
        startTicks = $Process.StartTime.ToUniversalTime().Ticks.ToString()
        workspace = [System.IO.Path]::GetFullPath($ScriptDir)
    } | ConvertTo-Json -Compress | Set-Content -LiteralPath ($PidFile + ".owner.json") -Encoding UTF8
}

function Test-ProcessOwnership {
    param($Record, [int]$ProcessId, [string]$StartTicks, [string]$Workspace)
    if ($null -eq $Record) { return $false }
    return ([string]$Record.pid -eq [string]$ProcessId -and
            [string]$Record.startTicks -eq $StartTicks -and
            [string]$Record.workspace -eq [System.IO.Path]::GetFullPath($Workspace))
}

function Stop-ByPidFile {
    param([string]$PidFile, [string]$Label)
    if (Test-Path $PidFile) {
        $pid_ = Get-Content $PidFile -Raw
        $pid_ = $pid_.Trim()
        if ($pid_) {
            try {
                $targetProcess = Get-Process -Id ([int]$pid_) -ErrorAction SilentlyContinue
                if ($null -ne $targetProcess) {
                    $ownerFile = $PidFile + ".owner.json"
                    $record = if (Test-Path -LiteralPath $ownerFile) {
                        Get-Content -LiteralPath $ownerFile -Raw | ConvertFrom-Json
                    } else { $null }
                    if (-not (Test-ProcessOwnership $record $targetProcess.Id $targetProcess.StartTime.ToUniversalTime().Ticks.ToString() $ScriptDir)) {
                        Write-Yellow "Not stopping PID ${pid_}: project ownership/start time cannot be verified. Stop an older launcher from its original window."
                        return
                    }
                } else {
                    Remove-Item -LiteralPath $PidFile -Force
                    Remove-Item -LiteralPath ($PidFile + ".owner.json") -Force -ErrorAction SilentlyContinue
                    return
                }
                # The PID belongs to the small cmd wrapper that owns the real
                # Python/Node child. Kill the complete, tightly-scoped tree so a
                # detached child cannot keep the port and break the next launch.
                & "$env:SystemRoot\System32\taskkill.exe" /PID ([int]$pid_) /T /F 2>$null | Out-Null
                if ($LASTEXITCODE -eq 0) {
                    Write-Yellow "Stopped $Label process tree (PID $pid_)"
                } else {
                    Stop-Process -Id ([int]$pid_) -Force -ErrorAction SilentlyContinue
                    Write-Yellow "Stopped $Label wrapper (PID $pid_)"
                }
            } catch {}
        }
        Remove-Item -LiteralPath $PidFile -Force
        Remove-Item -LiteralPath ($PidFile + ".owner.json") -Force -ErrorAction SilentlyContinue
    }
}

function Show-LogTail {
    param([string]$Path, [string]$Label, [int]$Lines = 40)
    if (Test-Path -LiteralPath $Path) {
        Write-Host ""
        Write-Yellow "$Label (last $Lines lines):"
        Get-Content -LiteralPath $Path -Tail $Lines -ErrorAction SilentlyContinue |
            ForEach-Object { Write-Host $_ }
    }
}

function Test-ListeningPort {
    param([int]$Port)
    # Get-NetTCPConnection can return no rows in restricted/non-elevated shells
    # even while a service is healthy.  Probe the socket directly so monitoring
    # cannot falsely declare a running service dead and close the launcher.
    $tcp = New-Object System.Net.Sockets.TcpClient
    try {
        $pending = $tcp.BeginConnect("127.0.0.1", $Port, $null, $null)
        if (-not $pending.AsyncWaitHandle.WaitOne(1000)) { return $false }
        $tcp.EndConnect($pending)
        return $tcp.Connected
    } catch {
        return $false
    } finally {
        $tcp.Close()
    }
}

function Get-ListeningProcessIds {
    param([int]$Port)
    $pattern = '^\s*TCP\s+\S+:' + $Port + '\s+\S+\s+LISTENING\s+(\d+)\s*$'
    @(& "$env:SystemRoot\System32\netstat.exe" -ano -p TCP 2>$null) |
        ForEach-Object {
            if ($_ -match $pattern) { [int]$Matches[1] }
        } |
        Select-Object -Unique
}

function Assert-PortFree {
    param([int]$Port, [string]$Label)
    if (Test-ListeningPort $Port) {
        $listenerPid = Get-ListeningProcessIds $Port | Select-Object -First 1
        $owner = if ($listenerPid) { " by PID $listenerPid" } else { "" }
        Write-Red "$Label port $Port is already occupied$owner."
        Write-Yellow "Stop the old BaGua service first; refusing to connect this frontend to another user database."
        throw "$Label port $Port is already occupied"
    }
}

# Start-Process enumerates the complete environment block before launching a
# child process. Some Windows hosts (including IDE/agent shells) can legally
# inherit both `Path` and `PATH`; Start-Process treats those names as the same
# dictionary key and aborts with "Item has already been added". Launch through
# cmd.exe via ProcessStartInfo instead. This preserves the inherited environment,
# keeps the window hidden, redirects logs, and returns a process we can track.
function Start-HiddenLoggedProcess {
    param(
        [Parameter(Mandatory = $true)][string]$FilePath,
        [Parameter(Mandatory = $true)][string]$Arguments,
        [Parameter(Mandatory = $true)][string]$WorkingDirectory,
        [Parameter(Mandatory = $true)][string]$StandardOutputLog,
        [Parameter(Mandatory = $true)][string]$StandardErrorLog
    )

    $psi = [System.Diagnostics.ProcessStartInfo]::new()
    $psi.FileName = $env:ComSpec
    $psi.Arguments = '/d /s /c ""' + $FilePath + '" ' + $Arguments +
        ' 1>>"' + $StandardOutputLog + '" 2>>"' + $StandardErrorLog + '""'
    $psi.WorkingDirectory = $WorkingDirectory
    $psi.UseShellExecute = $true
    $psi.WindowStyle = [System.Diagnostics.ProcessWindowStyle]::Hidden

    $proc = [System.Diagnostics.Process]::Start($psi)
    if ($null -eq $proc) { throw "failed to start process: $FilePath" }
    return $proc
}

# ─── Start backend ───────────────────────────────────────────
function Start-Backend {
    Ensure-BackendDependencies
    $venvPython = Join-Path $VenvDir "Scripts\python.exe"
    if (-not (Test-Path $venvPython)) { throw "Virtual environment is missing: $VenvDir" }

    Stop-ByPidFile $BackendPidFile "old backend"
    Assert-PortFree $BackendPort "Backend"
    Remove-Item -LiteralPath $StopRequestFile -Force -ErrorAction SilentlyContinue
    Write-Cyan "Starting FastAPI backend on :$BackendPort ..."
    Set-Location $BackendDir
    New-Item -ItemType Directory -Path $UserdataDir -Force | Out-Null
    $env:BAGUA_USERDATA_DIR = $UserdataDir
    Clear-Content -LiteralPath $BackendLog -ErrorAction SilentlyContinue
    Clear-Content -LiteralPath $BackendErrorLog -ErrorAction SilentlyContinue

    $proc = Start-HiddenLoggedProcess `
        -FilePath $venvPython `
        -Arguments "-X utf8 -m uvicorn main:app --host 127.0.0.1 --port $BackendPort --log-level info" `
        -WorkingDirectory $BackendDir `
        -StandardOutputLog $BackendLog `
        -StandardErrorLog $BackendErrorLog

    Save-ProcessRecord $proc $BackendPidFile
    Write-Green "Backend PID: $($proc.Id)  |  Log: $BackendLog"
    if (-not (Wait-ForPort $BackendPort "Backend")) {
        Show-LogTail $BackendErrorLog "Backend error log"
        Stop-ByPidFile $BackendPidFile "failed backend"
        throw "Backend failed to listen on port $BackendPort"
    }
    $script:BackendStarted = $true
}

# ─── Start frontend ──────────────────────────────────────────
function Start-Frontend {
    Assert-Node
    Assert-Npm
    $npmCmd = Get-NpmCmd
    Ensure-FrontendDependencies
    Stop-ByPidFile $FrontendPidFile "old frontend"
    Assert-PortFree $FrontendPort "Frontend"
    Remove-Item -LiteralPath $StopRequestFile -Force -ErrorAction SilentlyContinue

    Write-Cyan "Starting Vite frontend on :$FrontendPort ..."
    Set-Location $FrontendDir
    Clear-Content -LiteralPath $FrontendLog -ErrorAction SilentlyContinue
    Clear-Content -LiteralPath $FrontendErrorLog -ErrorAction SilentlyContinue

    $proc = Start-HiddenLoggedProcess `
        -FilePath $npmCmd `
        -Arguments "run dev -- --host 127.0.0.1 --strictPort" `
        -WorkingDirectory $FrontendDir `
        -StandardOutputLog $FrontendLog `
        -StandardErrorLog $FrontendErrorLog

    Save-ProcessRecord $proc $FrontendPidFile
    Write-Green "Frontend PID: $($proc.Id)  |  Log: $FrontendLog"
    if (-not (Wait-ForPort $FrontendPort "Frontend")) {
        Show-LogTail $FrontendErrorLog "Frontend error log"
        Show-LogTail $FrontendLog "Frontend output log"
        Stop-ByPidFile $FrontendPidFile "failed frontend"
        throw "Frontend failed to listen on port $FrontendPort"
    }
    $script:FrontendStarted = $true
}

function Open-Frontend {
    try {
        $psi = [System.Diagnostics.ProcessStartInfo]::new()
        $psi.FileName = "http://localhost:$FrontendPort"
        $psi.UseShellExecute = $true
        $null = [System.Diagnostics.Process]::Start($psi)
    } catch {
        Write-Yellow "The browser could not be opened automatically. Open http://localhost:$FrontendPort manually."
    }
}

function Watch-Services {
    param([bool]$Backend, [bool]$Frontend)

    Write-Cyan "Monitoring services. Keep this window open; press Ctrl+C to detach."
    Write-Yellow "To stop services later, double-click stop.bat or run: start.bat stop"
    Write-Host ""

    while ($true) {
        if (Test-Path -LiteralPath $StopRequestFile) {
            Write-Yellow "A stop request was received. The launcher is closing normally."
            return
        }
        if ($Backend -and -not (Test-ListeningPort $BackendPort)) {
            Show-LogTail $BackendErrorLog "Backend error log"
            throw "Backend stopped unexpectedly"
        }
        if ($Frontend -and -not (Test-ListeningPort $FrontendPort)) {
            Show-LogTail $FrontendErrorLog "Frontend error log"
            Show-LogTail $FrontendLog "Frontend output log"
            throw "Frontend stopped unexpectedly"
        }
        Start-Sleep -Seconds 3
    }
}

# ─── Stop all ────────────────────────────────────────────────
function Stop-All {
    Write-Cyan "Stopping all bagua processes..."
    Set-Content -LiteralPath $StopRequestFile -Value (Get-Date -Format o) -Encoding ascii
    Stop-ByPidFile $BackendPidFile  "backend"
    Stop-ByPidFile $FrontendPidFile "frontend"
    # A port number is not process ownership. Never kill an unrelated service
    # that later reused these ports, or a recycled PID from an old record.
    foreach ($port in @($BackendPort, $FrontendPort)) {
        Get-ListeningProcessIds $port | ForEach-Object {
            $listenerPid = $_
            Write-Yellow "Port $port is still used by PID $listenerPid; it was not a verified project process. No unrelated process was stopped."
        }
    }
    Write-Green "Done"
}

# ─── Summary ─────────────────────────────────────────────────
function Show-Summary {
    Write-Host ""
    Write-Host "  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor White
    Write-Host "  Services Running" -ForegroundColor White
    Write-Host "  ● Backend API  →  http://localhost:$BackendPort"  -ForegroundColor Green
    Write-Host "  ● API Docs     →  http://localhost:$BackendPort/docs" -ForegroundColor Green
    Write-Host "  ● Frontend     →  http://localhost:$FrontendPort" -ForegroundColor Green
    Write-Host "  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor White
    Write-Host "  Press Ctrl+C or run: .\start.ps1 stop" -ForegroundColor Yellow
    Write-Host ""
    Write-Cyan "Backend log : $BackendLog"
    Write-Cyan "Frontend log: $FrontendLog"
    Write-Host ""
}

# ─── MAIN ─────────────────────────────────────────────────────
$ExitCode = 0
try {
    Show-Banner
    Add-Content -LiteralPath $LauncherLog -Encoding UTF8 `
        -Value "`r`n[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] start mode=$Mode root=$ScriptDir"

    switch ($Mode.ToLower()) {
        "install" {
            Install-All
        }
        "backend" {
            $null = Get-PythonExe
            Setup-Env
            Start-Backend
            Show-Summary
            Watch-Services -Backend $true -Frontend $false
        }
        "frontend" {
            Assert-Node; Assert-Npm
            Start-Frontend
            Show-Summary
            Open-Frontend
            Watch-Services -Backend $false -Frontend $true
        }
        "stop" {
            Stop-All
        }
        default {
            $null = Get-PythonExe
            Assert-Node; Assert-Npm
            Setup-Env

            Start-Backend
            Start-Frontend
            Show-Summary
            Write-Green "Both services are running. Opening browser..."
            Open-Frontend
            Watch-Services -Backend $true -Frontend $true
        }
    }
} catch {
    $ExitCode = 1
    $message = $_.Exception.Message
    if ($script:FrontendStarted) { Stop-ByPidFile $FrontendPidFile "frontend after launcher failure" }
    if ($script:BackendStarted) { Stop-ByPidFile $BackendPidFile "backend after launcher failure" }
    Write-Host ""
    Write-Red "Startup failed: $message"
    Write-Yellow "This window will remain open. Logs are stored in: $PidDir"
    Add-Content -LiteralPath $LauncherLog -Encoding UTF8 `
        -Value "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] ERROR $message`r`n$($_ | Out-String)"
} finally {
    Set-Location $OriginalLocation
}

if ($ExitCode -ne 0) { exit $ExitCode }
