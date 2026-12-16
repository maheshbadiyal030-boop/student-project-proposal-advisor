import json
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.agents.graph import execute_proposal_pipeline, resume_proposal_after_mentor_approval
from app.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    require_mentor,
    verify_password,
)
from app.config import UPLOAD_DIR, get_settings
from app.database import SessionLocal, get_db, init_db
from app.knowledge.seed_data import seed_initial_data
from app.models import (
    DepartmentGuideline,
    MentorReview,
    Proposal,
    ProposalAssessment,
    ResourceItem,
    User,
)
from app.schemas_api import (
    MentorDecisionRequest,
    ProposalCreateRequest,
    ProposalDetailOut,
    ProposalSummaryOut,
    ResourceCreateRequest,
    ResourceUpdateRequest,
    TokenResponse,
    UserLoginRequest,
    UserOut,
    UserRegisterRequest,
)
from app.services.doc_parser import extract_text_from_bytes, parse_proposal_sections
from app.services.report_generator import (
    generate_revised_proposal_docx,
    generate_revised_proposal_pdf,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


settings = get_settings()

app = FastAPI(
    title="Student Project Proposal Advisor API",
    version="1.0.0",
    description="Multi-Agent LangGraph & RAG API for Student Project Proposal Evaluation and Improvement",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list + ["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _run_pipeline_background(proposal_id: int) -> None:
    db = SessionLocal()
    try:
        execute_proposal_pipeline(db, proposal_id)
    except Exception as exc:
        prop = db.query(Proposal).filter(Proposal.id == proposal_id).first()
        if prop:
            prop.status = "failed"
            prop.current_stage = "Pipeline Error"
            prop.error_message = str(exc)
            db.commit()
    finally:
        db.close()


def _run_mentor_resume_background(proposal_id: int, feedback: Dict[str, Any]) -> None:
    db = SessionLocal()
    try:
        resume_proposal_after_mentor_approval(db, proposal_id, feedback)
    except Exception as exc:
        prop = db.query(Proposal).filter(Proposal.id == proposal_id).first()
        if prop:
            prop.status = "failed"
            prop.error_message = str(exc)
            db.commit()
    finally:
        db.close()


def _to_summary(p: Proposal) -> ProposalSummaryOut:
    return ProposalSummaryOut(
        id=p.id,
        student_id=p.student_id,
        student_name=p.student.name if p.student else None,
        title=p.title,
        status=p.status,
        current_stage=p.current_stage,
        overall_score=p.overall_score,
        mentor_required=bool(p.assessment.mentor_required) if p.assessment else False,
        technologies=p.technologies or [],
        estimated_budget=p.estimated_budget,
        created_at=p.created_at,
        updated_at=p.updated_at,
    )


def _to_detail(p: Proposal) -> ProposalDetailOut:
    reviews = [
        {
            "id": r.id,
            "proposal_id": r.proposal_id,
            "mentor_id": r.mentor_id,
            "mentor_name": r.mentor.name if r.mentor else None,
            "decision": r.decision,
            "comments": r.comments,
            "conditions": r.conditions,
            "conflict_resolution": r.conflict_resolution,
            "created_at": r.created_at,
        }
        for r in sorted(p.mentor_reviews, key=lambda x: x.created_at, reverse=True)
    ]
    return ProposalDetailOut(
        id=p.id,
        student_id=p.student_id,
        student_name=p.student.name if p.student else None,
        student_email=p.student.email if p.student else None,
        title=p.title,
        abstract=p.abstract,
        objectives=p.objectives,
        methodology=p.methodology,
        technologies=p.technologies or [],
        timeline=p.timeline,
        expected_outcomes=p.expected_outcomes,
        requested_resources=p.requested_resources or [],
        estimated_budget=p.estimated_budget,
        team_size=p.team_size,
        duration_weeks=p.duration_weeks,
        original_filename=p.original_filename,
        original_raw_text=p.original_raw_text,
        status=p.status,
        current_stage=p.current_stage,
        overall_score=p.overall_score,
        error_message=p.error_message,
        created_at=p.created_at,
        updated_at=p.updated_at,
        assessment=p.assessment,
        mentor_reviews=reviews,
    )


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "student-project-proposal-advisor"}


@app.get("/api/system/info")
def system_info():
    s = get_settings()
    return {
        "llm_provider": s.resolved_llm_provider(),
        "database_backend": "postgresql" if "postgresql" in s.database_url else "sqlite",
        "agents": [
            "Agent 1: Proposal Analyst",
            "Agent 2: Feasibility Agent",
            "Agent 3: Review Agent",
            "Agent 4: Proposal Improvement Agent",
        ],
        "rag_engine": "DepartmentKnowledgeRetriever (Hybrid TF-IDF + Keyword Grounding)",
        "hitl_enabled": True,
    }


# ---------------- AUTH ----------------
@app.post("/api/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    user = User(
        name=payload.name.strip(),
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        department=payload.department.strip(),
        student_id_number=payload.student_id_number,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@app.post("/api/auth/login", response_model=TokenResponse)
def login(payload: UserLoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    token = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@app.get("/api/auth/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


# ---------------- CATALOGUE & GUIDELINES ----------------
@app.get("/api/catalogue/resources")
def list_resources(
    category: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    q: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(ResourceItem)
    if category and category != "all":
        query = query.filter(ResourceItem.category == category)
    if status_filter and status_filter != "all":
        query = query.filter(ResourceItem.status == status_filter)
    items = query.order_by(ResourceItem.code).all()
    if q:
        ql = q.lower()
        items = [
            r
            for r in items
            if ql in r.name.lower()
            or ql in r.code.lower()
            or ql in r.specifications.lower()
            or any(ql in kw.lower() for kw in (r.keywords or []))
        ]
    return items


@app.post("/api/catalogue/resources", status_code=status.HTTP_201_CREATED)
def create_resource(
    payload: ResourceCreateRequest,
    _mentor: User = Depends(require_mentor),
    db: Session = Depends(get_db),
):
    if db.query(ResourceItem).filter(ResourceItem.code == payload.code).first():
        raise HTTPException(status_code=400, detail=f"Resource code '{payload.code}' already exists.")
    item = ResourceItem(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.put("/api/catalogue/resources/{resource_id}")
def update_resource(
    resource_id: int,
    payload: ResourceUpdateRequest,
    _mentor: User = Depends(require_mentor),
    db: Session = Depends(get_db),
):
    item = db.query(ResourceItem).filter(ResourceItem.id == resource_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Resource item not found.")
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, val)
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/catalogue/guidelines")
def list_guidelines(db: Session = Depends(get_db)):
    rows = db.query(DepartmentGuideline).order_by(DepartmentGuideline.code).all()
    return {
        "guidelines": [r for r in rows if r.kind == "guideline"],
        "rubric": [r for r in rows if r.kind == "rubric"],
    }


# ---------------- DOCUMENT PARSING & PROPOSALS ----------------
@app.post("/api/proposals/parse-document")
async def parse_uploaded_document(
    file: UploadFile = File(...),
    _user: User = Depends(get_current_user),
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    try:
        raw_text = extract_text_from_bytes(file.filename or "proposal.pdf", content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    parsed = parse_proposal_sections(raw_text, fallback_title=Path(file.filename or "Proposal").stem)
    parsed["original_filename"] = file.filename
    return parsed


@app.post("/api/proposals", response_model=ProposalDetailOut, status_code=status.HTTP_201_CREATED)
def submit_proposal(
    payload: ProposalCreateRequest,
    background_tasks: BackgroundTasks,
    sync: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_text = payload.original_raw_text.strip()
    if not raw_text:
        raw_text = (
            f"Title: {payload.title}\n"
            f"Abstract: {payload.abstract}\n"
            f"Objectives: {payload.objectives}\n"
            f"Methodology: {payload.methodology}\n"
            f"Technologies: {', '.join(payload.technologies)}\n"
            f"Timeline: {payload.timeline}\n"
            f"Expected Outcomes: {payload.expected_outcomes}\n"
            f"Requested Resources: {', '.join(payload.requested_resources)}\n"
            f"Estimated Budget: ${payload.estimated_budget or 0}"
        )

    proposal = Proposal(
        student_id=current_user.id,
        title=payload.title.strip(),
        abstract=payload.abstract.strip(),
        objectives=payload.objectives.strip(),
        methodology=payload.methodology.strip(),
        technologies=payload.technologies,
        timeline=payload.timeline.strip(),
        expected_outcomes=payload.expected_outcomes.strip(),
        requested_resources=payload.requested_resources,
        estimated_budget=payload.estimated_budget,
        team_size=payload.team_size,
        duration_weeks=payload.duration_weeks,
        original_filename=payload.original_filename,
        original_raw_text=raw_text,
        status="analyzing" if not sync else "submitted",
        current_stage="Queued for Proposal Analyst",
    )
    db.add(proposal)
    db.commit()
    db.refresh(proposal)

    if sync:
        execute_proposal_pipeline(db, proposal.id)
        db.refresh(proposal)
    else:
        background_tasks.add_task(_run_pipeline_background, proposal.id)

    return _to_detail(proposal)


@app.post("/api/proposals/upload", response_model=ProposalDetailOut, status_code=status.HTTP_201_CREATED)
async def upload_and_submit_proposal(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title_override: Optional[str] = Form(default=None),
    estimated_budget: Optional[float] = Form(default=None),
    duration_weeks: int = Form(default=16),
    team_size: int = Form(default=1),
    sync: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    try:
        raw_text = extract_text_from_bytes(file.filename or "proposal.pdf", content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    ext = Path(file.filename or "proposal.pdf").suffix
    saved_name = f"{uuid.uuid4().hex}{ext}"
    saved_path = UPLOAD_DIR / saved_name
    saved_path.write_bytes(content)

    parsed = parse_proposal_sections(raw_text, fallback_title=Path(file.filename or "Proposal").stem)

    proposal = Proposal(
        student_id=current_user.id,
        title=(title_override or parsed["title"]).strip(),
        abstract=parsed["abstract"],
        objectives=parsed["objectives"],
        methodology=parsed["methodology"],
        technologies=parsed["technologies"],
        timeline=parsed["timeline"],
        expected_outcomes=parsed["expected_outcomes"],
        requested_resources=parsed["requested_resources"],
        estimated_budget=estimated_budget if estimated_budget is not None else parsed["estimated_budget"],
        team_size=team_size,
        duration_weeks=duration_weeks,
        original_filename=file.filename,
        original_file_path=str(saved_path),
        original_raw_text=raw_text,
        status="analyzing" if not sync else "submitted",
        current_stage="Queued for Proposal Analyst",
    )
    db.add(proposal)
    db.commit()
    db.refresh(proposal)

    if sync:
        execute_proposal_pipeline(db, proposal.id)
        db.refresh(proposal)
    else:
        background_tasks.add_task(_run_pipeline_background, proposal.id)

    return _to_detail(proposal)


@app.get("/api/proposals", response_model=List[ProposalSummaryOut])
def list_proposals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Proposal)
    if current_user.role != "mentor":
        query = query.filter(Proposal.student_id == current_user.id)
    proposals = query.order_by(Proposal.created_at.desc()).all()
    return [_to_summary(p) for p in proposals]


@app.get("/api/proposals/{proposal_id}", response_model=ProposalDetailOut)
def get_proposal(
    proposal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found.")
    if current_user.role != "mentor" and proposal.student_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this proposal.")
    return _to_detail(proposal)


@app.get("/api/proposals/{proposal_id}/status")
def get_proposal_status(
    proposal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found.")
    if current_user.role != "mentor" and proposal.student_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized.")
    assessment = proposal.assessment
    return {
        "proposal_id": proposal.id,
        "status": proposal.status,
        "current_stage": proposal.current_stage,
        "overall_score": proposal.overall_score,
        "error_message": proposal.error_message,
        "mentor_required": bool(assessment.mentor_required) if assessment else False,
        "agent_trace": assessment.agent_trace if assessment else [],
        "updated_at": proposal.updated_at,
    }


@app.put("/api/proposals/{proposal_id}", response_model=ProposalDetailOut)
def update_and_resubmit_proposal(
    proposal_id: int,
    payload: ProposalCreateRequest,
    background_tasks: BackgroundTasks,
    sync: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found.")
    if proposal.student_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the submitting student can update this proposal.")

    proposal.title = payload.title.strip()
    proposal.abstract = payload.abstract.strip()
    proposal.objectives = payload.objectives.strip()
    proposal.methodology = payload.methodology.strip()
    proposal.technologies = payload.technologies
    proposal.timeline = payload.timeline.strip()
    proposal.expected_outcomes = payload.expected_outcomes.strip()
    proposal.requested_resources = payload.requested_resources
    proposal.estimated_budget = payload.estimated_budget
    proposal.team_size = payload.team_size
    proposal.duration_weeks = payload.duration_weeks
    proposal.status = "analyzing"
    proposal.current_stage = "Re-queued for Multi-Agent Analysis"
    db.commit()

    if sync:
        execute_proposal_pipeline(db, proposal.id)
        db.refresh(proposal)
    else:
        background_tasks.add_task(_run_pipeline_background, proposal.id)

    return _to_detail(proposal)


@app.post("/api/proposals/{proposal_id}/reanalyze", response_model=ProposalDetailOut)
def reanalyze_proposal(
    proposal_id: int,
    background_tasks: BackgroundTasks,
    sync: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found.")
    if current_user.role != "mentor" and proposal.student_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized.")
    proposal.status = "analyzing"
    proposal.current_stage = "Re-running Multi-Agent Analysis"
    db.commit()

    if sync:
        execute_proposal_pipeline(db, proposal.id)
        db.refresh(proposal)
    else:
        background_tasks.add_task(_run_pipeline_background, proposal.id)

    return _to_detail(proposal)


@app.get("/api/proposals/{proposal_id}/download/{fmt}")
def download_revised_proposal(
    proposal_id: int,
    fmt: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal or not proposal.assessment:
        raise HTTPException(status_code=404, detail="Proposal assessment not found.")
    if current_user.role != "mentor" and proposal.student_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized.")
    if not proposal.assessment.revised_proposal:
        raise HTTPException(
            status_code=400,
            detail="Revised proposal is not available yet (awaiting mentor approval or processing).",
        )

    prop_dict = {
        "title": proposal.title,
        "abstract": proposal.abstract,
        "methodology": proposal.methodology,
        "status": proposal.status,
    }
    assess_dict = {
        "revised_proposal": proposal.assessment.revised_proposal,
        "review_report": proposal.assessment.review_report,
        "rubric_evaluation": proposal.assessment.rubric_evaluation,
    }

    if fmt.lower() == "pdf":
        data = generate_revised_proposal_pdf(prop_dict, assess_dict)
        return Response(
            content=data,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="revised_proposal_{proposal.id}.pdf"'},
        )
    if fmt.lower() == "docx":
        data = generate_revised_proposal_docx(prop_dict, assess_dict)
        return Response(
            content=data,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f'attachment; filename="revised_proposal_{proposal.id}.docx"'},
        )
    raise HTTPException(status_code=400, detail="Format must be 'pdf' or 'docx'.")


# ---------------- MENTOR HUMAN-IN-THE-LOOP ----------------
@app.get("/api/mentor/queue", response_model=List[ProposalSummaryOut])
def get_mentor_queue(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    _mentor: User = Depends(require_mentor),
    db: Session = Depends(get_db),
):
    query = db.query(Proposal)
    if status_filter and status_filter != "all":
        query = query.filter(Proposal.status == status_filter)
    proposals = query.order_by(Proposal.updated_at.desc()).all()
    # Prioritize awaiting_mentor first
    proposals.sort(key=lambda p: (0 if p.status == "awaiting_mentor" else 1, -p.id))
    return [_to_summary(p) for p in proposals]


@app.post("/api/mentor/proposals/{proposal_id}/decision", response_model=ProposalDetailOut)
def submit_mentor_decision(
    proposal_id: int,
    payload: MentorDecisionRequest,
    background_tasks: BackgroundTasks,
    sync: bool = Query(default=False),
    mentor: User = Depends(require_mentor),
    db: Session = Depends(get_db),
):
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found.")

    review = MentorReview(
        proposal_id=proposal.id,
        mentor_id=mentor.id,
        decision=payload.decision,
        comments=payload.comments.strip(),
        conditions=payload.conditions.strip(),
        conflict_resolution=payload.conflict_resolution.strip(),
    )
    db.add(review)

    if payload.decision == "approved":
        proposal.status = "analyzing"
        proposal.current_stage = "Mentor Approved — Generating Revised Proposal"
        db.commit()
        feedback = {
            "decision": payload.decision,
            "comments": payload.comments,
            "conditions": payload.conditions,
            "conflict_resolution": payload.conflict_resolution,
        }
        if sync:
            resume_proposal_after_mentor_approval(db, proposal.id, feedback)
        else:
            background_tasks.add_task(_run_mentor_resume_background, proposal.id, feedback)
    elif payload.decision == "changes_requested":
        proposal.status = "changes_requested"
        proposal.current_stage = "Mentor Requested Modifications"
        db.commit()
    else:
        proposal.status = "rejected"
        proposal.current_stage = "Rejected by Mentor"
        db.commit()

    db.refresh(proposal)
    return _to_detail(proposal)
