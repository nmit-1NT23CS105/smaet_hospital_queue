param()

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host 'Building frontend bundle...' -ForegroundColor Cyan
Push-Location (Join-Path $root 'frontend')
try {
  npm run build
}
finally {
  Pop-Location
}

Write-Host 'Starting FastAPI with integrated frontend on http://localhost:8000' -ForegroundColor Green
Push-Location (Join-Path $root 'backend')
try {
  python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
}
finally {
  Pop-Location
}