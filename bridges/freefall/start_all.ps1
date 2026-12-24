param(
    [string]$HostAddr = "127.0.0.1",
    [int]$Port = 8765,
    [string]$Provider = "fake:demo",
    [string]$Decider = "local",
    [ValidateSet("dry-run", "background", "drive", "guide")]
    [string]$Mode = "dry-run",
    [ValidateSet("", "sharingan", "original")]
    [string]$Eye = "",
    [string]$Send = "",
    [switch]$NoItachi,
    [switch]$Yes,
    [switch]$OpenSettings
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$FreefallExe = Join-Path $RepoRoot "vendor\freefall\.venv\Scripts\freefall.exe"
$FreefallPy = Join-Path $RepoRoot "vendor\freefall\.venv\Scripts\python.exe"
$BridgePy = Join-Path $PSScriptRoot "bridge.py"
$ConsentPy = Join-Path $PSScriptRoot "consent.py"
$WsUrl = "ws://${HostAddr}:${Port}/v1/session"

$SetupPs1 = Join-Path $PSScriptRoot "setup.ps1"
if (-not (Test-Path $FreefallExe)) {
    Write-Host "[setup] First run: setting up vendored Freefall environment..." -ForegroundColor Yellow
    & powershell -NoProfile -ExecutionPolicy Bypass -File $SetupPs1
    if ($LASTEXITCODE -ne 0) {
        throw "Freefall environment setup failed."
    }
}

$StartedProcs = @()

function Stop-Owned {
    foreach ($p in $StartedProcs) {
        if ($p -and -not $p.HasExited) {
            try { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue } catch {}
        }
    }
}

try {
    # 0. First-run permission consent gate (screen + keyboard/mouse for drive mode).
    $consentArgs = @($ConsentPy, "--provider", $Provider, "--mode", $Mode)
    if ($Yes) { $consentArgs += "--yes" }
    & $FreefallPy @consentArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Permission declined. Nothing was captured or executed."
    }

    if ($OpenSettings) {
        $settingsExe = Join-Path $RepoRoot "EXE\Portable\OpenSettings.exe"
        if (Test-Path $settingsExe) {
            Start-Process -FilePath $settingsExe
        }
    }

    # 1. Start ITACHI Spatial if not already running (optional).
    if (-not $NoItachi) {
        $existingItachi = Get-Process -Name "ItachiSpatial" -ErrorAction SilentlyContinue
        if (-not $existingItachi) {
            $candidates = @(
                (Join-Path $RepoRoot "EXE\Portable\ITACHI.exe"),
                (Join-Path $RepoRoot "EXE\Portable\app\ItachiSpatial.exe")
            )
            $itachiExe = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
            if ($itachiExe) {
                Write-Host "[1/3] Starting ITACHI: $itachiExe" -ForegroundColor Cyan
                $StartedProcs += Start-Process -FilePath $itachiExe -PassThru
                Start-Sleep -Seconds 2
            } else {
                Write-Host "[1/3] ITACHI executable not found in EXE\Portable — continuing in bridge-only mode." -ForegroundColor Yellow
            }
        } else {
            Write-Host "[1/3] ITACHI Spatial is already running." -ForegroundColor Green
        }
    } else {
        Write-Host "[1/3] Skipping ITACHI launch (-NoItachi)." -ForegroundColor DarkGray
    }

    # 2. Start vendored Freefall brain server (unmodified upstream freefall).
    Write-Host "[2/3] Starting vendored Freefall brain: $Provider (decider=$Decider) on $HostAddr`:$Port" -ForegroundColor Cyan
    $ffArgs = @("serve", "--host", $HostAddr, "--port", "$Port", "--provider", $Provider, "--decider", $Decider)
    $ffProc = Start-Process -FilePath $FreefallExe -ArgumentList $ffArgs -PassThru -NoNewWindow
    $StartedProcs += $ffProc

    # Wait until port is listening (up to 15s).
    $ready = $false
    for ($i = 0; $i -lt 30; $i++) {
        if ($ffProc.HasExited) {
            throw "Freefall brain exited early with code $($ffProc.ExitCode)."
        }
        try {
            $tcp = New-Object System.Net.Sockets.TcpClient
            $tcp.Connect($HostAddr, $Port)
            $tcp.Close()
            $ready = $true
            break
        } catch {
            Start-Sleep -Milliseconds 500
        }
    }
    if (-not $ready) {
        throw "Timed out waiting for Freefall brain at $HostAddr`:$Port"
    }

    # 3. Connect bridge -> ITACHI Spatial's own cursor & Oculus eye logo.
    Write-Host "[3/3] Starting Freefall <-> ITACHI Spatial bridge ($WsUrl, mode=$Mode)" -ForegroundColor Cyan
    Write-Host "      Press Ctrl+C to stop cleanly." -ForegroundColor DarkGray
    $bridgeArgs = @($BridgePy, "--url", $WsUrl, "--mode", $Mode, "--interactive")
    if ($Eye -ne "") { $bridgeArgs += @("--eye", $Eye) }
    if ($Send -ne "") { $bridgeArgs += @("--send", $Send) }

    & $FreefallPy @bridgeArgs
}
finally {
    Stop-Owned
}
