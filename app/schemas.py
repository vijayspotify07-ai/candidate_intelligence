from typing import Any, Optional

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    full_name: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ProfileResponse(BaseModel):
    user_id: int
    full_name: str
    email: Optional[str]
    phone: Optional[str]
    location: Optional[str]
    current_title: Optional[str]
    summary: Optional[str]
    education: Any
    experience: Any
    skills: list[str]
    projects: Any
    certifications: list[str]
    career_preferences: Any
    evidence: list[str]
    preferred_roles: list[str]
    completeness_score: float
    missing_fields: list[str] = []


class GapQuestion(BaseModel):
    id: str
    field: str
    prompt: str
    priority: int


class GapAnswerRequest(BaseModel):
    question_id: str
    answer: str


class RoleRecommendation(BaseModel):
    role_id: str
    title: str
    score: float
    reasons: list[str]


class RoleSelectionRequest(BaseModel):
    role_ids: list[str]


class AssessmentStartRequest(BaseModel):
    role_ids: list[str]


class AssessmentAnswerRequest(BaseModel):
    session_id: int
    answer_text: str


class AssessmentQuestion(BaseModel):
    question_id: str
    role_id: str
    question: str
    difficulty: str
    topic: str


class AssessmentResponse(BaseModel):
    session_id: int
    result: str
    score: float
    message: str
    next_question: Optional[AssessmentQuestion] = None
    benchmark: Optional[dict] = None
