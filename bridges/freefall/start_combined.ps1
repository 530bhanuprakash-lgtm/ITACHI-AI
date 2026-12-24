param(
    [string]$Url = "ws://127.0.0.1:8765/v1/session",
    [ValidateSet("dry-run", "background", "drive", "guide")]
    [string]$Mode = "dry-run",
    [ValidateSet("", "sharingan", "original")]
    [string]$Eye = "",
    [string]$Send = ""
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$BridgePy = Join-Path $PSScriptRoot "bridge.py"

$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    $PythonExe = "python"
}

$SpatialArgs = @($BridgePy, "--url", $Url, "--mode", $Mode)
if ($Eye -ne "") {
    $SpatialArgs += @("--eye", $Eye)
}
if ($Send -ne "") {
    $SpatialArgs += @("--send", $Send)
}

Write-Host "ITACHI + Freefall Bridge (non-invasive)" -ForegroundColor Cyan
Write-Host "  Freefall endpoint : $Url"
Write-Host "  Mode              : $Mode"
Write-Host "  ITACHI pipe       : \\.\pipe\ItachiSpatial-control"
Write-Host "  Python            : $PythonExe"
Write-Host ""
Write-Host "Make sure ITACHI Spatial and Freefall brain are running." -ForegroundColor DarkGray
Write-Host "Press Ctrl+C to stop the bridge." -ForegroundColor DarkGray
Write-Host ""

& $PythonExe @SpatialArgs
