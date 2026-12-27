# Architecture
```mermaid
flowchart LR
  U[User] --> G[Streamlit Genie]
  G -->|MCP Streamable HTTP| M[/mcp/]
  G -->|auth, profile| R[REST API]
  C[External MCP client] --> M
  M --> B[Shared functions and guardrails in app.py]
  R --> B
  B --> D[(SQLite)]
```
- **Agent:** Gemini function calling (`llm.py`), rule-based fallback (`agent.py`). The model has no place_order tool; only the Confirm button places orders in Genie.
- **External MCP clients:** all eight tools. The server checks the confirmation ID but cannot prove a human approved.
- **ETA:** prep minutes + straight-line distance at 20 km/h from the restaurant to the profile's lat/lng. Without coordinates, the city's restaurant centroid. Address text is stored but not geocoded.
- **Order flow:** preview stores a user-bound, 5-minute, single-use ID with a cart hash; place rechecks diet, allergens, opening status and total.
- **Injection:** MCP search and menu results carry no restaurant descriptions; REST restaurant details do.
- **Data:** SQLite. Users, restaurants, dishes, carts as JSON documents; confirms, orders, sessions, accounts as tables. No foreign keys; isolation is enforced by user ID in queries.
- **Status:** derived from elapsed time, one step per minute.
