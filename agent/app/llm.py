"""LLM factory with a rule-based fallback.

The agent prefers an OpenAI-backed ChatGPT model for intent
classification and field extraction, but if no API key is available we
fall back to a deterministic rule-based implementation so the whole
workflow still runs in a demo environment.
"""
from __future__ import annotations

import json
import os
import re
from datetime import date
from typing import Any, Dict, List, Optional

try:
    from langchain_openai import ChatOpenAI
    from langchain_core.messages import HumanMessage, SystemMessage
    _HAS_OPENAI = True
except Exception:  # pragma: no cover
    ChatOpenAI = None  # type: ignore[assignment]
    HumanMessage = SystemMessage = None  # type: ignore[assignment]
    _HAS_OPENAI = False


OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


def llm_available() -> bool:
    return _HAS_OPENAI and bool(OPENAI_API_KEY)


def _chat(prompt: str, system: str) -> str:
    """Run a single-turn chat and return the raw string reply."""
    if not llm_available():
        return ""
    model = ChatOpenAI(model=OPENAI_MODEL, api_key=OPENAI_API_KEY, temperature=0)
    messages = [SystemMessage(content=system), HumanMessage(content=prompt)]
    result = model.invoke(messages)
    return (result.content or "").strip()


def _extract_json(text: str) -> Optional[Dict[str, Any]]:
    if not text:
        return None
    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Intent classification
# ---------------------------------------------------------------------------

_INTENT_KEYWORDS = {
    "create": [
        "create", "add", "new survey", "submit a survey", "register",
        "record a survey", "log a survey",
    ],
    "update": [
        "update", "change", "modify", "edit", "set ", "correct",
    ],
    "delete": [
        "delete", "remove", "erase", "drop", "cancel ",
    ],
    "read": [
        "show", "list", "find", "search", "how many", "count", "who",
        "which students", "display", "get ",
    ],
}


def classify_intent_rule_based(text: str) -> str:
    low = (text or "").lower()
    # Check in a priority order: delete > update > create > read
    for intent in ["delete", "update", "create", "read"]:
        for kw in _INTENT_KEYWORDS[intent]:
            if kw in low:
                return intent
    return "chat"


def classify_intent(text: str, confirmation_context: bool = False) -> str:
    """Return one of: create, read, update, delete, chat.

    ``confirmation_context`` is set by the caller when the previous turn
    proposed a write action; in that case a simple yes/no reply must
    not be re-classified.
    """
    if confirmation_context:
        return "chat"

    if not llm_available():
        return classify_intent_rule_based(text)

    system = (
        "You are an intent classifier for a Student Survey assistant. "
        "Return STRICT JSON of the form {\"intent\": \"create|read|update|delete|chat\"}. "
        "Use 'chat' only when the user is greeting or asking a meta question that "
        "does not map to a CRUD action on surveys."
    )
    raw = _chat(text, system)
    data = _extract_json(raw) or {}
    intent = str(data.get("intent", "")).lower()
    if intent in {"create", "read", "update", "delete", "chat"}:
        return intent
    return classify_intent_rule_based(text)


# ---------------------------------------------------------------------------
# Field extraction for Create workflow
# ---------------------------------------------------------------------------

LIKED_OPTIONS = ["Students", "Location", "Campus", "Atmosphere", "Dorm Rooms", "Sports"]
SOURCE_OPTIONS = ["Friends", "Television", "Internet", "Other"]
REC_OPTIONS = ["Very Likely", "Likely", "Neutral", "Unlikely", "Very Unlikely"]

REQUIRED_FIELDS = [
    "first_name",
    "last_name",
    "street_address",
    "city",
    "state",
    "zip_code",
    "telephone",
    "email",
    "survey_date",
    "liked_most",
    "interest_source",
    "recommendation_likelihood",
]


FIELD_EXTRACTION_SYSTEM = """You extract Student Survey fields from natural language.
Return STRICT JSON with any of these keys you can identify from the user's
message. Omit keys you are not confident about. Do not invent values.

Keys and allowed values:
- first_name (string)
- last_name (string)
- street_address (string)
- city (string)
- state (string)
- zip_code (string)
- telephone (string)
- email (string)
- survey_date (YYYY-MM-DD)
- liked_most: one of %s
- interest_source: one of %s
- recommendation_likelihood: one of %s
- comments (string)

Respond with only the JSON object.""" % (LIKED_OPTIONS, SOURCE_OPTIONS, REC_OPTIONS)


