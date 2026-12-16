import io
import os
import tempfile
from pathlib import Path

import pytest
from docx import Document as DocxDocument
from fastapi import BackgroundTasks, HTTPException
from starlette.datastructures import UploadFile

# Isolate test SQLite DB before importing app
_tmp_dir = tempfile.mkdtemp(prefix="advisor_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(_tmp_dir) / 'test_advisor.db').as_posix()}"
os.environ["LLM_PROVIDER"] = "local_grounded"

from app.database import SessionLocal, init_db  # noqa: E402
from app.knowledge.seed_data import seed_initial_data  # noqa: E402
from app.main import (  # noqa: E402
    download_revised_proposal,
    get_mentor_queue,
    get_proposal,
    health_check,
    list_guidelines,
    list_resources,
    login,
    require_mentor,
    submit_mentor_decision,
    submit_proposal,
)
from app.models import User  # noqa: E402
from app.schemas_api import (  # noqa: E402
    MentorDecisionRequest,
    ProposalCreateRequest,
    UserLoginRequest,
)
from app.services.doc_parser import extract_text_from_bytes, parse_proposal_sections  # noqa: E402


@pytest.fixture(scope="module")
def db_session():
    init_db()
    db = SessionLocal()
    seed_initial_data(db)
    try:
        yield db
    finally:
        db.close()


def test_health_and_catalogue(db_session):
    assert health_check()["status"] == "ok"

    g_data = list_guidelines(db=db_session)
    assert len(g_data["guidelines"]) >= 5
    assert len(g_data["rubric"]) == 6
    assert sum(r.max_points for r in g_data["rubric"]) == 100.0

    resources = list_resources(category=None, status_filter=None, q=None, db=db_session)
    assert len(resources) >= 10


def test_feasible_proposal_full_4_agent_pipeline(db_session):
    auth = login(UserLoginRequest(email="student@college.edu", password="Student@123"), db=db_session)
    assert auth.access_token
    student = db_session.query(User).filter(User.email == "student@college.edu").first()

    payload = ProposalCreateRequest(
        title="Smart Campus Air Quality & Microclimate Analytics Dashboard",
        abstract=(
            "We propose an IoT and machine learning platform using department ESP32 kits and open weather datasets "
            "to monitor classroom indoor air quality, predict CO2 spikes, and alert facility managers in real time."
        ),
        objectives=(
            "1. Deploy 3 ESP32 sensor nodes with DHT22 and MQ-135 sensors transmitting MQTT telemetry.\n"
            "2. Train a lightweight Scikit-learn time-series forecasting model achieving RMSE < 45 ppm CO2.\n"
            "3. Build a React + FastAPI dashboard with latency under 300ms and 85% automated test coverage."
        ),
        methodology=(
            "Step 1: Calibrate ESP32 + MQ-135 nodes using lab reference.\n"
            "Step 2: Ingest telemetry into FastAPI + PostgreSQL/SQLite backend.\n"
            "Step 3: Train Scikit-learn regression models on Kaggle/UCI indoor air quality datasets.\n"
            "Step 4: Visualize forecasts on React + Tailwind dashboard and run unit/integration evaluation."
        ),
        technologies=["Python", "FastAPI", "React", "Tailwind CSS", "Scikit-learn", "ESP32"],
        timeline="Weeks 1-3: Hardware & Schema; Weeks 4-8: Backend & ML; Weeks 9-12: UI; Weeks 13-16: Testing & Report.",
        expected_outcomes="Working prototype, F1/RMSE benchmark report, API docs, and >=80% test coverage.",
        requested_resources=["ESP32", "Python", "React", "Kaggle"],
        estimated_budget=45.0,
        team_size=3,
        duration_weeks=16,
    )

    detail = submit_proposal(
        payload=payload,
        background_tasks=BackgroundTasks(),
        sync=True,
        current_user=student,
        db=db_session,
    )

    assert detail.status == "completed"
    assert detail.overall_score is not None and detail.overall_score > 60
    assert detail.title == payload.title

    fetched = get_proposal(proposal_id=detail.id, current_user=student, db=db_session)
    assert fetched.assessment is not None
    assert fetched.assessment.mentor_required is False
    assert len(fetched.assessment.agent_trace) >= 5
    assert fetched.assessment.revised_proposal["revised_title"] != ""
    assert len(fetched.assessment.revised_proposal["implementation_plan"]) >= 3

    pdf_resp = download_revised_proposal(proposal_id=detail.id, fmt="pdf", current_user=student, db=db_session)
    assert pdf_resp.body[:4] == b"%PDF"

    docx_resp = download_revised_proposal(proposal_id=detail.id, fmt="docx", current_user=student, db=db_session)
    assert len(docx_resp.body) > 500


def test_resource_conflict_triggers_mentor_hitl_and_blocks_auto_approval(db_session):
    student = db_session.query(User).filter(User.email == "student@college.edu").first()
    mentor = db_session.query(User).filter(User.email == "mentor@college.edu").first()

    with pytest.raises(HTTPException) as exc_info:
        require_mentor(current_user=student)
    assert exc_info.value.status_code == 403

    conflict_payload = ProposalCreateRequest(
        title="Autonomous Hospital Surgical Robotic Arm with Quantum Planner",
        abstract="Build an autonomous surgical assistant using a 6-DOF robotic arm and private hospital patient EHR records.",
        objectives="Control 6-DOF robotic arm in real time.",
        methodology="Train foundation model on A100 8-GPU cluster using live hospital patient data.",
        technologies=["6-DOF Robotic Arm", "A100", "Quantum Co-Processor X9"],
        timeline="16 weeks",
        expected_outcomes="Working surgical robot.",
        requested_resources=["6-DOF Robotic Arm", "A100", "Quantum Co-Processor X9", "Hospital Patient EHR"],
        estimated_budget=450.0,
        team_size=2,
        duration_weeks=16,
    )

    detail = submit_proposal(
        payload=conflict_payload,
        background_tasks=BackgroundTasks(),
        sync=True,
        current_user=student,
        db=db_session,
    )

    assert detail.status == "awaiting_mentor"
    assert detail.assessment is not None
    assert detail.assessment.mentor_required is True
    assert len(detail.assessment.conflict_reasons) >= 2
    assert detail.assessment.revised_proposal == {}

    checks = {c["requested_item"]: c for c in detail.assessment.resource_report["checks"]}
    assert checks["Quantum Co-Processor X9"]["status"] == "unknown"
    assert checks["6-DOF Robotic Arm"]["status"] == "unavailable"

    queue = get_mentor_queue(status_filter="all", _mentor=mentor, db=db_session)
    assert any(p.id == detail.id and p.status == "awaiting_mentor" for p in queue)

    after = submit_mentor_decision(
        proposal_id=detail.id,
        payload=MentorDecisionRequest(
            decision="approved",
            comments="Approved with mandatory simulation pivot.",
            conditions="Use ROS 2 + Gazebo simulation instead of physical UR5e arm, and MIMIC-IV demo instead of hospital EHR.",
            conflict_resolution="Budget capped at $100; simulation replaces hardware.",
        ),
        background_tasks=BackgroundTasks(),
        sync=True,
        mentor=mentor,
        db=db_session,
    )
    assert after.status == "completed"
    assert len(after.mentor_reviews) == 1
    assert after.assessment.revised_proposal["revised_title"] != ""


def test_docx_upload_parsing():
    doc = DocxDocument()
    doc.add_paragraph("Title: Automated Campus Library Book Recommender")
    doc.add_paragraph("Abstract: A personalized book recommendation engine using collaborative filtering and FastAPI.")
    doc.add_paragraph("Objectives: 1. Achieve Precision@5 >= 0.78 on open Goodbooks dataset. 2. Deploy React web app.")
    doc.add_paragraph("Technologies: Python, FastAPI, React, Scikit-learn, Kaggle")
    doc.add_paragraph("Estimated Budget: $20")
    buf = io.BytesIO()
    doc.save(buf)

    raw_text = extract_text_from_bytes("library_proposal.docx", buf.getvalue())
    parsed = parse_proposal_sections(raw_text, fallback_title="library_proposal")
    assert "Library Book Recommender" in parsed["title"]
    assert "FastAPI" in parsed["technologies"]
    assert parsed["estimated_budget"] == 20.0
