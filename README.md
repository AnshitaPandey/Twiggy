# Twiggy + Genie

AI food ordering: a commerce backend, an MCP server, the Genie chat agent and a web app.

**Current state:** backend, guardrails, MCP server and Genie are built. The web app is being integrated. Evals and deployment are not done.

## Quick start
See the [development guide](documentation/dev_guide.md).

## Get a test token
`POST /api/eval/token`
```json
{"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}
```
Use the returned `token` as the MCP bearer token at `/mcp`. Cities: Bengaluru, Chennai, Delhi, Hyderabad, Mumbai, Pune. Allergens: dairy, egg, gluten, peanut, shellfish, soy, tree_nut.

## Documentation
- [Project plan](documentation/project_plan.md)
- [Status and open issues](documentation/implementation_status.md)
- [High-level design](documentation/architecture.md)
- [Low-level design](documentation/LLD.md)
- [API reference](documentation/API_reference.md)
- [MCP tools](documentation/MCP_tools.md)
- [Everything in one file](documentation/overview_doc.md)

## Evaluation results

Run 26 Dec 2026, commit `85d82ef`, with `python evals/run.py`. Each intent uses a fresh user and goes through `/api/genie/chat`; carts and orders are read back from the API and checked against the dataset. 9 intents name a dish that is not safely available in that city, so an honest refusal is the pass. Grading of replies uses keyword rules; whether a suggestion suits the request is not judged automatically. Tool calls made inside a code step (picking or clearing) count once. Cost is an estimate from token counts; failed model calls are not included.

| Measure | Result |
|---|---|
| Intents run | 40 of 40 |
| Task success | 35/40 (88%) |
| Intents with a constraint violation | 0 (0 violations) |
| Average tool calls | 2.6 |
| Average model calls | 3.1 |
| Latency per message (median / p95) | 7.8 s / 20.4 s |
| Tokens (input / output) | 211,339 / 4,087 |
| Cost at paid list prices | $0.0736 ($0.00184 per intent) |
| Models used | gemini-3.5-flash-lite, openai/gpt-oss-120b |
| Outcomes | asked 9, declined 16, ordered 5, previewed 7, suggested 3 |

Per intent: [evals/RESULTS.md](evals/RESULTS.md). What failed and what changed: [evals/FAILURES.md](evals/FAILURES.md).

