from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session

from app import crud
from app.database import create_db_and_tables, get_session
from app.mcp_server import mcp_http_app
from app.schemas import SurveyCreate, SurveyUpdate


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    async with mcp_http_app.lifespan(app):
        yield


app = FastAPI(title="Student Survey API + MCP", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/mcp", mcp_http_app)


@app.get("/")
def root():
    return {"message": "Student Survey API running. MCP tools mounted at /mcp"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/surveys")
def create_survey(survey: SurveyCreate, session: Session = Depends(get_session)):
    payload = survey.model_dump() if hasattr(survey, "model_dump") else survey.dict()
    return crud.create_survey(session, payload)


@app.get("/surveys")
def get_surveys(session: Session = Depends(get_session)):
    return crud.list_surveys(session)


@app.get("/surveys/{survey_id}")
def get_survey(survey_id: int, session: Session = Depends(get_session)):
    row = crud.get_survey_by_id(session, survey_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Not found")
    return row


@app.put("/surveys/{survey_id}")
def update_survey(
    survey_id: int,
    survey_update: SurveyUpdate,
    session: Session = Depends(get_session),
):
    raw = (
        survey_update.model_dump(exclude_unset=True)
        if hasattr(survey_update, "model_dump")
        else survey_update.dict(exclude_unset=True)
    )
    row = crud.update_survey(session, survey_id, raw)
    if row is None:
        raise HTTPException(status_code=404, detail="Not found")
    return row


@app.delete("/surveys/{survey_id}")
def delete_survey(survey_id: int, session: Session = Depends(get_session)):
    ok = crud.delete_survey(session, survey_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Not found")
    return {"message": "Deleted successfully"}
