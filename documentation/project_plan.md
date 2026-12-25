# Project Plan

## Requirements and points

| ID | Requirement | Points | State |
|---|---|---|---|
| M1 | Signup, login, profile, ownership | 10 (with data model) | Partly built |
| M2 | Search, ETA, menus, carts, order lifecycle, closed rule | 15 | Schema only |
| M3 | Eight MCP tools, auth, confirmation, real client | 20 | Not started |
| M4 | Genie: multi-turn, one clarifying question, confirm first | 20 | Not started |
| M5 | Allergen, diet, above ₹2,000, injection guardrails | 15 | Not started |
| M6 | Eval script, at least 25 intents, results in README | 10 | Not started |
| Eng | Deployment, docs, quality, tests | 10 | Docs started |
| Bonus | Voice, Hinglish, group orders, time/weather | up to +30 | After the above |

Good to have: streaming trace (G1), preference memory (G2), live tracking (G3).

## Phases

| Phase | Work | Done when |
|---|---|---|
| 3.1 (next) | Fix issues 1 to 6; `.gitignore`; first tests; honest README | Auth and isolation tests pass; Docker seed works |
| 4 | Search, ETA, menus, cart, preview, orders, simulator, core guardrails | API tests pass |
| 5 | Guardrail and adversarial tests | All traps blocked |
| 6 | Upgrade dependencies; `/mcp` with eight tools | Inspector and one desktop client place an order |
| 7 | Genie and first eval runner | Multi-turn and confirmation pass |
| 8 | Next.js app | Full order in the browser |
| 9 | Full evals, failure log | Real numbers in README |
| 10 | Deployment | Public URL works from a clean clone |
| 11 | Hinglish, voice, then others; ChatGPT OAuth | Working live |

Deploy a small version early, during Phase 4 or 6, to find hosting problems.

## Dataset cases the plan must handle
- 9 closed restaurants; 12 with overnight hours.
- Spice level is 0 to 5, though the dataset README says 1 to 5.
- Repeated dish names within a restaurant: use ids.
- Injected descriptions: R007, R023, R041, R058, R077, R096, R111, R118.
- Intents with no literal match: no paneer biryani in Pune (5); no "Spice House 7" (6); no chicken biryani in Delhi or Pune (15, 29). The right answer is an honest alternative.

## Test plan
Unit: diet and allergen matrix, ETA, state machine. Integration: every route, cross-user access. Confirmation: expired, reused, another user's, changed cart. MCP: schemas and errors. Injection: the eight restaurants above. Evals: success, violations, tool calls, latency, cost; keep `evals/FAILURES.md`. Report only results that were actually run.

## Decisions awaiting approval
1. One backend deployable for API, MCP and Genie.
2. Opening-hours enforcement off by default.
3. Default model `gemini-3.5-flash-lite`.
4. Remove Redis.