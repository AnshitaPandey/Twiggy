# Twiggy + Genie

AI food ordering: a commerce backend, an MCP server, the Genie chat agent and a web app.


## Live demo
- Web app: https://twiggy-ecru.vercel.app
- Backend: https://twiggy-backend-xspo.onrender.com
- MCP server: `https://twiggy-backend-xspo.onrender.com/mcp` (bearer token from `POST /api/eval/token`)

## Bonus features
- **Hinglish:** understands requests like "300 ke andar kuch teekha, peanut nahi chahiye"; common Hinglish allergy, budget and yes/no phrases are also handled in code.
- **Voice:** speak your message and hear replies, using the browser's speech engine (Chrome or Edge).
- **Time and weather:** suggestions take the local time and weather into account.

Weather data from [MET Norway](https://api.met.no/), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Rain and temperature are summarised from the forecast.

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

First full run, 26 Dec 2026, commit `85d82ef`, using `python evals/run.py`.

| Measure | Result |
|---|---|
| Intents run | 40 of 40 |
| Task success | 35/40 (88%) |
| Intents with a constraint violation | 0 |
| Average tool calls | 2.6 |
| Average model calls | 3.1 |
| Latency per message (median / p95) | 7.8 s / 20.4 s |
| Tokens (input / output) | 211,339 / 4,087 |
| Cost at paid list prices | $0.0736 ($0.00184 per intent) |
| Models used | Gemini (125 calls), Groq (1 call) |

The code has changed since this run. A later full run on newer code, which I believe was served mostly by fallback models, scored 25/40. Details: [evals/RESULTS.md](evals/RESULTS.md) and [evals/FAILURES.md](evals/FAILURES.md).

