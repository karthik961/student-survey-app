"""FastMCP server exposing the Student Survey CRUD operations as AI tools.

The same tools are invoked by the LangGraph agent service over HTTP
(streamable-http transport) and can be verified locally with the
MCP Inspector (`npx @modelcontextprotocol/inspector`).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastmcp import FastMCP
from sqlmodel import Session

from app import crud
from app.database import engine

mcp = FastMCP(
    name="StudentSurveyTools",
    instructions=(
        "Tools for managing Student Survey records. Use these tools to "
        "create, read, update, delete, and search surveys. All responses "
        "are structured JSON."
    ),
)


def _session() -> Session:
    return Session(engine)


@mcp.tool
def create_survey(
    first_name: str,
    last_name: str,
    street_address: str,
    city: str,
    state: str,
    zip_code: str,
    telephone: str,
    email: str,
    survey_date: str,
    liked_most: str,
    interest_source: str,
    recommendation_likelihood: str,
    comments: Optional[str] = None,
) -> Dict[str, Any]:
    """Create a new Student Survey record.

    Args:
        first_name: Student's first name.
        last_name: Student's last name.
        street_address: Mailing street address.
        city: City name.
        state: Two-letter or full state name.
        zip_code: Postal code.
        telephone: Phone number.
        email: Email address.
        survey_date: ISO date string (YYYY-MM-DD).
        liked_most: What the student liked most
            (Students, Location, Campus, Atmosphere, Dorm Rooms, Sports).
        interest_source: How they learned about the university
            (Friends, Television, Internet, Other).
        recommendation_likelihood: Likelihood of recommending
            (Very Likely, Likely, Neutral, Unlikely, Very Unlikely).
        comments: Optional free-form comments.

    Returns:
        The newly created survey as a JSON object including its `id`.
    """
    payload = {
        "first_name": first_name,
        "last_name": last_name,
        "street_address": street_address,
        "city": city,
        "state": state,
        "zip_code": zip_code,
        "telephone": telephone,
        "email": email,
        "survey_date": survey_date,
        "liked_most": liked_most,
        "interest_source": interest_source,
        "recommendation_likelihood": recommendation_likelihood,
        "comments": comments,
    }
    with _session() as session:
        return crud.create_survey(session, payload)


@mcp.tool
def list_surveys() -> List[Dict[str, Any]]:
    """Return every Student Survey in the database as a JSON list."""
    with _session() as session:
        return crud.list_surveys(session)


@mcp.tool
def get_survey_by_id(survey_id: int) -> Optional[Dict[str, Any]]:
    """Look up a single survey by its numeric id.

    Returns `null` if no survey exists with that id.
    """
    with _session() as session:
        return crud.get_survey_by_id(session, survey_id)


@mcp.tool
def search_surveys(
    first_name: Optional[str] = None,
    last_name: Optional[str] = None,
    liked_most: Optional[str] = None,
    interest_source: Optional[str] = None,
    recommendation_likelihood: Optional[str] = None,
    city: Optional[str] = None,
    state: Optional[str] = None,
    submitted_within_days: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Search surveys using case-insensitive substring filters.

    All arguments are optional. Omitted filters are ignored.

    Args:
        first_name: Partial first-name match.
        last_name: Partial last-name match.
        liked_most: Match on `liked_most` (e.g. "dorm", "campus").
        interest_source: Match on `interest_source` (e.g. "internet").
        recommendation_likelihood: Match recommendation category.
        city: Partial city match.
        state: Partial state match.
        submitted_within_days: If provided, only surveys submitted
            within the last N days are returned.

    Returns:
        List of matching surveys (possibly empty).
    """
    with _session() as session:
        return crud.search_surveys(
            session,
            first_name=first_name,
            last_name=last_name,
            liked_most=liked_most,
            interest_source=interest_source,
            recommendation_likelihood=recommendation_likelihood,
            city=city,
            state=state,
            submitted_within_days=submitted_within_days,
        )


@mcp.tool
def update_survey(survey_id: int, updates: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a partial update to an existing survey.

    Args:
        survey_id: Numeric id of the survey to update.
        updates: Dictionary of fields to overwrite. Only the provided
            keys are changed; omitted fields are preserved.

    Returns:
        The updated survey, or `{"error": "not_found"}` if the id is
        unknown.
    """
    with _session() as session:
        updated = crud.update_survey(session, survey_id, updates or {})
        if updated is None:
            return {"error": "not_found", "survey_id": survey_id}
        return updated


@mcp.tool
def delete_survey(survey_id: int) -> Dict[str, Any]:
    """Delete a survey by id.

    Returns a JSON object with a boolean `deleted` flag.
    """
    with _session() as session:
        ok = crud.delete_survey(session, survey_id)
        return {"deleted": ok, "survey_id": survey_id}


@mcp.tool
def count_surveys(recommendation_likelihood: Optional[str] = None) -> Dict[str, Any]:
    """Count surveys, optionally filtered by `recommendation_likelihood`.

    Example: `count_surveys("Unlikely")` returns the number of students
    who are unlikely to recommend the school.
    """
    with _session() as session:
        return {
            "count": crud.count_surveys(
                session, recommendation_likelihood=recommendation_likelihood
            ),
            "filter": {"recommendation_likelihood": recommendation_likelihood},
        }


mcp_http_app = mcp.http_app(path="/")
