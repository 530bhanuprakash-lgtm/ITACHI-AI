$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "Starting ITACHI Core IPC on http://127.0.0.1:47821 ..."
Start-Process -FilePath "$Root\.venv\Scripts\python.exe" `
  -ArgumentList "-m uvicorn core.server:app --host 127.0.0.1 --port 47821" `
  -WorkingDirectory $Root

Start-Sleep -Seconds 1
if (Test-Path "$Root\.itachi_token") {
  $tok = (Get-Content "$Root\.itachi_token" -Raw).Trim()
  Write-Host "IPC Token file ready at $Root\.itachi_token (length: $($tok.Length))"
}

Write-Host "Starting ITACHI Desktop UI preview on http://127.0.0.1:1420 ..."
Start-Process -FilePath "npm.cmd" `
  -ArgumentList "run dev" `
  -WorkingDirectory "$Root\desktop"
