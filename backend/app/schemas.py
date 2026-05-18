from typing import Optional
from sqlmodel import SQLModel
from datetime import date

class SurveyCreate(SQLModel):
    first_name: str
    last_name: str
    street_address: str
    city: str
    state: str
    zip_code: str
    telephone: str
    email: str
    survey_date: date
    liked_most: str
    interest_source: str
    recommendation_likelihood: str
    comments: Optional[str] = None

class SurveyUpdate(SQLModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    street_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    telephone: Optional[str] = None
    email: Optional[str] = None
    survey_date: Optional[date] = None
    liked_most: Optional[str] = None
    interest_source: Optional[str] = None
    recommendation_likelihood: Optional[str] = None
    comments: Optional[str] = None