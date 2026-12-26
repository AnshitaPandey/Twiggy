# Development Guide

Shell: PowerShell, from the repo root.

## Prerequisites
Python 3.12 recommended (3.11.6 also passes the tests), Docker Desktop, Node 20.9+, Git.

## Backend
```powershell
docker compose up -d postgres
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --reload
```
Seed should report 120 restaurants and 3,000 dishes.

## Environment (`backend/.env`, never committed)
`ENVIRONMENT=development`, `DATABASE_URL` and `DATABASE_URL_SYNC` on port 5433, `SECRET_KEY`, and optionally `GEMINI_API_KEY`, `GROQ_API_KEY`, `COHERE_API_KEY`, `LLM_ORDER`. Restart after editing.

Docker Compose's backend reads `.env.example`, whose empty keys override `backend/.env`. Run Genie directly, not in that container.

## Web app
```powershell
cd frontend
npm install
npm run dev
```
Open http://localhost:3000 with the backend running.

## Tests and chat
```powershell
cd backend
pytest -q --tb=short     # needs Postgres, migrated and seeded; uses no LLM quota
python -m scripts.chat   # uses LLM quota
```

## Working rules
- Business rules go in `services/` and `guardrails/`.
- Schema changes need an Alembic revision.
- Update `implementation_status.md` after each change.
- To hand over to another assistant, share this folder and the code without `.env`.