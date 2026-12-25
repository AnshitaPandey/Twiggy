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
| 7 Genie agent | Code written; not yet run with a live model |
| 8 to 11 Web app, evals, deployment, bonus | Not started |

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

## Additions backlog (not implemented)
| Addition | Why | Proposed change |
|---|---|---|
| Restaurant name search | Users ask for a restaurant by name; closed or unsafe-only ones do not appear in search | Optional `name` input on `search_restaurants` |
| Price sorting | Search returns five dishes per restaurant ranked by rating, so "most expensive" or "cheapest" is not guaranteed | Optional `sort_by` input |
| Diet tightening for one request | "I'm vegetarian today" on a non-veg profile filters searches but is not enforced on add to cart | Optional `diet` input that can only tighten |
| Saved chat history | Conversations are held in memory and lost on restart | `chat_sessions` and `chat_messages` tables |
| Word-by-word streaming | Tool steps stream live, but each reply arrives whole | Stream model tokens in Phase 8 |
| Shared quota counter | The usage file is per machine | Store counts in the database at deployment |

## Phase 7 notes
- Providers are tried in the order Gemini, Groq, Cohere, with per-minute, daily and monthly caps in code.
- The model is never given `place_order`; code calls it after a clear yes, and needs a second yes above ₹2,000.
- Allergies and spending limits named in chat are detected by simple patterns and then enforced in code. Unusual phrasing relies on the model.
- Cohere trial keys are not permitted for production or commercial use.