_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE_RE = re.compile(r"(\+?\d[\d\-\s().]{7,}\d)")
_ZIP_RE = re.compile(r"\b(\d{5}(?:-\d{4})?)\b")
_DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")


def _match_option(text: str, options: List[str]) -> Optional[str]:
    low = text.lower()
    for opt in options:
        if opt.lower() in low:
            return opt
    # Handle "dorms" → "Dorm Rooms"
    synonyms = {
        "dorm": "Dorm Rooms",
        "dorms": "Dorm Rooms",
        "students": "Students",
        "location": "Location",
        "campus": "Campus",
        "atmosphere": "Atmosphere",
        "sports": "Sports",
        "friends": "Friends",
        "friend": "Friends",
        "tv": "Television",
        "television": "Television",
        "internet": "Internet",
        "online": "Internet",
        "web": "Internet",
        "very likely": "Very Likely",
        "very unlikely": "Very Unlikely",
        "likely": "Likely",
        "unlikely": "Unlikely",
        "neutral": "Neutral",
        "maybe": "Neutral",
    }
    for kw, value in synonyms.items():
        if kw in low and value in options:
            return value
    return None


def extract_fields_rule_based(text: str) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    low = text

    # Extract unambiguous fields first: email, phone, date
    m = _EMAIL_RE.search(low)
    if m:
        out["email"] = m.group(0)
    m = _PHONE_RE.search(low)
    if m:
        out["telephone"] = re.sub(r"[^\d+]", "", m.group(0))
    m = _DATE_RE.search(low)
    if m:
        out["survey_date"] = m.group(0)

    # Parse address BEFORE extracting ZIP to avoid conflicts
    # Standard format: "number street, city, state zip"
    
    # Try full address pattern first: "digits+ word(s), Word(s), STATE zip"
    m = re.search(r"(\d+)\s+([A-Za-z\s'.-]+?),\s*([A-Z][a-zA-Z\s'-]+?),\s*([A-Z]{2})\s+(\d{5})", text)
    if m:
        out["street_address"] = (m.group(1) + " " + m.group(2)).strip()
        out["city"] = m.group(3).strip()
        out["state"] = m.group(4).upper()
        out["zip_code"] = m.group(5)
    else:
        # Try pattern without commas: "number street city, state zip"
        m = re.search(r"(\d+)\s+([A-Za-z\s'.-]+?)\s+([A-Z][a-zA-Z\s'-]+?)\s*,\s*([A-Z]{2})\s+(\d{5})", text)
        if m:
            out["street_address"] = (m.group(1) + " " + m.group(2)).strip()
            out["city"] = m.group(3).strip()
            out["state"] = m.group(4).upper()
            out["zip_code"] = m.group(5)
        else:
            # Try: "number street, city, state" (no zip)
            m = re.search(r"(\d+)\s+([A-Za-z\s'.-]+?),\s*([A-Z][a-zA-Z\s'-]+?),\s*([A-Z]{2})(?:\s|$)", text)
            if m:
                out["street_address"] = (m.group(1) + " " + m.group(2)).strip()
                out["city"] = m.group(3).strip()
                out["state"] = m.group(4).upper()
            else:
                # Try: "number city, state" (minimal)
                m = re.search(r"(\d+)\s+([A-Z][a-zA-Z\s'-]+?),\s*([A-Z]{2})", text)
                if m:
                    out["street_address"] = m.group(1)
                    out["city"] = m.group(2).strip()
                    out["state"] = m.group(3).upper()
                else:
                    # Last resort: just a number for street address
                    m = re.search(r"(?:address|street|at)[\s:]*(\d+)", text, re.IGNORECASE)
                    if m:
                        out["street_address"] = m.group(1)
    
    # Only extract ZIP if we haven't found it via address parsing
    if "zip_code" not in out:
        # Look for explicit "zip" keyword first
        m = re.search(r"(?:zip|postal)[\s:]*(\d{5}(?:-\d{4})?)", text, re.IGNORECASE)
        if m:
            out["zip_code"] = m.group(1)
        else:
            m = _ZIP_RE.search(low)
            if m:
                zip_val = m.group(0)
                # Don't extract ZIP if it's the same as street_address (avoid duplicates)
                if zip_val != out.get("street_address"):
                    # Only treat as ZIP if it's in a ZIP-like position
                    zip_match_pos = low.find(zip_val)
                    before = low[:zip_match_pos]
                    # Check if there are city/state keywords or enough context
                    if re.search(r"(city|state|,\s*[A-Z]{2})", before[-30:], re.IGNORECASE) or len(before) > 30:
                        out["zip_code"] = zip_val

    # Name: "for John Doe" / "survey for Jane Smith"
    m = re.search(r"for\s+([A-Z][a-zA-Z'-]+)\s+([A-Z][a-zA-Z'-]+)", text)
    if m:
        out["first_name"] = m.group(1)
        out["last_name"] = m.group(2)

    liked = _match_option(low, LIKED_OPTIONS)
    if liked:
        out["liked_most"] = liked
    source = _match_option(low, SOURCE_OPTIONS)
    if source:
        out["interest_source"] = source
    rec = _match_option(low, REC_OPTIONS)
    if rec:
        out["recommendation_likelihood"] = rec

    return out


