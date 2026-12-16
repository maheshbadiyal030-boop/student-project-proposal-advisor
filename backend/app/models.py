from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="student", nullable=False)  # student | mentor
    department: Mapped[str] = mapped_column(String(120), default="Computer Science & Engineering")
    student_id_number: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    proposals: Mapped[List["Proposal"]] = relationship("Proposal", back_populates="student")
    mentor_reviews: Mapped[List["MentorReview"]] = relationship("MentorReview", back_populates="mentor")


class ResourceItem(Base):
    __tablename__ = "resource_catalogue"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)  # software | hardware | dataset | compute | budget
    status: Mapped[str] = mapped_column(String(32), default="available", nullable=False)  # available | limited | unavailable
    quantity: Mapped[str] = mapped_column(String(100), default="1")
    specifications: Mapped[str] = mapped_column(Text, default="")
    constraints: Mapped[str] = mapped_column(Text, default="")
    cost_limit: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    location: Mapped[str] = mapped_column(String(150), default="Department Lab")
    alternative_suggestions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    keywords: Mapped[List[str]] = mapped_column(JSON, default=list)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class DepartmentGuideline(Base):
    __tablename__ = "department_guidelines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)  # guideline | rubric
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    max_points: Mapped[float] = mapped_column(Float, default=0.0)
    weight_percent: Mapped[float] = mapped_column(Float, default=0.0)
    mandatory: Mapped[bool] = mapped_column(Boolean, default=True)
    keywords: Mapped[List[str]] = mapped_column(JSON, default=list)


class Proposal(Base):
    __tablename__ = "proposals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)

    # Original proposal fields (kept unchanged after submission)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    abstract: Mapped[str] = mapped_column(Text, default="")
    objectives: Mapped[str] = mapped_column(Text, default="")
    methodology: Mapped[str] = mapped_column(Text, default="")
    technologies: Mapped[List[str]] = mapped_column(JSON, default=list)
    timeline: Mapped[str] = mapped_column(Text, default="")
    expected_outcomes: Mapped[str] = mapped_column(Text, default="")
    requested_resources: Mapped[List[str]] = mapped_column(JSON, default=list)
    estimated_budget: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    team_size: Mapped[int] = mapped_column(Integer, default=1)
    duration_weeks: Mapped[int] = mapped_column(Integer, default=16)

    # Original uploaded file metadata & raw extracted text
    original_filename: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    original_file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    original_raw_text: Mapped[str] = mapped_column(Text, default="")

    # Workflow status
    status: Mapped[str] = mapped_column(
        String(40), default="submitted", nullable=False, index=True
    )  # submitted | analyzing | awaiting_mentor | approved | changes_requested | rejected | completed | failed
    current_stage: Mapped[str] = mapped_column(String(80), default="Queued for Analysis")
    overall_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    student: Mapped["User"] = relationship("User", back_populates="proposals")
    assessment: Mapped[Optional["ProposalAssessment"]] = relationship(
        "ProposalAssessment", back_populates="proposal", uselist=False, cascade="all, delete-orphan"
    )
    mentor_reviews: Mapped[List["MentorReview"]] = relationship(
        "MentorReview", back_populates="proposal", cascade="all, delete-orphan"
    )


class ProposalAssessment(Base):
    __tablename__ = "proposal_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id"), unique=True, nullable=False)
    agent_mode: Mapped[str] = mapped_column(String(40), default="local_grounded")

    requirement_report: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    rubric_evaluation: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    resource_report: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    feasibility_report: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    review_report: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    risk_analysis: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    recommendations: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list)
    revised_proposal: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    agent_trace: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list)

    mentor_required: Mapped[bool] = mapped_column(Boolean, default=False)
    conflict_reasons: Mapped[List[str]] = mapped_column(JSON, default=list)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    proposal: Mapped["Proposal"] = relationship("Proposal", back_populates="assessment")


class MentorReview(Base):
    __tablename__ = "mentor_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id"), nullable=False, index=True)
    mentor_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)  # approved | rejected | changes_requested
    comments: Mapped[str] = mapped_column(Text, default="")
    conditions: Mapped[str] = mapped_column(Text, default="")
    conflict_resolution: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    proposal: Mapped["Proposal"] = relationship("Proposal", back_populates="mentor_reviews")
    mentor: Mapped["User"] = relationship("User", back_populates="mentor_reviews")
