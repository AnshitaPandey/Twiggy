# Twiggy + Genie

A food ordering platform for six Indian cities: a commerce backend, a remote MCP server that exposes it to AI clients, and **Genie**, a chat agent with a web app. Orders are placed only after the user confirms a preview, and diet, allergen and spending rules are enforced in code.

## Live deployment

| Component | Address |
|---|---|
| Web app | https://twiggy-ecru.vercel.app |
| Backend API | https://twiggy-backend-xspo.onrender.com (health check: `/health`, interactive reference: `/docs`) |
| MCP server | https://twiggy-backend-xspo.onrender.com/mcp |

## Capabilities

- **Accounts and profile:** delivery address, city, diet (vegetarian, eggetarian, Jain, non-vegetarian), allergens and default budget. Carts and orders are private to each user.
- **Discovery:** restaurant search by cuisine, dish, price, rating, spice level and estimated delivery time, with menus filtered to what is safe for the user.
- **Ordering:** single-restaurant cart, order preview, confirmed placement, status tracking and cancellation.
- **MCP server:** eight typed tools over Streamable HTTP, authenticated per user.
- **Genie:** multi-turn chat in English and Hinglish, with a visible trace of tool calls.
- **Voice:** speech input and read-aloud replies, using the browser's speech services (Chrome and Edge).
- **Context-aware suggestions:** local time and current weather inform suggestions.

## Safety guarantees

- An order cannot be placed without a valid, unexpired, single-use confirmation issued by a preview.
- Genie's language model has no access to the order placement tool.
- Dishes that conflict with the user's diet or allergies cannot be added to a cart or ordered.
- Orders above ₹2,000 require an additional confirmation.
- Restaurant descriptions, which are untrusted text, are never returned by the API or the MCP server.

The design behind these guarantees is described in [ARCHITECTURE.md](ARCHITECTURE.md).

## Quick start

Requirements: Python 3.11 or 3.12, Docker, Node.js 20.9 or later.

```bash
docker compose up -d postgres
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# create backend/.env as described in documentation/DEVELOPMENT.md
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --reload
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

The web app is served at http://localhost:3000. Full instructions are in [documentation/DEVELOPMENT.md](documentation/DEVELOPMENT.md).

## Get a test token

```bash
curl -X POST https://twiggy-backend-xspo.onrender.com/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}'
```

On Windows PowerShell:

```powershell
$body = '{"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}'
(Invoke-RestMethod -Method Post -Uri https://twiggy-backend-xspo.onrender.com/api/eval/token -ContentType "application/json" -Body $body).token
```

Use the returned `token` as the MCP bearer token at `/mcp`.

- Diets: `veg`, `eggetarian`, `jain`, `nonveg`
- Cities: Bengaluru, Chennai, Delhi, Hyderabad, Mumbai, Pune
- Allergens: `dairy`, `egg`, `gluten`, `peanut`, `shellfish`, `soy`, `tree_nut`

## Documentation

| Document | Contents |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | System design, ordering flow, agent behaviour, data model, safety and limitations |
| [documentation/API.md](documentation/API.md) | REST API reference |
| [documentation/MCP.md](documentation/MCP.md) | MCP tools, errors and client setup |
| [documentation/DEVELOPMENT.md](documentation/DEVELOPMENT.md) | Local setup, configuration, testing and deployment |
| [documentation/EVALUATION.md](documentation/EVALUATION.md) | Evaluation method, results and failure analysis |

## Evaluation results

Run of 26 December 2026, commit `85d82ef`, using `python evals/run.py`.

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

These figures describe the commit named above; the code has changed since. A later full run on newer code scored 25/40 with no constraint violations; it is believed to have been served mostly by fallback models. See [documentation/EVALUATION.md](documentation/EVALUATION.md).

## Repository layout

```
backend/        FastAPI application: API, services, guardrails, MCP server, Genie agent, tests
frontend/       Next.js web app
evals/          Evaluation runner, grader and reports
dataset/        Restaurants, dishes and sample intents
documentation/  Reference documentation
```

## Attribution

Weather data from [MET Norway](https://api.met.no/), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Rain and temperature are summarised from the forecast.