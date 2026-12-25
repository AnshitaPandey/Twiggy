# Twiggy + Genie

AI food ordering: a commerce backend, an MCP server and a chat agent.

**Current state:** the commerce API, guardrails and MCP server (`/mcp`) are built. Genie, the web app, evals and deployment are not.

## Get a test token
`POST /api/eval/token`
```json
{"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}
```
Unknown allergens and cities are rejected. Supported: dairy, gluten, soy, peanut, tree_nut, egg, shellfish; Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, Pune.

## Connect an MCP client
Run the backend, get a token, then:
```
npx @modelcontextprotocol/inspector --cli http://localhost:8000/mcp --transport http --header "Authorization: Bearer <token>" --method tools/list
```

## Documentation
- [Project plan](documentation/project_plan.md)
- [Status and known issues](documentation/implementation_status.md)
- [Architecture](documentation/architecture.md)
- [Low-level design](documentation/LLD.md)
- [Development guide](documentation/dev_guide.md)
- [API reference](documentation/API_reference.md)
- [MCP tools](documentation/MCP_tools.md)

## Evaluation results
None yet. No evals have been run.