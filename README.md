# Student Project Proposal Advisor — Agentic AI System

A multi-agent AI system built with **React + Tailwind CSS**, **FastAPI**, **LangChain + LangGraph**, **RAG (TF-IDF + Keyword Grounding)**, **PyPDF / python-docx / ReportLab**, and **SQLAlchemy (SQLite default / PostgreSQL ready)**.

## Multi-Agent Architecture
1. **Agent 1 — Proposal Analyst**: Extracts objectives, methodology, technologies, missing sections, and technical gaps against departmental guidelines (`GDL-01`..`GDL-05`) and rubric (`RUB-01`..`RUB-06`).
2. **Agent 2 — Feasibility Agent**: Verifies hardware, software, datasets, compute quotas, and budget (`$150` cap) against the live Departmental Resource Catalogue. Never treats unknown resources as available.
3. **Agent 3 — Review Agent**: Audits Agent 1 & 2 findings, reconciles discrepancies, and escalates to **Human-in-the-Loop Mentor Review** whenever critical resource conflicts, unavailable hardware/software, major risks, or agent disagreements occur.
4. **Agent 4 — Proposal Improvement Agent**: Generates a structured revised proposal (SMART objectives, verified stack substitutions, phased implementation plan) and exports **PDF** & **DOCX**.

## Running in VS Code

1. **Open the Project Folder**:
   - In VS Code, click **File -> Open Folder...** and select:
     `C:\Users\mahes\.gemini\antigravity\scratch\student-project-proposal-advisor`
2. **Optional — Configure Gemini or OpenAI API Key**:
   - Copy `backend\.env.example` to `backend\.env` and add your `GEMINI_API_KEY` or `OPENAI_API_KEY`.
   - If left blank, the system runs in **Local Grounded Mode** (`local_grounded`) using the built-in RAG + deterministic 4-agent LangGraph pipeline.
3. **Start Both Servers in VS Code**:
   - Press `Ctrl+Shift+P` -> **Tasks: Run Task** -> **Start Full Stack (Backend + Frontend)**
   - Or open two integrated terminals (`Ctrl+Shift+\``):
     - **Terminal 1 (Backend)**:
       ```powershell
       cd backend
       .venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
       ```
     - **Terminal 2 (Frontend)**:
       ```powershell
       cd frontend
       npm run dev
       ```
4. **Open in Browser**:
   - Frontend: `http://localhost:5173`
   - Backend Swagger API Docs: `http://localhost:8000/docs`

## Demo Credentials
- **Student**: `student@college.edu` / `Student@123`
- **Mentor**: `mentor@college.edu` / `Mentor@123`

## Optional PostgreSQL via Docker
```powershell
docker compose up -d
```
Then set `DATABASE_URL=postgresql+psycopg://advisor:advisor_secret@localhost:5432/proposal_advisor` in `backend\.env`.
