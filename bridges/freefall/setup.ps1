param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$FreefallDir = Join-Path $RepoRoot "vendor\freefall"
$VenvDir = Join-Path $FreefallDir ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$FreefallExe = Join-Path $VenvDir "Scripts\freefall.exe"

if (-not (Test-Path $FreefallDir)) {
    throw "Vendored Freefall directory not found at $FreefallDir"
}

if ((Test-Path $FreefallExe) -and -not $Force) {
    Write-Host "[setup] Freefall environment is already installed at $VenvDir" -ForegroundColor Green
    exit 0
}

Write-Host "[setup] Installing vendored Freefall environment into $VenvDir ..." -ForegroundColor Cyan

if (Get-Command uv -ErrorAction SilentlyContinue) {
    if ($Force -or -not (Test-Path $VenvPython)) {
        & uv venv --python 3.12 $VenvDir
        if ($LASTEXITCODE -ne 0) { throw "uv venv failed with exit code $LASTEXITCODE" }
    }
    & uv pip install --python $VenvPython -e $FreefallDir
    if ($LASTEXITCODE -ne 0) { throw "uv pip install failed with exit code $LASTEXITCODE" }
} else {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3.12 -m venv $VenvDir
    } else {
        & python -m venv $VenvDir
    }
    if ($LASTEXITCODE -ne 0) { throw "python -m venv failed with exit code $LASTEXITCODE" }
    & $VenvPython -m pip install --upgrade pip
    & $VenvPython -m pip install -e $FreefallDir
    if ($LASTEXITCODE -ne 0) { throw "pip install failed with exit code $LASTEXITCODE" }
}

Write-Host "[setup] Freefall is ready: $FreefallExe" -ForegroundColor Green
