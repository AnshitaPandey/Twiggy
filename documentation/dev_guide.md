# Development Guide

These commands are derived from the repository files and have not been run during this review. Shell: PowerShell, from the repo root.

## Prerequisites
Python 3.12, Docker Desktop, Git.

## Local setup
```powershell
docker compose up -d postgres
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item ..\.env.example .env   # skip if backend\.env already exists
alembic upgrade head             # must run before seeding
python -m scripts.seed           # expect 120 restaurants, 3000 dishes
uvicorn app.main:app --reload
```
`backend/.env` must point at port 5433 (the host port in Compose). Settings are read from the directory you run in.

## Check it
```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod -Method Post http://localhost:8000/api/eval/token -ContentType application/json -Body '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```
API docs: http://localhost:8000/docs

## Known limits
- Seeding inside the backend container crashes (issue 6). Seed from your machine.
- If `alembic upgrade` says a table already exists, the seed ran first. On a throwaway database only, `docker compose down -v` deletes all data so you can start again.
- There are no tests yet.

## Working rules
- Business rules go in `services/` and `guardrails/`, never in routes, tools or prompts.
- Every schema change needs an Alembic revision.
- Never commit `.env`.
- Update IMPLEMENTATION_STATUS.md after each change.

## Handing over to another AI assistant
Give it PROJECT_PLAN.md, IMPLEMENTATION_STATUS.md, ARCHITECTURE.md, LLD.md and the current code (without `.env`).