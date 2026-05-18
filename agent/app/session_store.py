"""Tiny in-memory per-session state store.

A production deployment would replace this with Redis or a Postgres
table, but for the assignment a simple dict keyed by session id is
enough to demonstrate multi-turn conversation and confirmation gating.
"""
from __future__ import annotations

import threading
from typing import Dict

from app.state import AgentState


class SessionStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._data: Dict[str, AgentState] = {}

    def get(self, session_id: str) -> AgentState:
        with self._lock:
            return dict(self._data.get(session_id, {}))  # type: ignore[arg-type]

    def put(self, session_id: str, state: AgentState) -> None:
        with self._lock:
            # Only persist fields that should survive between turns
            self._data[session_id] = {
                "history": state.get("history", []),
                "draft": state.get("draft", {}),
                "pending_action": state.get("pending_action"),
                "target_survey": state.get("target_survey"),
                "survey_id": state.get("survey_id"),
                "candidate_surveys": state.get("candidate_surveys", []),
                "proposed_updates": state.get("proposed_updates", {}),
            }

    def reset(self, session_id: str) -> None:
        with self._lock:
            self._data.pop(session_id, None)


STORE = SessionStore()
