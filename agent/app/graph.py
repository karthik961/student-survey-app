"""LangGraph workflow for the Student Survey AI Assistant.

Graph shape::

    input_node
        -> intent_node
            -> create_node ---\
            -> read_node ------+-> tool_exec_node -> respond_node -> END
            -> update_node ---/
            -> delete_node --/
            -> chat_node ---------------------------> respond_node -> END

A simple per-session state dictionary (maintained in ``session_store``)
survives between turns, which lets us implement the multi-turn
conversational intake required for Create, and the "ask → confirm →
execute" pattern required for Update/Delete.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List

from langgraph.graph import END, StateGraph

from app import tools
from app.llm import (
    REQUIRED_FIELDS,
    classify_intent,
    extract_fields,
    extract_search_filters,
    parse_confirmation,
    today_iso,
)
from app.state import AgentState


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

FRIENDLY_LABELS = {
    "first_name": "first name",
    "last_name": "last name",
    "street_address": "street address",
    "city": "city",
    "state": "state",
    "zip_code": "ZIP code",
    "telephone": "telephone",
    "email": "email",
    "survey_date": "survey date (YYYY-MM-DD)",
    "liked_most": "what they liked most (Students / Location / Campus / Atmosphere / Dorm Rooms / Sports)",
    "interest_source": "interest source (Friends / Television / Internet / Other)",
    "recommendation_likelihood": "recommendation likelihood (Very Likely / Likely / Neutral / Unlikely / Very Unlikely)",
}


def _summarize_survey(survey: Dict[str, Any]) -> str:
    if not survey:
        return "(no survey)"
    sid = survey.get("id")
    name = f"{survey.get('first_name','?')} {survey.get('last_name','?')}".strip()
    when = survey.get("survey_date", "?")
    liked = survey.get("liked_most", "?")
    rec = survey.get("recommendation_likelihood", "?")
    return f"#{sid} {name} · {when} · liked: {liked} · recommendation: {rec}"


def _format_survey_list(rows: List[Dict[str, Any]], limit: int = 10) -> str:
    if not rows:
        return "No surveys matched."
    lines = [f"Found {len(rows)} survey(s):"]
    for r in rows[:limit]:
        lines.append(f"- {_summarize_survey(r)}")
    if len(rows) > limit:
        lines.append(f"... and {len(rows) - limit} more.")
    return "\n".join(lines)


def _missing(draft: Dict[str, Any]) -> List[str]:
    return [f for f in REQUIRED_FIELDS if not draft.get(f)]


def _locate_target(query: str) -> Dict[str, Any]:
    """Try to locate a single survey mentioned in free text.

    Returns ``{"target": {...}}`` on unique match, ``{"candidates": [...]}``
    on multiple matches, or ``{"target": None}`` if nothing is found.
    """
    # Prefer an explicit numeric id, e.g. "survey 102"
    m = re.search(r"\b(?:survey|id|#)\s*(\d+)\b", query, re.IGNORECASE)
    if not m:
        m = re.search(r"\b#(\d+)\b", query)
    if m:
        survey_id = int(m.group(1))
        t = tools.get_survey_by_id(survey_id)
        return {"target": t, "candidates": []}

    filters = extract_search_filters(query)
    if not filters:
        return {"target": None, "candidates": []}
    matches = tools.search_surveys(**filters)
    if len(matches) == 1:
        return {"target": matches[0], "candidates": []}
    return {"target": None, "candidates": matches}


# ---------------------------------------------------------------------------
# Nodes
# ---------------------------------------------------------------------------

def input_node(state: AgentState) -> AgentState:
    """Entry point. Normalises input and clears per-turn scratch space."""
    state["user_query"] = (state.get("user_query") or "").strip()
    state.setdefault("draft", {})
    state.setdefault("history", [])
    state["tool_outputs"] = []
    return state


def intent_node(state: AgentState) -> AgentState:
    """Decide what the user wants to do this turn."""
    pending = state.get("pending_action")
    query = state.get("user_query", "")

    # If we're awaiting confirmation, route to the matching node so it
    # can consume the yes/no directly without re-classifying intent.
    if pending:
        decision = parse_confirmation(query)
        state["confirmation"] = decision
        state["intent"] = pending.get("action", "chat")  # create/update/delete
        state["intent_reason"] = "resuming pending action for confirmation"
        return state

    intent = classify_intent(query)
    state["intent"] = intent
    state["intent_reason"] = f"classified as {intent}"
    return state


def route_intent(state: AgentState) -> str:
    pending = state.get("pending_action")
    if pending:
        return pending["action"]  # create | update | delete
    return state.get("intent", "chat")


# --- CREATE ---------------------------------------------------------------

def create_node(state: AgentState) -> AgentState:
    """Conversationally collect required fields, then propose a create."""
    pending = state.get("pending_action")
    draft: Dict[str, Any] = state.get("draft") or {}

    # If we proposed a create on the previous turn, handle the yes/no.
    if pending and pending.get("action") == "create":
        if state.get("confirmation") is True:
            # Let the tool executor do the actual create.
            state["pending_action"] = pending  # keep payload for exec
            return state
        if state.get("confirmation") is False:
            state["pending_action"] = None
            state["draft"] = {}
            state["response"] = (
                "Okay, I won't create that survey. You can start over any time."
            )
            return state
        # Ambiguous reply – ask again.
        state["response"] = (
            "I still need a yes or no to create the survey above. "
            "Reply **yes** to confirm or **no** to cancel."
        )
        return state

    # Otherwise: extract any new fields from the user's latest message
    # and merge them into the draft.
    new_fields = extract_fields(state["user_query"], draft)
    draft.update({k: v for k, v in new_fields.items() if v})

    # Convenience default: if the user didn't provide a survey date,
    # assume today.
    if "survey_date" not in draft:
        draft["survey_date"] = today_iso()

    state["draft"] = draft
    missing = _missing(draft)
    state["missing_fields"] = missing

    if missing:
        label_list = "\n".join(f"- {FRIENDLY_LABELS[f]}" for f in missing[:5])
        collected = ", ".join(f"{k}={v}" for k, v in draft.items() if v)
        state["response"] = (
            "Got it. So far I have: "
            + (collected or "(nothing yet)")
            + ".\nPlease provide the remaining fields:\n"
            + label_list
            + ("\n... (and more)" if len(missing) > 5 else "")
        )
        return state

    # All required fields collected – propose the create.
    state["pending_action"] = {"action": "create", "payload": dict(draft)}
    state["response"] = (
        "Here is the survey I'll create:\n"
        f"```json\n{json.dumps(draft, indent=2, default=str)}\n```\n"
        "Shall I create it? (yes / no)"
    )
    return state


# --- READ -----------------------------------------------------------------

def read_node(state: AgentState) -> AgentState:
    q = state["user_query"].lower()
    filters = extract_search_filters(state["user_query"])

    if "how many" in q or "count" in q:
        rows = tools.search_surveys(**filters) if filters else tools.list_surveys()
        state["tool_outputs"] = [{"tool": "search_surveys", "result": rows}]
        if filters:
            state["response"] = (
                f"There are {len(rows)} surveys matching {filters}."
            )
        else:
            state["response"] = f"There are {len(rows)} surveys in total."
        return state

    if filters:
        rows = tools.search_surveys(**filters)
        state["tool_outputs"] = [{"tool": "search_surveys", "result": rows}]
        state["response"] = _format_survey_list(rows)
        return state

    rows = tools.list_surveys()
    state["tool_outputs"] = [{"tool": "list_surveys", "result": rows}]
    state["response"] = _format_survey_list(rows)
    return state


# --- UPDATE ---------------------------------------------------------------

_UPDATE_FIELD_PATTERNS = [
    (r"recommendation(?: likelihood)?\s*(?:to|=)\s*([A-Za-z ]+)", "recommendation_likelihood"),
    (r"interest source\s*(?:to|=)\s*([A-Za-z]+)", "interest_source"),
    (r"liked (?:most )?\s*(?:to|=)\s*([A-Za-z ]+)", "liked_most"),
    (r"email\s*(?:to|=)\s*([\w.+-]+@[\w-]+\.[\w.-]+)", "email"),
    (r"phone\s*(?:to|=)\s*([\d\-\s()+]+)", "telephone"),
    (r"city\s*(?:to|=)\s*([A-Za-z ]+)", "city"),
    (r"state\s*(?:to|=)\s*([A-Za-z ]+)", "state"),
]


def _extract_update_fields(text: str) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for pattern, key in _UPDATE_FIELD_PATTERNS:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            value = m.group(1).strip().rstrip(".")
            # Canonicalise controlled values
            from app.llm import _match_option, LIKED_OPTIONS, SOURCE_OPTIONS, REC_OPTIONS
            if key == "liked_most":
                value = _match_option(value, LIKED_OPTIONS) or value
            elif key == "interest_source":
                value = _match_option(value, SOURCE_OPTIONS) or value
            elif key == "recommendation_likelihood":
                value = _match_option(value, REC_OPTIONS) or value
            out[key] = value
    return out


def update_node(state: AgentState) -> AgentState:
    pending = state.get("pending_action")
    if pending and pending.get("action") == "update":
        if state.get("confirmation") is True:
            return state  # handled by tool_exec
        if state.get("confirmation") is False:
            state["pending_action"] = None
            state["response"] = "Update cancelled."
            return state
        state["response"] = (
            "Please reply **yes** to apply the update above, or **no** to cancel."
        )
        return state

    located = _locate_target(state["user_query"])
    target = located.get("target")
    candidates = located.get("candidates") or []

    if target is None and not candidates:
        state["response"] = (
            "I couldn't identify which survey to update. Please say a name "
            "or an id, e.g. _\"Update survey 12 and change interest source to Internet\"_."
        )
        return state

    if target is None and candidates:
        state["candidate_surveys"] = candidates
        state["response"] = (
            "I found multiple surveys that match. Which one do you mean?\n"
            + _format_survey_list(candidates)
            + "\nReply with the id, e.g. `survey 7`."
        )
        return state

    updates = _extract_update_fields(state["user_query"])
    if not updates:
        state["target_survey"] = target
        state["survey_id"] = target.get("id")
        state["response"] = (
            f"Found {_summarize_survey(target)}. "
            "What would you like to change? (e.g. _\"change recommendation to Likely\"_)"
        )
        return state

    state["target_survey"] = target
    state["survey_id"] = target.get("id")
    state["proposed_updates"] = updates
    state["pending_action"] = {
        "action": "update",
        "payload": {"survey_id": target.get("id"), "updates": updates},
    }
    diff = ", ".join(f"{k} → {v}" for k, v in updates.items())
    state["response"] = (
        f"I'll update {_summarize_survey(target)} with: **{diff}**.\n"
        "Shall I apply this update? (yes / no)"
    )
    return state


# --- DELETE ---------------------------------------------------------------

def delete_node(state: AgentState) -> AgentState:
    pending = state.get("pending_action")
    if pending and pending.get("action") == "delete":
        if state.get("confirmation") is True:
            return state  # tool_exec will perform it
        if state.get("confirmation") is False:
            state["pending_action"] = None
            state["response"] = "Okay, I won't delete that survey."
            return state
        state["response"] = (
            "Please reply **yes** to delete the survey above, or **no** to cancel."
        )
        return state

    located = _locate_target(state["user_query"])
    target = located.get("target")
    candidates = located.get("candidates") or []

    if target is None and not candidates:
        state["response"] = (
            "I couldn't find the survey to delete. Please give a name or id, "
            "e.g. _\"Delete survey 102\"_ or _\"Delete Jane Smith's survey\"_."
        )
        return state

    if target is None and candidates:
        state["candidate_surveys"] = candidates
        state["response"] = (
            "I found multiple surveys that match – which one should I delete?\n"
            + _format_survey_list(candidates)
            + "\nReply with the id, e.g. `delete survey 7`."
        )
        return state

    state["target_survey"] = target
    state["survey_id"] = target.get("id")
    state["pending_action"] = {
        "action": "delete",
        "payload": {"survey_id": target.get("id")},
    }
    state["response"] = (
        f"I found {_summarize_survey(target)}.\n"
        "Do you want me to delete this survey? (yes / no)"
    )
    return state


# --- CHAT -----------------------------------------------------------------

def chat_node(state: AgentState) -> AgentState:
    state["response"] = (
        "I'm the AI Survey Assistant. I can **create**, **search**, **update**, and "
        "**delete** student surveys for you. Try:\n"
        "- _\"Create a survey for Jane Smith. She liked dorms and heard about us online.\"_\n"
        "- _\"Show all surveys where students liked campus.\"_\n"
        "- _\"Change John Doe's recommendation to Likely.\"_\n"
        "- _\"Delete survey 3.\"_"
    )
    return state


# --- TOOL EXEC ------------------------------------------------------------

def tool_exec_node(state: AgentState) -> AgentState:
    """Perform the confirmed write action (create/update/delete)."""
    pending = state.get("pending_action") or {}
    action = pending.get("action")
    payload = pending.get("payload") or {}

    try:
        if action == "create":
            row = tools.create_survey(payload)
            state["tool_outputs"].append({"tool": "create_survey", "result": row})
            state["response"] = (
                f"Created survey **#{row.get('id')}** for "
                f"{row.get('first_name')} {row.get('last_name')}."
            )
            state["draft"] = {}
        elif action == "update":
            row = tools.update_survey(
                int(payload["survey_id"]), payload.get("updates") or {}
            )
            state["tool_outputs"].append({"tool": "update_survey", "result": row})
            if isinstance(row, dict) and row.get("error"):
                state["response"] = (
                    f"Could not find survey #{payload['survey_id']} to update."
                )
            else:
                state["response"] = (
                    f"Updated {_summarize_survey(row)}."
                )
        elif action == "delete":
            res = tools.delete_survey(int(payload["survey_id"]))
            state["tool_outputs"].append({"tool": "delete_survey", "result": res})
            if res.get("deleted"):
                state["response"] = (
                    f"Deleted survey #{payload['survey_id']}."
                )
            else:
                state["response"] = (
                    f"Survey #{payload['survey_id']} was not found."
                )
        else:
            state["response"] = "Nothing to execute."
    except Exception as exc:  # pragma: no cover
        state["response"] = f"Tool execution failed: {exc}"
    finally:
        state["pending_action"] = None
        state["target_survey"] = None
        state["proposed_updates"] = {}
        state["confirmation"] = None
    return state


def needs_tool_exec(state: AgentState) -> str:
    pending = state.get("pending_action")
    if pending and state.get("confirmation") is True:
        return "tool_exec"
    return "respond"


def respond_node(state: AgentState) -> AgentState:
    """Final formatter. Ensures we always have a user-facing string."""
    if not state.get("response"):
        state["response"] = "Done."
    # Maintain a lightweight chat history
    history = state.get("history") or []
    history.append({"role": "user", "content": state.get("user_query", "")})
    history.append({"role": "assistant", "content": state["response"]})
    # Cap history length
    state["history"] = history[-20:]
    return state


# ---------------------------------------------------------------------------
# Graph construction
# ---------------------------------------------------------------------------

def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("input", input_node)
    graph.add_node("intent", intent_node)
    graph.add_node("create", create_node)
    graph.add_node("read", read_node)
    graph.add_node("update", update_node)
    graph.add_node("delete", delete_node)
    graph.add_node("chat", chat_node)
    graph.add_node("tool_exec", tool_exec_node)
    graph.add_node("respond", respond_node)

    graph.set_entry_point("input")
    graph.add_edge("input", "intent")

    graph.add_conditional_edges(
        "intent",
        route_intent,
        {
            "create": "create",
            "read": "read",
            "update": "update",
            "delete": "delete",
            "chat": "chat",
        },
    )

    # Read and chat go straight to respond; create/update/delete may execute tools first
    for node in ("create", "update", "delete"):
        graph.add_conditional_edges(
            node,
            needs_tool_exec,
            {"tool_exec": "tool_exec", "respond": "respond"},
        )
    graph.add_edge("read", "respond")
    graph.add_edge("chat", "respond")
    graph.add_edge("tool_exec", "respond")
    graph.add_edge("respond", END)

    return graph.compile()


APP_GRAPH = build_graph()
