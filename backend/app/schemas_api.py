import re
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class UserRegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: str
    password: str = Field(..., min_length=6, max_length=128)
    role: Literal["student", "mentor"] = "student"
    department: str = "Computer Science & Engineering"
    student_id_number: Optional[str] = None

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        val = v.strip().lower()
        if not _EMAIL_RE.match(val):
            raise ValueError("Invalid email address format")
        return val


class UserLoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        val = v.strip().lower()
        if not _EMAIL_RE.match(val):
            raise ValueError("Invalid email address format")
        return val


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str
    department: str
    student_id_number: Optional[str] = None

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ResourceCreateRequest(BaseModel):
    code: str = Field(..., min_length=3, max_length=32)
    name: str = Field(..., min_length=2, max_length=200)
    category: Literal["software", "hardware", "dataset", "compute", "budget"]
    status: Literal["available", "limited", "unavailable"] = "available"
    quantity: str = "1"
    specifications: str = ""
    constraints: str = ""
    cost_limit: Optional[str] = None
    location: str = "Department Lab"
    alternative_suggestions: Optional[str] = None
    keywords: List[str] = Field(default_factory=list)


class ResourceUpdateRequest(BaseModel):
    name: Optional[str] = None
    status: Optional[Literal["available", "limited", "unavailable"]] = None
    quantity: Optional[str] = None
    specifications: Optional[str] = None
    constraints: Optional[str] = None
    cost_limit: Optional[str] = None
    location: Optional[str] = None
    alternative_suggestions: Optional[str] = None
    keywords: Optional[List[str]] = None


class ProposalCreateRequest(BaseModel):
    title: str = Field(..., min_length=4, max_length=300)
    abstract: str = ""
    objectives: str = ""
    methodology: str = ""
    technologies: List[str] = Field(default_factory=list)
    timeline: str = ""
    expected_outcomes: str = ""
    requested_resources: List[str] = Field(default_factory=list)
    estimated_budget: Optional[float] = None
    team_size: int = Field(default=1, ge=1, le=10)
    duration_weeks: int = Field(default=16, ge=2, le=52)
    original_raw_text: str = ""
    original_filename: Optional[str] = None


class MentorDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected", "changes_requested"]
    comments: str = ""
    conditions: str = ""
    conflict_resolution: str = ""


class MentorReviewOut(BaseModel):
    id: int
    proposal_id: int
    mentor_id: int
    mentor_name: Optional[str] = None
    decision: str
    comments: str
    conditions: str
    conflict_resolution: str
    created_at: datetime


class ProposalSummaryOut(BaseModel):
    id: int
    student_id: int
    student_name: Optional[str] = None
    title: str
    status: str
    current_stage: str
    overall_score: Optional[float] = None
    mentor_required: bool = False
    technologies: List[str] = Field(default_factory=list)
    estimated_budget: Optional[float] = None
    created_at: datetime
    updated_at: datetime


class AssessmentOut(BaseModel):
    model_config = {"from_attributes": True}

    agent_mode: str
    requirement_report: Dict[str, Any]
    rubric_evaluation: Dict[str, Any]
    resource_report: Dict[str, Any]
    feasibility_report: Dict[str, Any]
    review_report: Dict[str, Any]
    risk_analysis: Dict[str, Any]
    recommendations: List[Dict[str, Any]]
    revised_proposal: Dict[str, Any]
    agent_trace: List[Dict[str, Any]]
    mentor_required: bool
    conflict_reasons: List[str]
    updated_at: datetime


class ProposalDetailOut(BaseModel):
    id: int
    student_id: int
    student_name: Optional[str] = None
    student_email: Optional[str] = None
    title: str
    abstract: str
    objectives: str
    methodology: str
    technologies: List[str]
    timeline: str
    expected_outcomes: str
    requested_resources: List[str]
    estimated_budget: Optional[float] = None
    team_size: int
    duration_weeks: int
    original_filename: Optional[str] = None
    original_raw_text: str
    status: str
    current_stage: str
    overall_score: Optional[float] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    assessment: Optional[AssessmentOut] = None
    mentor_reviews: List[MentorReviewOut] = Field(default_factory=list)
