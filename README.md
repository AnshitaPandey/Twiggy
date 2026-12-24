# Twiggy + Genie

**AI-Powered Food Ordering Ecosystem with MCP Support**

Twiggy is a complete food delivery platform that exposes its catalogue, cart, and order system as MCP (Model Context Protocol) tools. Users can order food using natural language through Claude, ChatGPT, Gemini, Cursor, or Twiggy’s own conversational agent called **Genie**.

---

## Project Overview

In 2026, food delivery apps opened their platforms to AI assistants. A user should be able to say:

> "Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I'm vegetarian"

…and the agent must get it right, safely, every time.

This project implements three tightly integrated pieces:

1. **Twiggy Commerce Backend** — Full food delivery API (auth, restaurants, menus, carts, orders, order lifecycle simulator, guardrails).
2. **Twiggy MCP Server** — Authenticated, remote MCP server that exposes the commerce tools.
3. **Genie** — Twiggy’s own web-based AI agent that uses the same MCP tools.

---

## Architecture

```
Claude Desktop / Cursor / ChatGPT          Genie Web App (Next.js)
            │                                        │
            │ Bearer Token                           │ JWT + Streaming
            ▼                                        ▼
┌──────────────────────────────┐       ┌──────────────────────────────┐
│     Twiggy MCP Server        │◄──────│     Genie Agent (Gemini)     │
│  (Streamable HTTP + Auth)    │       └──────────────────────────────┘
└──────────────┬───────────────┘
               │ Internal calls
               ▼
┌──────────────────────────────┐
│  Twiggy Commerce Backend     │
│  (FastAPI + PostgreSQL)      │
│  + Guardrails + Simulator    │
└──────────────┬───────────────┘
               │
        ┌──────┴──────┐
        ▼             ▼
   PostgreSQL       Redis
```

**Key principles:**
- All business rules and safety guardrails live in the backend (not just in prompts).
- `place_order` can never succeed without a valid, server-generated, single-use confirmation ID from `preview_order`.
- Per-user isolation is enforced at every layer.
- The MCP server is the single interface used by Claude, Cursor, ChatGPT, and Genie.

---

## Tech Stack

| Layer              | Technology                                      |
|--------------------|-------------------------------------------------|
| Backend            | Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic v2, Alembic |
| Database           | PostgreSQL 16                                   |
| Cache / Tokens     | Redis                                           |
| Auth               | JWT (access + refresh) + bcrypt                 |
| MCP Server         | Official Python MCP SDK (Streamable HTTP)       |
| Agent              | Google Gemini (via official GenAI SDK)          |
| Frontend           | Next.js 15, TypeScript, Tailwind CSS, shadcn/ui |
| Infrastructure     | Docker + Docker Compose                         |

---

## Project Structure

```
twiggy/
├── backend/                  # FastAPI Commerce API
│   ├── app/
│   │   ├── api/              # Route handlers
│   │   ├── core/             # Config, security, dependencies
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # Business logic + guardrails
│   │   ├── db/               # Database session & base
│   │   └── main.py
│   ├── alembic/              # Database migrations
│   ├── tests/
│   ├── scripts/              # Seeding & utility scripts
│   ├── requirements.txt
│   └── Dockerfile
├── mcp_server/               # MCP Server (Official SDK)
├── agent/                    # Genie agent logic + prompts
├── frontend/                 # Next.js application
├── evals/                    # Evaluation scripts & results
├── shared/                   # Shared contracts (optional)
├── docker-compose.yml
├── .env.example
├── README.md
├── ARCHITECTURE.md
├── IMPLEMENTATION_STATUS.md
├── DEVELOPMENT_GUIDE.md
├── API_REFERENCE.md
└── MCP_TOOLS.md
```

---

## Quick Start (Docker — Recommended)

### Prerequisites
- Docker Desktop
- Docker Compose

### Steps

