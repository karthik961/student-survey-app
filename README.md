# Student Survey — Agentic AI Extension

Extra-credit extension of HW3. Adds a LangGraph agent + FastMCP tool
layer + React chat UI on top of the existing React / FastAPI / SQLModel
/ Kubernetes stack.

## Repository layout

```
backend/      FastAPI REST API + FastMCP server (6 tools)
agent/        LangGraph agent service (FastAPI :8100)
frontend/     React SPA – now with /assistant chat page + nginx proxy
helm/         Helm chart deploying 3 pods (frontend, backend, agent)
k8s/          Plain manifests (alternative to Helm)
docs/         Architecture diagram, design doc, demo script
```

See [`docs/architecture.md`](docs/architecture.md),
[`docs/design.md`](docs/design.md) and
[`docs/demo-script.md`](docs/demo-script.md) for details.

## What changed vs. plain HW3

| Area | Before | After |
| --- | --- | --- |
| Backend | FastAPI REST | FastAPI REST **+ FastMCP** at `/mcp` exposing 7 tools |
| AI layer | — | **LangGraph agent** service with explicit `input → intent → {create,read,update,delete} → tool_exec → respond` graph |
| Frontend | Form + list | Extra **AI Survey Assistant** chat page with guidance & example prompts |
| Deployment | 2 pods | **3 pods** (frontend / backend+MCP / agent) via Helm, with `Secret` holding `DATABASE_URL` and `OPENAI_API_KEY` |

## Local run

```bash
# Backend (FastAPI + MCP)
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
# REST:   http://localhost:8000/surveys
# MCP:    http://localhost:8000/mcp/        (streamable-http)

# Agent (LangGraph)
cd ../agent
pip install -r requirements.txt
# OPENAI_API_KEY is optional – a rule-based fallback keeps the agent working
set OPENAI_API_KEY=sk-...                                 # PowerShell: $env:OPENAI_API_KEY="sk-..."
set BACKEND_URL=http://localhost:8000
uvicorn app.main:app --reload --port 8100

# Frontend
cd ../frontend
npm install
npm start
# http://localhost:3000/assistant
```

## Verify MCP with Inspector

```bash
npx @modelcontextprotocol/inspector
# URL:       http://localhost:8000/mcp/
# Transport: streamable-http
```

You should see the seven tools (`create_survey`, `list_surveys`,
`get_survey_by_id`, `search_surveys`, `update_survey`, `delete_survey`,
`count_surveys`) with their docstrings.

## Kubernetes deploy (Helm)

```bash
# 1) Build & push the three images
docker build -t kprudhiv/student-survey-backend:latest  backend
docker build -t kprudhiv/student-survey-agent:latest    agent
docker build -t kprudhiv/student-survey-frontend:latest frontend
docker push kprudhiv/student-survey-backend:latest
docker push kprudhiv/student-survey-agent:latest
docker push kprudhiv/student-survey-frontend:latest

# 2) Deploy
helm upgrade --install student-survey helm/student-survey \
  --set secrets.openaiApiKey=sk-...

# 3) Watch pods come up
kubectl get pods
# NAME                                         READY   STATUS
# student-survey-frontend-xxxxx                1/1     Running
# student-survey-backend-xxxxx                 1/1     Running
# student-survey-agent-xxxxx                   1/1     Running
```

### Plain `kubectl` alternative

```bash
kubectl apply -f k8s/secret.yaml
kubectl apply -f k8s/backend-deployment.yaml
kubectl apply -f k8s/backend-service.yaml
kubectl apply -f k8s/agent-deployment.yaml
kubectl apply -f k8s/agent-service.yaml
kubectl apply -f k8s/frontend-deployment.yaml
kubectl apply -f k8s/frontend-service.yaml
```

## Endpoints

| Service | Path | Purpose |
| --- | --- | --- |
| Backend | `GET /surveys` | List |
| Backend | `POST /surveys` | Create (REST) |
| Backend | `PUT /surveys/{id}` | Update |
| Backend | `DELETE /surveys/{id}` | Delete |
| Backend | `/mcp/mcp/` | FastMCP streamable-http endpoint |
| Agent | `POST /agent/query` | `{ "query": "...", "session_id": "..." }` → agent reply |
| Agent | `POST /agent/reset?session_id=...` | Clear session memory |
| Frontend | `/assistant` | Chat UI |

## Graph design at a glance

```
input → intent ─► create ─► tool_exec ─► respond
              ├─► read   ────────────────► respond
              ├─► update ─► tool_exec ─► respond
              ├─► delete ─► tool_exec ─► respond
              └─► chat  ────────────────► respond
```

All writes require an explicit user `yes` before `tool_exec_node` fires.
See `agent/app/graph.py` for the implementation and
[`docs/design.md`](docs/design.md) for the rationale.
