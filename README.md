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
None yet. No evals have been run.