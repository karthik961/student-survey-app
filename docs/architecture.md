# Agentic Student Survey – Architecture

```
              ┌──────────────────────────────┐
              │        React Chat UI         │
              │    (AI Survey Assistant)     │
              │   /assistant page            │
              └──────────────┬───────────────┘
                             │ HTTPS (JSON)
                             │  POST /agent/query
                             ▼
              ┌──────────────────────────────┐
              │     LangGraph Agent Svc      │
              │     FastAPI + LangGraph      │
              │                              │
              │  input → intent → {create,   │
              │       read, update, delete}  │
              │      → tool_exec → respond   │
              │                              │
              │  • per-session memory        │
              │  • confirmation gating       │
              │  • LLM (OpenAI) or rules     │
              └──────────────┬───────────────┘
                             │ HTTP (REST) + MCP
                             │  /surveys, /mcp/…
                             ▼
              ┌──────────────────────────────┐
              │    FastAPI + FastMCP Pod     │
              │                              │
              │  REST  /surveys (CRUD)       │
              │  MCP   /mcp    (6 tools)     │
              │                              │
              │  create_survey list_surveys  │
              │  get_survey_by_id            │
              │  search_surveys              │
              │  update_survey delete_survey │
              │  count_surveys               │
              └──────────────┬───────────────┘
                             │ SQLAlchemy
                             ▼
              ┌──────────────────────────────┐
              │     MySQL / RDS (or SQLite)  │
              │     Survey table             │
              └──────────────────────────────┘


Kubernetes layout (one namespace):

  ┌─ Pod: survey-frontend  (nginx + React static build)
  │   Service: survey-frontend-service  (LoadBalancer :80)
  │   nginx proxies /api/* → backend, /agent/* → agent
  │
  ├─ Pod: survey-agent      (LangGraph + FastAPI :8100)
  │   Service: survey-agent-service     (ClusterIP :8100)
  │   Env from Secret: OPENAI_API_KEY
  │
  ├─ Pod: survey-backend    (FastAPI + FastMCP :8000)
  │   Service: survey-backend-service   (ClusterIP :8000)
  │   Env from Secret: DATABASE_URL
  │
  └─ Secret: survey-secret  (DATABASE_URL, OPENAI_API_KEY)
```

## Data flow for a single turn

1. User types a message in the **React Chat UI**.
2. Browser POSTs `/agent/query` (proxied by nginx to the agent service).
3. The **agent** hydrates session state, runs the LangGraph workflow.
4. The `intent` node classifies the request. Conditional edges route it
   into one of `create / read / update / delete / chat`.
5. Read requests call the MCP `search_surveys` / `list_surveys` tools
   directly. Writes build a *pending action*, ask the user for
   confirmation, and only execute on the next `yes`.
6. `tool_exec` issues the actual MCP/HTTP tool call against the
   backend, which persists to the database.
7. `respond` formats a friendly message and the agent persists session
   state for the next turn.
