"""FastAPI wrapper around the LangGraph agent.

Exposes a single ``POST /agent/query`` endpoint which the React chat
UI calls for every turn of the conversation.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.graph import APP_GRAPH
from app.session_store import STORE
from app.llm import llm_available
from app.tools import TOOLS_MANIFEST, BACKEND_URL

app = FastAPI(title="Student Survey AI Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    query: str
    session_id: str = "default"


class QueryResponse(BaseModel):
    response: str
    intent: Optional[str] = None
    pending_action: Optional[Dict[str, Any]] = None
    tool_outputs: List[Dict[str, Any]] = []
    session_id: str


@app.get("/")
def root():
    return {
        "service": "student-survey-agent",
        "backend_url": BACKEND_URL,
        "llm_available": llm_available(),
        "tools": TOOLS_MANIFEST,
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/agent/query", response_model=QueryResponse)
def agent_query(req: QueryRequest):
    prior = STORE.get(req.session_id)
    state: Dict[str, Any] = dict(prior)
    state["user_query"] = req.query
    state["session_id"] = req.session_id

    result = APP_GRAPH.invoke(state)

    STORE.put(req.session_id, result)

    return QueryResponse(
        response=result.get("response", ""),
        intent=result.get("intent"),
        pending_action=result.get("pending_action"),
        tool_outputs=result.get("tool_outputs", []),
        session_id=req.session_id,
    )


@app.post("/agent/reset")
def agent_reset(session_id: str = "default"):
    STORE.reset(session_id)
    return {"reset": True, "session_id": session_id}
