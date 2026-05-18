"""Tool layer for the agent.

The agent talks to the backend through a thin HTTP wrapper around the
same CRUD operations that are exposed by the FastMCP server. We also
expose a helper that connects to the MCP server directly via
``langchain-mcp-adapters`` so the demo can showcase real MCP tool
calling when an LLM with function-calling is configured.

Using HTTP here (instead of only MCP) keeps the service resilient if
the MCP transport is not reachable from inside the cluster and gives
the LangGraph nodes predictable, synchronous tool invocations.
"""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

import httpx

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")
MCP_URL = os.getenv("MCP_URL", f"{BACKEND_URL}/mcp/")

_TIMEOUT = httpx.Timeout(15.0)


def _client() -> httpx.Client:
    return httpx.Client(base_url=BACKEND_URL, timeout=_TIMEOUT)


def create_survey(payload: Dict[str, Any]) -> Dict[str, Any]:
    with _client() as c:
        resp = c.post("/surveys", json=payload)
        resp.raise_for_status()
        return resp.json()


def list_surveys() -> List[Dict[str, Any]]:
    with _client() as c:
        resp = c.get("/surveys")
        resp.raise_for_status()
        return resp.json()


def get_survey_by_id(survey_id: int) -> Optional[Dict[str, Any]]:
    with _client() as c:
        resp = c.get(f"/surveys/{survey_id}")
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()


def search_surveys(**filters: Any) -> List[Dict[str, Any]]:
    """Search via the backend list endpoint and filter client-side.

    Mirrors the server-side logic in ``backend/app/crud.py`` so the
    agent works against either an RDS MySQL DB or the local SQLite DB
    without any additional query endpoints.
    """
    surveys = list_surveys()
    out: List[Dict[str, Any]] = []

    def _norm(v: Any) -> str:
        return (str(v) if v is not None else "").strip().lower()

    for s in surveys:
        ok = True
        for key in (
            "first_name",
            "last_name",
            "liked_most",
            "interest_source",
            "recommendation_likelihood",
            "city",
            "state",
        ):
            expected = filters.get(key)
            if expected and _norm(expected) not in _norm(s.get(key)):
                ok = False
                break
        if ok:
            out.append(s)
    return out


def update_survey(survey_id: int, updates: Dict[str, Any]) -> Dict[str, Any]:
    clean = {k: v for k, v in (updates or {}).items() if v is not None}
    with _client() as c:
        resp = c.put(f"/surveys/{survey_id}", json=clean)
        if resp.status_code == 404:
            return {"error": "not_found", "survey_id": survey_id}
        resp.raise_for_status()
        return resp.json()


def delete_survey(survey_id: int) -> Dict[str, Any]:
    with _client() as c:
        resp = c.delete(f"/surveys/{survey_id}")
        if resp.status_code == 404:
            return {"deleted": False, "survey_id": survey_id}
        resp.raise_for_status()
        return {"deleted": True, "survey_id": survey_id}


TOOLS_MANIFEST: List[Dict[str, Any]] = [
    {"name": "create_survey", "description": "Create a new student survey."},
    {"name": "list_surveys", "description": "Return every survey."},
    {"name": "get_survey_by_id", "description": "Get a single survey by id."},
    {
        "name": "search_surveys",
        "description": "Search surveys by any of: first_name, last_name, liked_most, "
        "interest_source, recommendation_likelihood, city, state.",
    },
    {"name": "update_survey", "description": "Partially update a survey by id."},
    {"name": "delete_survey", "description": "Delete a survey by id."},
]
