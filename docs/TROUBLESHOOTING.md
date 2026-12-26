# Troubleshooting — PROJECT Ω

| Symptom | Cause & Fix |
| --- | --- |
| `npm.ps1 cannot be loaded because running scripts is disabled` | Windows PowerShell execution policy blocks `.ps1` shims. Use `npm.cmd` and `npx.cmd`. |
| `py -0p` reports no installed Pythons | Use `python` directly (`python -m venv .venv`). |
| Chat returns HTTP `503` ("No AI model provider is configured") | Configure `LLM_PROVIDER` (`gemini`, `openai`, or `ollama`) plus API key in `.env`, or set `ALLOW_DEMO_PROVIDER=true` for offline RAG testing. |
| `alembic upgrade head` fails with connection refused on port `5432` | Start PostgreSQL via `docker compose up -d postgres`, or switch `DATABASE_URL` in `.env` to `sqlite:///./data/project_omega.db`. |
| Port `8000` or `3000` already in use | Find PID with `Get-NetTCPConnection -LocalPort 8000` or launch with `--port 8001` / `npx.cmd next dev -p 3001` and update `NEXT_PUBLIC_API_URL` + `CORS_ORIGINS`. |
| `CORS` error in browser | Ensure `CORS_ORIGINS` in `.env` includes the exact frontend origin (e.g., `http://localhost:3000`). |
| `CSRF validation failed` (403) | Cookie-authenticated mutating requests require `X-CSRF-Token` matching the `omega_csrf` cookie (handled automatically by `frontend/src/lib/api.ts`). |
| Perception Lab says `validated_metadata_only` | Vision analysis requires `LLM_PROVIDER=gemini` with `GEMINI_API_KEY` or `openai` with `OPENAI_API_KEY`. |
| Frontend changes not reflected | Clear `frontend/.next` and restart `npm.cmd run dev`. |
