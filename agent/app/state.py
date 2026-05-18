"""Shared state types for the LangGraph agent."""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional, TypedDict


Intent = Literal["create", "read", "update", "delete", "chat"]


class AgentState(TypedDict, total=False):
    """State carried through the LangGraph workflow for a single turn.

    Example::

        {
            "user_query": "Delete John Doe's survey",
            "intent": "delete",
            "survey_id": 102,
            "confirmation": True,
        }
    """

    # Per-turn input
    user_query: str
    session_id: str

    # Conversation memory for the LLM
    history: List[Dict[str, str]]

    # Inferred routing
    intent: Intent
    intent_reason: str

    # Draft survey built up over multiple turns (Create workflow)
    draft: Dict[str, Any]
    missing_fields: List[str]

    # Target record for update/delete
    target_survey: Optional[Dict[str, Any]]
    survey_id: Optional[int]
    candidate_surveys: List[Dict[str, Any]]

    # Proposed changes for update workflow
    proposed_updates: Dict[str, Any]

    # Pending action awaiting user confirmation.
    # {"action": "create"|"update"|"delete", "payload": {...}}
    pending_action: Optional[Dict[str, Any]]
    confirmation: Optional[bool]

    # Tool execution results for this turn
    tool_outputs: List[Dict[str, Any]]

    # Final assistant message to return to the user
    response: str
