# Twiggy + Genie

AI food ordering: a commerce backend, an MCP server and a chat agent.

**Current state:** database, dataset seed and authentication are written. Ordering, guardrails, MCP, Genie and the web app are not built yet.

## Get a test token
`POST /api/eval/token`
```json
{"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}
```
Allergen and city values are not yet validated, so use these exact spellings: dairy, gluten, soy, peanut, tree_nut, egg, shellfish; Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, Pune.

## Documentation
- [Project plan](PROJECT_PLAN.md)
- [Status and known issues](IMPLEMENTATION_STATUS.md)
- [High-level design](ARCHITECTURE.md)
- [Low-level design](LLD.md)
- [Development guide](DEVELOPMENT_GUIDE.md)
- [API reference](API_REFERENCE.md)
- [MCP tools (planned)](MCP_TOOLS.md)

## Evaluation results
None yet. No evals have been run.