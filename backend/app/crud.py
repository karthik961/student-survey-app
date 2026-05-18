"""Pure CRUD functions for the Student Survey domain.

These helpers centralise all database access so that the FastAPI REST
endpoints and the FastMCP tool layer share exactly the same logic.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlmodel import Session, select

from app.models import Survey


def _to_dict(survey: Survey) -> Dict[str, Any]:
    """Convert a Survey ORM object into a JSON-serialisable dict."""
    data = survey.model_dump() if hasattr(survey, "model_dump") else survey.dict()
    if isinstance(data.get("survey_date"), date):
        data["survey_date"] = data["survey_date"].isoformat()
    return data


def create_survey(session: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Create a new survey row."""
    if isinstance(payload.get("survey_date"), str):
        payload["survey_date"] = date.fromisoformat(payload["survey_date"])
    survey = Survey(**payload)
    session.add(survey)
    session.commit()
    session.refresh(survey)
    return _to_dict(survey)


def list_surveys(session: Session) -> List[Dict[str, Any]]:
    """Return every survey in the database."""
    rows = session.exec(select(Survey)).all()
    return [_to_dict(r) for r in rows]


def get_survey_by_id(session: Session, survey_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a single survey by its primary key."""
    row = session.get(Survey, survey_id)
    return _to_dict(row) if row else None


def _normalise(value: Optional[str]) -> str:
    return (value or "").strip().lower()


def search_surveys(
    session: Session,
    first_name: Optional[str] = None,
    last_name: Optional[str] = None,
    liked_most: Optional[str] = None,
    interest_source: Optional[str] = None,
    recommendation_likelihood: Optional[str] = None,
    city: Optional[str] = None,
    state: Optional[str] = None,
    submitted_within_days: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Search surveys using flexible, case-insensitive substring matching."""
    rows = session.exec(select(Survey)).all()
    results: List[Dict[str, Any]] = []

    cutoff: Optional[date] = None
    if submitted_within_days is not None and submitted_within_days > 0:
        cutoff = date.today() - timedelta(days=submitted_within_days)

    for r in rows:
        if first_name and _normalise(first_name) not in _normalise(r.first_name):
            continue
        if last_name and _normalise(last_name) not in _normalise(r.last_name):
            continue
        if liked_most and _normalise(liked_most) not in _normalise(r.liked_most):
            continue
        if interest_source and _normalise(interest_source) not in _normalise(r.interest_source):
            continue
        if recommendation_likelihood and _normalise(recommendation_likelihood) not in _normalise(
            r.recommendation_likelihood
        ):
            continue
        if city and _normalise(city) not in _normalise(r.city):
            continue
        if state and _normalise(state) not in _normalise(r.state):
            continue
        if cutoff and r.survey_date and r.survey_date < cutoff:
            continue
        results.append(_to_dict(r))

    return results


def update_survey(
    session: Session, survey_id: int, updates: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    """Apply a partial update to an existing survey."""
    row = session.get(Survey, survey_id)
    if not row:
        return None

    if isinstance(updates.get("survey_date"), str):
        updates["survey_date"] = date.fromisoformat(updates["survey_date"])

    for key, value in updates.items():
        if value is not None and hasattr(row, key):
            setattr(row, key, value)

    session.add(row)
    session.commit()
    session.refresh(row)
    return _to_dict(row)


def delete_survey(session: Session, survey_id: int) -> bool:
    """Delete a survey by id. Returns True if a row was deleted."""
    row = session.get(Survey, survey_id)
    if not row:
        return False
    session.delete(row)
    session.commit()
    return True


def count_surveys(
    session: Session, recommendation_likelihood: Optional[str] = None
) -> int:
    """Return a count, optionally filtered by recommendation likelihood."""
    if recommendation_likelihood:
        matches = search_surveys(
            session, recommendation_likelihood=recommendation_likelihood
        )
        return len(matches)
    return len(list_surveys(session))