def extract_fields(text: str, existing_draft: Dict[str, Any]) -> Dict[str, Any]:
    """Extract any survey fields present in the user's message."""
    if not llm_available():
        return extract_fields_rule_based(text)

    context = (
        f"Existing draft: {json.dumps(existing_draft or {})}\n"
        f"New user message: {text}\n"
        "Extract any NEW fields supplied in this message."
    )
    raw = _chat(context, FIELD_EXTRACTION_SYSTEM)
    data = _extract_json(raw) or {}
    # Sanitize the LLM's option fields to canonical casing
    if "liked_most" in data:
        fixed = _match_option(str(data["liked_most"]), LIKED_OPTIONS)
        if fixed:
            data["liked_most"] = fixed
    if "interest_source" in data:
        fixed = _match_option(str(data["interest_source"]), SOURCE_OPTIONS)
        if fixed:
            data["interest_source"] = fixed
    if "recommendation_likelihood" in data:
        fixed = _match_option(str(data["recommendation_likelihood"]), REC_OPTIONS)
        if fixed:
            data["recommendation_likelihood"] = fixed
    return data


# ---------------------------------------------------------------------------
# Yes/no confirmation detection
# ---------------------------------------------------------------------------

_YES_WORDS = {"yes", "y", "yeah", "yep", "sure", "ok", "okay", "do it",
              "confirm", "confirmed", "go ahead", "please do", "affirmative"}
_NO_WORDS = {"no", "n", "nope", "cancel", "abort", "stop", "don't", "do not",
             "negative", "not now"}


def parse_confirmation(text: str) -> Optional[bool]:
    low = (text or "").strip().lower()
    if not low:
        return None
    if low in _YES_WORDS or any(low.startswith(w + " ") or low == w for w in _YES_WORDS):
        return True
    if low in _NO_WORDS or any(low.startswith(w + " ") or low == w for w in _NO_WORDS):
        return False
    # Contains strong negation / affirmation
    for w in _NO_WORDS:
        if re.search(rf"\b{re.escape(w)}\b", low):
            return False
    for w in _YES_WORDS:
        if re.search(rf"\b{re.escape(w)}\b", low):
            return True
    return None


# ---------------------------------------------------------------------------
# Light-weight natural-language search filter extraction
# ---------------------------------------------------------------------------

def extract_search_filters(text: str) -> Dict[str, Any]:
    low = (text or "").lower()
    filters: Dict[str, Any] = {}

    liked = _match_option(low, LIKED_OPTIONS)
    if liked:
        filters["liked_most"] = liked
    source = _match_option(low, SOURCE_OPTIONS)
    if source:
        filters["interest_source"] = source
    rec = _match_option(low, REC_OPTIONS)
    if rec:
        filters["recommendation_likelihood"] = rec

    m = re.search(r"for\s+([A-Z][a-zA-Z'-]+)\s+([A-Z][a-zA-Z'-]+)", text)
    if m:
        filters["first_name"] = m.group(1)
        filters["last_name"] = m.group(2)
    else:
        m2 = re.search(r"\b([A-Z][a-zA-Z'-]+)\s+([A-Z][a-zA-Z'-]+)'s\b", text)
        if m2:
            filters["first_name"] = m2.group(1)
            filters["last_name"] = m2.group(2)

    return filters


def today_iso() -> str:
    return date.today().isoformat()
