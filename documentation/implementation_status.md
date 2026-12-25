# Implementation Status

Updated 26 Dec 2026.

## Summary

| Phase | State |
|---|---|
| 0 Architecture | Done |
| 1 to 3 Setup, database, auth | Built; hardening items open below |
| 4 Commerce API and guardrails | Built |
| 5 Guardrail and adversarial tests | Built |
| 6 MCP server | Done |
| 7 to 11 Genie, web app, evals, deployment, bonus | Not started |

## Verification
- 165 tests pass on PostgreSQL 16; migration and seed work (120 restaurants, 3,000 dishes).
- MCP was checked with the Inspector CLI and the Python SDK client. Claude Desktop (through `mcp-remote`) previewed an order, waited for "yes" and placed it.
- Docker and deployment are untested.

## Open issues

| Area | Issue | Fix |
|---|---|---|
| Deployment | Dockerfile runs `--reload`, omits the dataset and does not run migrations | Production command; include the dataset; run `alembic upgrade head` |
| Config | `.env.example` sets `gemini-2.0-flash`, overriding the code default | Update or remove the line |
| Auth | Refresh token is a query parameter | Send it in the body |
| Auth | No refresh rotation, revocation or logout | `refresh_tokens` table |
| Auth | No rate limiting | Add to auth and eval routes |
| Cleanup | Redis is configured but unused | Remove it |

## Carry into Genie (Phase 7)
- Pass allergies mentioned in chat as `exclude_allergens` on every call that accepts it. They are not saved, and `place_order` rechecks only the profile.
- Pass a stated spending limit as `max_total`. The profile budget only warns.
- Above ₹2,000, call `place_order` with `confirm_high_value=true` only after the user separately says yes. The server cannot prove that they did.