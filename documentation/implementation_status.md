# Implementation Status

Updated 26 Dec 2026, commit `8180701`.

## Summary

| Phase | State |
|---|---|
| 0 to 6 Design to MCP server | Done |
| 7 Genie agent | Done; verified live with Gemini |
| 8 Web app | Integrating; first run crashed, fix below, not yet re-verified |
| 9 to 11 Evals, deployment, bonus | Not started |

## Verification
- 197 backend tests passed on the developer's machine.
- MCP checked with Inspector, the Python SDK client and Claude Desktop.
- Genie with Gemini: search, quantity change, spending limit, allergy carried across turns, two-step high-value confirmation.
- Groq and Cohere have not been run live. Docker and deployment are untested.
- The web app was compiled, but has no automated tests.

## Phase 8 crash
`destroy is not a function`: an effect returned the value of `scrollIntoView`, which newer browsers make a Promise. Fixed in `frontend/app/page.tsx` by using a braced effect body.

## Open issues

| Area | Issue | Fix |
|---|---|---|
| Deployment | Dockerfile runs `--reload`, omits the dataset, runs no migrations | Production command and startup step |
| Config | Compose reads `.env.example` | Point it at a private env file |
| Auth | Refresh token is a query parameter; no rotation or logout | Send in body; store tokens |
| Auth | No rate limit on auth and eval routes | Add limits |
| MCP | Tools carry no destructive or read-only hints | Add tool annotations |
| Genie | History lost on restart; replies arrive whole | Chat tables; token streaming |
| Genie | Dessert request took four model calls | Trim to save quota |
| Genie | "Vegetarian today" on a non-veg profile filters search only | Session diet that can only tighten |
| Web | No profile editing; polling instead of push | Later |
| Cleanup | Redis configured but unused | Remove |

## Notes
- Cohere trial keys are not permitted for production or commercial use.
- Chat allergies and limits are detected by patterns; unusual phrasing relies on the model.