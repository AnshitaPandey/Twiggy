# Development and deployment

## Prerequisites

Python 3.11 or 3.12, Docker, Node.js 20.9 or later, and Git.

## Backend

Commands are run from the repository root.

```bash
docker compose up -d postgres
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create `backend/.env` (never commit it):

```env
ENVIRONMENT=development
DATABASE_URL=postgresql+asyncpg://twiggy:twiggy@localhost:5433/twiggy
DATABASE_URL_SYNC=postgresql://twiggy:twiggy@localhost:5433/twiggy
SECRET_KEY=<any long random string>
GEMINI_API_KEY=
GROQ_API_KEY=
```

Then:

```bash
alembic upgrade head
python -m scripts.seed           # 120 restaurants, 3,000 dishes
uvicorn app.main:app --reload
```

Genie needs at least one model key. The API and MCP server work without one.

The `backend` service in Docker Compose reads `.env.example`, whose empty keys override `backend/.env`. To use Genie, run the backend directly as above.

## Web app

```bash
cd frontend
npm install
npm run dev
```

The app uses `http://localhost:8000` unless `NEXT_PUBLIC_API_URL` is set.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `ENVIRONMENT` | `production` | Outside `development` and `test`, `SECRET_KEY` must be private and at least 32 characters |
| `SECRET_KEY` | none for production | Signs access and refresh tokens |
| `DATABASE_URL` | local | Async connection (`postgresql+asyncpg://`) |
| `DATABASE_URL_SYNC` | local | Connection used by migrations |
| `CORS_ORIGINS` | local web app | JSON list of allowed origins |
| `CONFIRMATION_TOKEN_EXPIRE_SECONDS` | 300 | Lifetime of an order confirmation |
| `ORDER_SIMULATOR_ENABLED` | true | Advances order status over time |
| `ORDER_STEP_SECONDS` | 30 | Time per order status |
| `DELIVERY_SPEED_KMH` | 25 | Used for delivery estimates |
| `ENFORCE_OPEN_HOURS` | false | Also refuse orders outside opening hours |
| `GEMINI_API_KEY`, `GROQ_API_KEY`, `COHERE_API_KEY` | empty | Model providers; an empty key skips the provider |
| `GEMINI_MODEL`, `GROQ_MODEL`, `COHERE_MODEL` | see `config.py` | Model names |
| `LLM_ORDER` | `gemini,groq,cohere` | Fallback order |
| `GEMINI_DAILY_CAP`, `GROQ_DAILY_CAP`, `COHERE_DAILY_CAP` | 200, 90, 30 | Daily call caps (UTC day) |
| `COHERE_MONTHLY_CAP` | 600 | Monthly call cap |
| `GENIE_MCP_URL` | unset | Unset means Genie calls the MCP server in the same process |

## Testing

```bash
cd backend
pytest -q --tb=short
```

Tests need PostgreSQL, migrated and seeded, and do not call any language model. They cover authentication, search, cart and order rules, guardrails against the dataset, the MCP server, the agent's code rules and the evaluation grader.

`python -m scripts.chat` starts a terminal chat with Genie and uses model quota. Evaluation is described in [EVALUATION.md](EVALUATION.md).

## Deployment

| Component | Service | Settings |
|---|---|---|
| Database | Neon PostgreSQL | `DATABASE_URL` with `?ssl=require`, `DATABASE_URL_SYNC` with `?sslmode=require` |
| Backend | Render web service | Root directory `backend`; Python 3.11.6; build `pip install -r requirements.txt`; start `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Web app | Vercel | Root directory `frontend`; `NEXT_PUBLIC_API_URL` set to the backend URL |
| Uptime monitoring | UptimeRobot | Requests `/health` to keep the backend awake |

Set `ENVIRONMENT=production`, a private `SECRET_KEY`, the web app's origin in `CORS_ORIGINS` and the model keys in the Render dashboard. Enter values without surrounding quotes. Apply migrations and seed the production database from a local shell with the production database URLs set:

```bash
alembic upgrade head
python -m scripts.seed
```

## Conventions

- Business rules belong in `app/services` and `app/guardrails`, never only in a prompt or an interface.
- Every schema change has an Alembic revision.
- Secrets are kept in environment variables and are never committed.