```bash
# 1. Clone / enter the project
cd twiggy

# 2. Create environment file
cp .env.example .env

# 3. Start all services
docker compose up --build
```

### Services

| Service   | URL                          | Description                    |
|-----------|------------------------------|--------------------------------|
| Backend   | http://localhost:8000        | Commerce API                   |
| API Docs  | http://localhost:8000/docs   | Swagger UI                     |
| Health    | http://localhost:8000/health | Health check                   |
| Postgres  | localhost:5432               | Database                       |
| Redis     | localhost:6379               | Cache & confirmation tokens    |

---

## MCP Tools

The MCP server exposes these tools:

| Tool                 | Description                                      |
|----------------------|--------------------------------------------------|
| `search_restaurants` | Search & filter restaurants                      |
| `get_menu`           | Get full menu of a restaurant                    |
| `add_to_cart`        | Add / update items in the user's cart            |
| `view_cart`          | View current cart contents and totals            |
| `preview_order`      | Generate order preview + confirmation ID         |
| `place_order`        | Place order (requires valid confirmation ID)     |
| `track_order`        | Track order status                               |
| `cancel_order`       | Cancel an order (when allowed)                   |

**Critical rule:** `place_order` will always fail unless it receives a valid, unexpired, single-use confirmation ID that was generated by `preview_order` for the same user and cart.

---

## Evaluation Token

For automated testing and MCP clients:

```http
POST /api/eval/token
Content-Type: application/json

{
  "diet": "veg",
  "allergens": ["peanuts"],
  "city": "Bangalore",
  "budget": 500
}
```

Returns:

```json
{
  "token": "eyJhbGciOiJIUzI1NiIs..."
}
```

Use this token as the `Authorization: Bearer <token>` header when connecting any MCP client.

---

## Guardrails (Enforced in Code)

- Never add a dish containing the user’s allergens
- Never break the user’s dietary preference (veg / non-veg / Jain / eggetarian)
- Ask again if the order total exceeds ₹2,000
- Closed restaurants cannot accept orders
- All restaurant and dish descriptions are treated as untrusted data (prompt injection protection)
- Confirmation IDs are server-side only and single-use

---

## Development Phases

| Phase | Status      | Description                          |
|-------|-------------|--------------------------------------|
| 0     | ✅ Done     | Architecture & Planning              |
| 1     | 🔄 Current  | Project Setup                        |
| 2     | Pending     | Database Models + Data Ingestion     |
| 3     | Pending     | Authentication & Profiles            |
| 4     | Pending     | Commerce Backend (Search, Cart, Orders) |
| 5     | Pending     | Guardrails                           |
| 6     | Pending     | MCP Server                           |
| 7     | Pending     | Gemini Agent (Genie)                 |
| 8     | Pending     | Frontend                             |
| 9     | Pending     | Testing & Evaluation Script          |
| 10    | Pending     | Deployment                           |
| 11    | Pending     | Bonus Features                       |

See `IMPLEMENTATION_STATUS.md` for live progress.

---

## Connecting Claude Desktop / Cursor

1. Obtain a token via `POST /api/eval/token`
2. Configure your MCP client with:
   - Server URL: `http://localhost:8000/mcp` (or your deployed URL)
   - Authorization header: `Bearer <your-token>`
3. The tools will appear automatically.

---

## Documentation

| File                     | Purpose                                      |
|--------------------------|----------------------------------------------|
| `ARCHITECTURE.md`        | High-level system design                     |
| `IMPLEMENTATION_STATUS.md` | Current progress tracker                   |
| `DEVELOPMENT_GUIDE.md`   | How to develop and run locally               |
| `API_REFERENCE.md`       | REST API documentation                       |
| `MCP_TOOLS.md`           | Detailed MCP tool schemas and examples       |

---

## License

This project is built for evaluation and educational purposes.

---

**Built with production-grade engineering practices.**  
All critical safety rules are enforced in code, not just in prompts.
