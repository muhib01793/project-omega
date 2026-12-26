# Windows Setup Guide — PROJECT Ω

## Prerequisites
- **Python 3.11 or 3.12** (`python --version` or `py --version`)
- **Node.js 20+** and npm (`node --version`, `npm.cmd --version`)
- **Docker Desktop** (recommended for PostgreSQL 16 + pgvector; optional if using SQLite locally)
- **Git** (optional)

> **PowerShell Tip:** If PowerShell displays `running scripts is disabled on this system` when running `npm`, invoke `npm.cmd` and `npx.cmd` instead (no execution policy change required).

## Option A — Automated Script (PowerShell)
```powershell
cd d:\PROJECT-OMEGA
powershell -ExecutionPolicy Bypass -File .\scripts\setup_windows.ps1
```

## Option B — Manual Step-by-Step

### 1. Environment Configuration
```powershell
cd d:\PROJECT-OMEGA
Copy-Item .env.example .env
```
Generate a strong `SECRET_KEY`:
```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```
Paste it into `.env`. For quick local testing **without** Docker or paid API keys, set:
```dotenv
DATABASE_URL=sqlite:///./data/project_omega.db
ALLOW_DEMO_PROVIDER=true
```
(For PostgreSQL + pgvector, keep the default `DATABASE_URL` and start Docker below.)

### 2. Start PostgreSQL + pgvector (Docker Option)
```powershell
docker compose up -d postgres
```

### 3. Backend (Terminal 1)
```powershell
cd d:\PROJECT-OMEGA\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
*(If `py` is installed and registered on your machine, `py -m venv .venv` also works.)*

### 4. Seed Synthetic Sample Data (Optional)
```powershell
cd d:\PROJECT-OMEGA
python scripts\seed_synthetic.py
```

### 5. Frontend (Terminal 2)
```powershell
cd d:\PROJECT-OMEGA\frontend
npm.cmd install
npm.cmd run dev
```

### 6. Verify URLs
- UI: http://localhost:3000
- API: http://localhost:8000
- OpenAPI Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/api/v1/health
