# Project Plan

## Requirements

| ID | Requirement | Points | State |
|---|---|---|---|
| M1 | Auth, profile, ownership | 10 (with data model) | Built; refresh hardening open |
| M2 | Search, ETA, menus, carts, lifecycle, closed rule | 15 | Built |
| M3 | Eight MCP tools, auth, confirmation, real client | 20 | Built |
| M4 | Genie: multi-turn, clarify, confirm first | 20 | Built; verified with Gemini |
| M5 | Allergen, diet, ₹2,000, injection guardrails | 15 | Built |
| M6 | Eval script, 25+ intents, results in README | 10 | Not started |
| Eng | Deployment, docs, quality, tests | 10 | Docs and tests done; deployment not |
| Bonus | Voice, Hinglish, group orders, time and weather | up to +30 | Not started |

Good to have: G1 streaming trace (tool steps stream; replies arrive whole), G2 preference memory (not built), G3 live tracking (web app polls; no push).

## Phases

| Phase | Work | State |
|---|---|---|
| 0 to 6 | Design, setup, data, auth, commerce, guardrails, MCP | Done |
| 7 | Genie | Done |
| 8 | Web app | Integrating |
| 9 | Eval runner, full evals, failure log | Next |
| 10 | Deployment | Pending |
| 11 | Bonus, ChatGPT OAuth | Pending |

## Cases the evals must handle
- 9 closed restaurants; spice level runs 0 to 5.
- Injected descriptions: R007, R023, R041, R058, R077, R096, R111, R118.
- No paneer biryani in Pune; no "Spice House 7"; no chicken biryani in Delhi or Pune.
- One-restaurant carts limit variety: with dairy and peanut excluded, at most 5 different veg dishes from one Bengaluru restaurant.