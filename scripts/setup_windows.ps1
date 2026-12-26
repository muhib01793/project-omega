# PROJECT Ω — Windows Setup Script (PowerShell)
$ErrorActionPreference = "Stop"

$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
Write-Host "Setting up PROJECT Ω in $Root" -ForegroundColor Cyan

# 1. Environment file
$EnvFile = Join-Path $Root ".env"
if (-not (Test-Path $EnvFile)) {
    Copy-Item (Join-Path $Root ".env.example") $EnvFile
    Write-Host "Created .env from .env.example — remember to set SECRET_KEY and provider keys." -ForegroundColor Yellow
}

# 2. Backend virtual environment
$BackendDir = Join-Path $Root "backend"
Push-Location $BackendDir
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
Pop-Location

# 3. Frontend dependencies (use npm.cmd to avoid PowerShell execution policy issues)
$FrontendDir = Join-Path $Root "frontend"
Push-Location $FrontendDir
npm.cmd install --no-audit --no-fund
Pop-Location

Write-Host "`nSetup complete!" -ForegroundColor Green
Write-Host "Next steps:"
Write-Host "  1. Start PostgreSQL (docker compose up -d postgres) OR set SQLite DATABASE_URL in .env"
Write-Host "  2. Run migrations: cd backend; .\.venv\Scripts\python.exe -m alembic upgrade head"
Write-Host "  3. Start API:      cd backend; .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"
Write-Host "  4. Start Web UI:   cd frontend; npm.cmd run dev"
