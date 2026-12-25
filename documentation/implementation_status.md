# Implementation Status

## Update, 26 Dec 2026
Phases 4, 5 and the Phase 6 MCP server are built. 165 tests pass on local PostgreSQL 16. MCP was checked with the Inspector CLI and the Python SDK client, not yet with a desktop client. Docker and deployment are untested. The review below describes commit `61eddb3` and is out of date.


Reviewed: commit `61eddb3`, 25 Dec 2026.
Method: read the source; all Python compiles; two bugs reproduced with small standalone checks. **The app, migration, seed and endpoints were not run** (no packages or PostgreSQL in the review environment). "Built" means the code exists.

## Summary

| Phase | State |
|---|---|
| 0 Architecture | Done |
| 1 Project setup | Built; cleanup needed |
| 2 Database and seed | Built; Docker seeding is broken |
| 3 Auth and profile | Partly complete |
| 4 to 11 | Not started |

## What has been built, and how

**Setup.** Docker Compose with PostgreSQL 16 (host port 5433), Redis 7 (6380) and the backend (8000, hot reload). A Python 3.12 slim Dockerfile. Pinned requirements. Typed settings through pydantic-settings.

**Database.** Nine SQLAlchemy 2.0 typed models, covering cart, order and confirmation tables ahead of Phase 4. One Alembic revision whose tables match the models on review, run through an async `env.py`.

**Seed.** `scripts/seed.py` loads JSON, keeps dataset ids, batches dishes, skips a non-empty database, supports `--force` and `--verify-only`.

**Auth.** bcrypt hashing, HS256 access and refresh JWTs, a `get_current_user` dependency, signup, login, refresh, read and update profile, and the eval token endpoint at the required path `/api/eval/token`.

## Issues found

### Fix before Phase 4

| # | Severity | Issue | Effect | Fix |
|---|---|---|---|---|
| 1 | Critical | Allergens are stored unvalidated | `peanuts` will not match `peanut`; an allergic user could be served it | Normalise, and reject unknown values |
| 2 | Critical | Eval users always get Bengaluru coordinates (`services/auth.py`) | Chennai to Delhi users are about 290 to 1,740 km from their own city centre, so ETAs would be wrong | Use the city centroid; validate city |
| 3 | High | `PATCH /me` accepts explicit `null` | `diet: null` hits a database error; `allergens: null` can be saved as JSON null and break responses and safety checks | Reject nulls for these fields |
| 4 | High | Signup checks the email as typed but stores it lowercased | A duplicate with different capitals gives a 500 | Lowercase first; handle the unique error |
| 5 | High | The default `SECRET_KEY` is accepted, and Compose sets a public dev key | If deployed like that, anyone can forge tokens | Refuse to start in production with a default key |
| 6 | High | `seed.py` uses `parents[3]`, which does not exist for `/app/scripts/seed.py` | Seeding inside Docker raises `IndexError` (reproduced) | Build that candidate only if the depth exists |

### Fix during later phases

| # | Issue | Fix |
|---|---|---|
| 7 | Refresh token is a query parameter, so it can appear in logs | Send it in the body |
| 8 | No refresh rotation, revocation or logout | `refresh_tokens` table |
| 9 | No rate limiting | Add to auth and eval routes |
| 10 | `DEBUG` defaults to true and SQL is echoed | Default to false |
| 11 | `get_db` commits after `yield`. Newer FastAPI releases run that after the response is sent | Commit explicitly before upgrading, or an eval token could be used before its user is saved |
| 12 | Pinned `pydantic==2.10.3` conflicts with `mcp` v2, which needs 2.12+ | Upgrade pydantic and FastAPI together before Phase 6 |
| 13 | `GEMINI_MODEL=gemini-2.0-flash` is retired | Change the default |
| 14 | `seed.py` calls `create_all` | Remove; running it before Alembic makes the migration fail |
| 15 | Missing allergens default to an empty list in the seed | Reject the row |
| 16 | Dockerfile runs `--reload` and does not include the dataset | Production command; copy the dataset |

### Repository hygiene
- `.env`, `backend/.env` and `__pycache__` files are tracked. I checked the env values in both commits: the secret keys are placeholders and the Gemini key is empty or absent, so **no real secret was found**. Untrack them and add a `.gitignore` before adding a real key.
- `requirement.txt` duplicates `requirements.txt`. Delete it.
- Redis is configured but no code uses it.
- The current README describes guardrails, folders and documents that do not exist yet. A public reviewer could read that as a false claim.

## Still missing from Phases 1 to 3
- No tests at all, including the planned authorization tests.
- Address management is a single free-form JSON field.
- No `.gitignore`.

## Pending
Search and ETA, menus, cart, orders, simulator, guardrails, the eight MCP tools, confirmation logic, Genie, frontend, evals, deployment, bonus features.