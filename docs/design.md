# Agentic Student Survey – Design Document

## 1. Graph Design

The LangGraph workflow lives in `agent/app/graph.py`. It is a small but
explicit state machine with the five mandatory node categories
(input / intent / tool selection / tool execution / response) plus
four dedicated CRUD branches.

```
input_node
   ↓
intent_node  ──(router)──► create_node ──► tool_exec_node ──┐
                        ├► read_node   ─────────────────────┤
                        ├► update_node ──► tool_exec_node ──┤
                        ├► delete_node ──► tool_exec_node ──┤
                        └► chat_node  ─────────────────────┘
                                                             ↓
                                                       respond_node
                                                             ↓
                                                            END
```

### Conditional logic

* `route_intent` — conditional edges from `intent_node` based on the
  inferred action. If a *pending_action* exists in session state (the
  previous turn asked a yes/no confirmation question), routing is
  forced back into the matching branch so the yes/no is consumed
  correctly instead of being re-classified.
* `needs_tool_exec` — each write branch (`create / update / delete`)
  emits `tool_exec` only when the user has just confirmed the action;
  otherwise it short-circuits to `respond_node`.

### State (`agent/app/state.py`)

```python
class AgentState(TypedDict, total=False):
    user_query: str
    session_id: str
    history: List[Dict[str, str]]
    intent: Intent
    intent_reason: str
    draft: Dict[str, Any]               # create draft across turns
    missing_fields: List[str]
    target_survey: Dict[str, Any]       # update/delete target
    survey_id: int
    candidate_surveys: List[Dict]
    proposed_updates: Dict[str, Any]
    pending_action: Dict[str, Any]      # {"action": "delete", "payload": {...}}
    confirmation: bool
    tool_outputs: List[Dict[str, Any]]
    response: str
```

A lightweight in-memory `SessionStore` (`session_store.py`) persists
exactly the fields needed for multi-turn memory — the draft being
built, the pending write action, and the last few chat turns — keyed
by `session_id`. Replacing this with Redis is a one-file change.

### CRUD branch behaviours

| Branch | Behaviour |
| --- | --- |
| **create** | LLM (or rule-based fallback) extracts survey fields from user text → merges into `draft` → lists `missing_fields` → asks follow-up → once complete, sets `pending_action={"create", draft}` and summarises for **yes/no** confirmation. |
| **read** | Extracts filters (`liked_most`, `interest_source`, `recommendation_likelihood`, names, etc.). Calls `search_surveys` or `list_surveys`. Supports count queries (“how many are unlikely?”). |
| **update** | Locates the target (numeric id, or a matching search). If ambiguous, asks the user to disambiguate. Extracts the requested field changes (e.g. “set recommendation to Likely”), summarises the diff, and asks for confirmation. |
| **delete** | Locates the target, **displays the record**, and always asks for explicit confirmation before issuing `delete_survey`. |

## 2. Tools Implemented

Exposed by `backend/app/mcp_server.py` via FastMCP at `/mcp`:

| Tool | Purpose |
| --- | --- |
| `create_survey` | Insert a new Student Survey record. |
| `list_surveys` | Return every survey. |
| `get_survey_by_id` | Look up one survey by primary key. |
| `search_surveys` | Flexible substring search across name, `liked_most`, `interest_source`, `recommendation_likelihood`, city, state, plus `submitted_within_days`. |
| `update_survey` | Partial PATCH-style update by id. |
| `delete_survey` | Delete by id. |
| `count_surveys` | Count with optional `recommendation_likelihood` filter. |

All tools share `backend/app/crud.py`, which is the same helper layer
the REST endpoints use, so every natural-language action ends up
executing the exact same SQL as a direct REST call.

Verification with MCP Inspector:

```
npx @modelcontextprotocol/inspector
# Point it at  http://localhost:8000/mcp/
# (transport: streamable-http)
```

## 3. Safety / Human-in-the-loop

* **Writes always require confirmation.** `create_node`,
  `update_node`, and `delete_node` set a `pending_action` and ask the
  user to reply **yes** or **no**. The LangGraph workflow will not run
  `tool_exec_node` until `confirmation == True`.
* **Deletes display the record first.** The assistant answers with
  `"I found #102 John Doe · 2026-03-02 · liked: Campus · …"` and only
  deletes after explicit user approval.
* **Ambiguity is surfaced, not guessed.** If an update or delete
  matches multiple surveys, the agent lists the candidates and asks
  the user to pick an id instead of picking one on its own.
* **Graceful LLM fallback.** If `OPENAI_API_KEY` is missing, the agent
  still works using deterministic rule-based intent classification and
  field extraction, so the demo never hard-fails on a missing key.

## 4. Challenges

1. **Multi-turn intake** — the Create workflow required a durable
   `draft` across requests. I addressed it with an in-memory
   SessionStore keyed by `session_id` and a `pending_action` slot so
   the *next* turn routes straight back to the right branch.
2. **Confirmation gating** — free-form replies like *"sure, do it"*
   must be recognised as *yes* but not as a fresh CRUD intent. The
   graph short-circuits intent classification whenever a
   `pending_action` is present and uses a dedicated yes/no parser.
3. **MCP vs REST** — the agent needs to work even when the MCP
   streamable-http transport is blocked by an ingress. The chosen
   solution: the backend exposes MCP *and* REST for the same
   operations (shared CRUD module), and the agent tool layer uses
   HTTP. MCP is retained for Inspector verification and for future
   LLM-driven tool discovery (`langchain-mcp-adapters` is already
   installed).
4. **Kubernetes routing** — the React app in a pod can't talk to
   `http://localhost:8000`. Solved with an nginx reverse proxy inside
   the frontend image that forwards `/api/*` to the backend service
   and `/agent/*` to the agent service. Service names are injected at
   pod startup through env vars.

## 5. Local run checklist

```
# backend
cd backend && pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# agent
cd agent   && pip install -r requirements.txt
export OPENAI_API_KEY=sk-...   # optional; rule-based fallback works without it
export BACKEND_URL=http://localhost:8000
uvicorn app.main:app --reload --port 8100

# frontend
cd frontend && npm install && npm start
```

Open <http://localhost:3000/assistant> and try the example prompts.
