import asyncio
import io
import os
import tempfile
from pathlib import Path

import httpx
import pytest
from docx import Document as DocxDocument

# Isolate test SQLite DB before importing app
_tmp_dir = tempfile.mkdtemp(prefix="advisor_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(_tmp_dir) / 'test_advisor.db').as_posix()}"
os.environ["LLM_PROVIDER"] = "local_grounded"

from app.database import SessionLocal, init_db  # noqa: E402
from app.knowledge.seed_data import seed_initial_data  # noqa: E402
from app.main import app  # noqa: E402


class SyncASGIClient:
    """Lightweight synchronous wrapper around httpx.AsyncClient(ASGITransport)."""

    def __init__(self, asgi_app):
        self.asgi_app = asgi_app

    def request(self, method: str, url: str, **kwargs) -> httpx.Response:
        async def _call():
            transport = httpx.ASGITransport(app=self.asgi_app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                return await client.request(method, url, **kwargs)

        return asyncio.run(_call())

    def get(self, url: str, **kwargs) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs) -> httpx.Response:
        return self.request("POST", url, **kwargs)


@pytest.fixture(scope="module")
def client():
    init_db()
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    return SyncASGIClient(app)


def _login(client: SyncASGIClient, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_health_and_catalogue(client: SyncASGIClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    g_res = client.get("/api/catalogue/guidelines")
    assert g_res.status_code == 200
    data = g_res.json()
    assert len(data["guidelines"]) >= 5
    assert len(data["rubric"]) == 6
    total_pts = sum(r["max_points"] for r in data["rubric"])
    assert total_pts == 100.0

    r_res = client.get("/api/catalogue/resources")
    assert r_res.status_code == 200
    assert len(r_res.json()) >= 10


def test_feasible_proposal_full_4_agent_pipeline(client: SyncASGIClient):
    student_token = _login(client, "student@college.edu", "Student@123")
    headers = {"Authorization": f"Bearer {student_token}"}

    payload = {
        "title": "Smart Campus Air Quality & Microclimate Analytics Dashboard",
        "abstract": (
            "We propose an IoT and machine learning platform using department ESP32 kits and open weather datasets "
            "to monitor classroom indoor air quality, predict CO2 spikes, and alert facility managers in real time."
        ),
        "objectives": (
            "1. Deploy 3 ESP32 sensor nodes with DHT22 and MQ-135 sensors transmitting MQTT telemetry.\n"
            "2. Train a lightweight Scikit-learn time-series forecasting model achieving RMSE < 45 ppm CO2.\n"
            "3. Build a React + FastAPI dashboard with latency under 300ms and 85% automated test coverage."
        ),
        "methodology": (
            "Step 1: Calibrate ESP32 + MQ-135 nodes using lab reference.\n"
            "Step 2: Ingest telemetry into FastAPI + PostgreSQL/SQLite backend.\n"
            "Step 3: Train Scikit-learn regression models on Kaggle/UCI indoor air quality datasets.\n"
            "Step 4: Visualize forecasts on React + Tailwind dashboard and run unit/integration evaluation."
        ),
        "technologies": ["Python", "FastAPI", "React", "Tailwind CSS", "Scikit-learn", "ESP32"],
        "timeline": "Weeks 1-3: Hardware & Schema; Weeks 4-8: Backend & ML; Weeks 9-12: UI; Weeks 13-16: Testing & Report.",
        "expected_outcomes": "Working prototype, F1/RMSE benchmark report, API docs, and >=80% test coverage.",
        "requested_resources": ["ESP32", "Python", "React", "Kaggle"],
        "estimated_budget": 45.0,
        "team_size": 3,
        "duration_weeks": 16,
    }

    res = client.post("/api/proposals?sync=true", json=payload, headers=headers)
    assert res.status_code == 201, res.text
    detail = res.json()

    assert detail["status"] == "completed"
    assert detail["overall_score"] is not None and detail["overall_score"] > 60
    assert detail["title"] == payload["title"]

    assessment = detail["assessment"]
    assert assessment is not None
    assert assessment["mentor_required"] is False
    assert len(assessment["agent_trace"]) >= 5
    assert assessment["revised_proposal"]["revised_title"] != ""
    assert len(assessment["revised_proposal"]["implementation_plan"]) >= 3

    pdf_res = client.get(f"/api/proposals/{detail['id']}/download/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.content[:4] == b"%PDF"

    docx_res = client.get(f"/api/proposals/{detail['id']}/download/docx", headers=headers)
    assert docx_res.status_code == 200
    assert len(docx_res.content) > 500


def test_resource_conflict_triggers_mentor_hitl_and_blocks_auto_approval(client: SyncASGIClient):
    student_token = _login(client, "student@college.edu", "Student@123")
    mentor_token = _login(client, "mentor@college.edu", "Mentor@123")
    s_headers = {"Authorization": f"Bearer {student_token}"}
    m_headers = {"Authorization": f"Bearer {mentor_token}"}

    forbidden_res = client.get("/api/mentor/queue", headers=s_headers)
    assert forbidden_res.status_code == 403

    conflict_payload = {
        "title": "Autonomous Hospital Surgical Robotic Arm with Quantum Planner",
        "abstract": "Build an autonomous surgical assistant using a 6-DOF robotic arm and private hospital patient EHR records.",
        "objectives": "Control 6-DOF robotic arm in real time.",
        "methodology": "Train foundation model on A100 8-GPU cluster using live hospital patient data.",
        "technologies": ["6-DOF Robotic Arm", "A100", "Quantum Co-Processor X9"],
        "timeline": "16 weeks",
        "expected_outcomes": "Working surgical robot.",
        "requested_resources": ["6-DOF Robotic Arm", "A100", "Quantum Co-Processor X9", "Hospital Patient EHR"],
        "estimated_budget": 450.0,
        "team_size": 2,
        "duration_weeks": 16,
    }

    res = client.post("/api/proposals?sync=true", json=conflict_payload, headers=s_headers)
    assert res.status_code == 201, res.text
    detail = res.json()

    assert detail["status"] == "awaiting_mentor"
    assessment = detail["assessment"]
    assert assessment["mentor_required"] is True
    assert len(assessment["conflict_reasons"]) >= 2
    assert assessment["revised_proposal"] == {}

    checks = {c["requested_item"]: c for c in assessment["resource_report"]["checks"]}
    assert checks["Quantum Co-Processor X9"]["status"] == "unknown"
    assert checks["6-DOF Robotic Arm"]["status"] == "unavailable"

    q_res = client.get("/api/mentor/queue", headers=m_headers)
    assert q_res.status_code == 200
    assert any(p["id"] == detail["id"] and p["status"] == "awaiting_mentor" for p in q_res.json())

    dec_res = client.post(
        f"/api/mentor/proposals/{detail['id']}/decision?sync=true",
        json={
            "decision": "approved",
            "comments": "Approved with mandatory simulation pivot.",
            "conditions": "Use ROS 2 + Gazebo simulation instead of physical UR5e arm, and MIMIC-IV demo instead of hospital EHR.",
            "conflict_resolution": "Budget capped at $100; simulation replaces hardware.",
        },
        headers=m_headers,
    )
    assert dec_res.status_code == 200, dec_res.text
    after = dec_res.json()
    assert after["status"] == "completed"
    assert len(after["mentor_reviews"]) == 1
    assert after["assessment"]["revised_proposal"]["revised_title"] != ""


def test_docx_upload_parsing(client: SyncASGIClient):
    student_token = _login(client, "student@college.edu", "Student@123")
    headers = {"Authorization": f"Bearer {student_token}"}

    doc = DocxDocument()
    doc.add_paragraph("Title: Automated Campus Library Book Recommender")
    doc.add_paragraph("Abstract: A personalized book recommendation engine using collaborative filtering and FastAPI.")
    doc.add_paragraph("Objectives: 1. Achieve Precision@5 >= 0.78 on open Goodbooks dataset. 2. Deploy React web app.")
    doc.add_paragraph("Technologies: Python, FastAPI, React, Scikit-learn, Kaggle")
    doc.add_paragraph("Estimated Budget: $20")
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)

    res = client.post(
        "/api/proposals/parse-document",
        files={"file": ("library_proposal.docx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    parsed = res.json()
    assert "Library Book Recommender" in parsed["title"]
    assert "FastAPI" in parsed["technologies"]
    assert parsed["estimated_budget"] == 20.0
