from sqlalchemy.orm import Session

from app.auth import hash_password
from app.models import DepartmentGuideline, ResourceItem, User


SEED_RESOURCES = [
    {
        "code": "RES-SW-01",
        "name": "Python Data Science & AI Stack (Python 3.11+, PyTorch, Scikit-learn, LangChain, LangGraph, FastAPI)",
        "category": "software",
        "status": "available",
        "quantity": "Unlimited (Open-Source)",
        "specifications": "Python 3.11/3.12, FastAPI, LangChain, LangGraph, PyTorch, TensorFlow, Scikit-learn, OpenCV, PyPDF, python-docx.",
        "constraints": "Must pin dependencies in pyproject.toml or requirements.txt for reproducibility.",
        "cost_limit": "$0 (Open-source)",
        "location": "All Department Labs & Student Workstations",
        "alternative_suggestions": None,
        "keywords": ["python", "fastapi", "pytorch", "tensorflow", "scikit-learn", "langchain", "langgraph", "opencv", "ml", "ai", "nlp", "rag"],
    },
    {
        "code": "RES-SW-02",
        "name": "Full-Stack Web & Database Suite (React, Vite, Tailwind CSS, Node.js, PostgreSQL, MongoDB Community, Docker)",
        "category": "software",
        "status": "available",
        "quantity": "Unlimited (Open-Source / Campus License)",
        "specifications": "React 18+, Tailwind CSS, Node.js 20+, PostgreSQL 16, MongoDB Community 7, SQLite, Docker Desktop (Educational).",
        "constraints": "Containers must run within 8 GB RAM during final lab evaluation.",
        "cost_limit": "$0 (Open-source)",
        "location": "Software Engineering Lab & Personal Laptops",
        "alternative_suggestions": None,
        "keywords": ["react", "tailwind", "html", "css", "javascript", "typescript", "node", "postgresql", "postgres", "mongodb", "sqlite", "docker", "web"],
    },
    {
        "code": "RES-SW-03",
        "name": "MATLAB & Simulink Campus License",
        "category": "software",
        "status": "available",
        "quantity": "50 concurrent campus seats",
        "specifications": "MATLAB R2024a with Signal Processing, Control System, and Image Processing Toolboxes.",
        "constraints": "Requires campus VPN or lab workstation connection for license checkout.",
        "cost_limit": "$0 (Department Campus License)",
        "location": "Signal & Embedded Systems Lab (Room 304)",
        "alternative_suggestions": "Python NumPy/SciPy/Matplotlib for offline portable execution",
        "keywords": ["matlab", "simulink", "signal processing", "control system"],
    },
    {
        "code": "RES-SW-04",
        "name": "Enterprise Proprietary SaaS / Paid Medical & Financial APIs (Bloomberg, Epic EHR, Commercial ArcGIS)",
        "category": "software",
        "status": "unavailable",
        "quantity": "0 licenses",
        "specifications": "Commercial enterprise APIs requiring paid institutional contracts or HIPAA BAA agreements.",
        "constraints": "Not licensed by the department for student capstone projects.",
        "cost_limit": "Not covered",
        "location": "Unavailable",
        "alternative_suggestions": "Use open public equivalents: OpenStreetMap / Leaflet / GeoPandas, Yahoo Finance / AlphaVantage free tier, or synthetic/de-identified FHIR test sandboxes.",
        "keywords": ["bloomberg", "epic", "arcgis", "proprietary api", "commercial license", "hipaa", "paid api"],
    },
    {
        "code": "RES-CMP-01",
        "name": "Department GPU Workstation Cluster (2x NVIDIA RTX 4090, 24 GB VRAM each)",
        "category": "compute",
        "status": "limited",
        "quantity": "2 shared GPU nodes",
        "specifications": "Ubuntu 22.04, 2x RTX 4090 (24 GB VRAM), 128 GB System RAM, 2 TB NVMe SSD.",
        "constraints": "Maximum 20 GPU-hours per team per week via Slurm reservation; jobs > 4 hours require mentor sign-off.",
        "cost_limit": "$0 (Quota-managed)",
        "location": "AI & Vision Lab (Room 210)",
        "alternative_suggestions": "Use quantized models (4-bit/8-bit), LoRA fine-tuning, pre-trained embeddings, or smaller backbones (e.g., DistilBERT, MobileNet, YOLOv8n).",
        "keywords": ["gpu", "rtx", "4090", "cuda", "training", "deep learning", "fine-tuning", "llm", "computer vision", "yolo"],
    },
    {
        "code": "RES-CMP-02",
        "name": "High-Performance Multi-GPU Cluster (NVIDIA A100 / H100 80GB 8-Node)",
        "category": "compute",
        "status": "unavailable",
        "quantity": "0 student slots",
        "specifications": "8x NVIDIA A100 80GB SXM4 cluster.",
        "constraints": "Strictly reserved for externally funded PhD/faculty research grants; unavailable for undergraduate/master's proposals.",
        "cost_limit": "Not available for student projects",
        "location": "Central HPC Datacenter (Restricted)",
        "alternative_suggestions": "Use Department RTX 4090 Cluster (RES-CMP-01) with parameter-efficient fine-tuning (QLoRA), distilled models, or API-based inference.",
        "keywords": ["a100", "h100", "8-gpu", "hpc", "supercomputer", "pretraining", "from scratch llm", "cluster"],
    },
    {
        "code": "RES-CMP-03",
        "name": "LLM & Cloud API Sandbox Credits (Gemini / OpenAI / AWS Academy)",
        "category": "compute",
        "status": "limited",
        "quantity": "1 credit voucher per approved team",
        "specifications": "Gemini API free/educational tier, OpenAI educational sandbox, AWS Academy Learner Lab ($50 credit).",
        "constraints": "Departmental reimbursement/API credit cap is $25 for LLM APIs and $50 for AWS Academy per team.",
        "cost_limit": "$25 LLM API / $50 Cloud",
        "location": "Cloud / Remote API",
        "alternative_suggestions": "Implement response caching, RAG with local TF-IDF/FAISS embeddings, and Gemini Flash / GPT-4o-mini to stay within quota.",
        "keywords": ["gemini", "openai", "gpt", "claude", "aws", "azure", "gcp", "cloud", "api credits", "llm api"],
    },
    {
        "code": "RES-HW-01",
        "name": "IoT Prototyping Kits (ESP32, Arduino Uno, Basic DHT22/Ultrasonic Sensors)",
        "category": "hardware",
        "status": "available",
        "quantity": "15 kits",
        "specifications": "ESP32-WROOM Wi-Fi/BLE boards, Arduino Uno R3, breadboards, DHT22, HC-SR04 ultrasonic, MQ-135 gas sensors.",
        "constraints": "Checked out for maximum 12 weeks; must be returned undamaged before final defense.",
        "cost_limit": "$0 (Lab checkout)",
        "location": "IoT & Embedded Systems Lab (Room 108)",
        "alternative_suggestions": None,
        "keywords": ["esp32", "arduino", "iot", "sensor", "ultrasonic", "dht22", "microcontroller", "mqtt"],
    },
    {
        "code": "RES-HW-02",
        "name": "Edge AI Kits (Raspberry Pi 5 8GB + Coral USB Edge TPU)",
        "category": "hardware",
        "status": "limited",
        "quantity": "3 kits total",
        "specifications": "Raspberry Pi 5 (8 GB RAM), 64 GB SD, Pi Camera v3, Coral Edge TPU.",
        "constraints": "Only 3 kits across entire cohort; requires lab reservation and mentor endorsement if needed concurrently.",
        "cost_limit": "$0 (Lab checkout, scarce)",
        "location": "IoT & Embedded Systems Lab (Room 108)",
        "alternative_suggestions": "Prototype on standard laptop CPU/webcam with ONNX Runtime or TensorFlow Lite before deploying to shared Pi kit.",
        "keywords": ["raspberry pi", "coral", "edge tpu", "edge ai", "pi camera", "jetson"],
    },
    {
        "code": "RES-HW-03",
        "name": "6-DOF Industrial Robotic Arm & Autonomous Rover Platform",
        "category": "hardware",
        "status": "unavailable",
        "quantity": "0 operational units",
        "specifications": "UR5e 6-DOF manipulator and outdoor autonomous rover.",
        "constraints": "Currently undergoing controller repair and safety recertification; unavailable this semester.",
        "cost_limit": "Unavailable",
        "location": "Robotics Lab (Offline for Maintenance)",
        "alternative_suggestions": "Implement and validate control/navigation algorithms in ROS 2 + Gazebo / PyBullet physics simulation.",
        "keywords": ["robotic arm", "6-dof", "ur5", "manipulator", "autonomous rover", "drone", "uav", "lidar"],
    },
    {
        "code": "RES-HW-04",
        "name": "3D LiDAR Scanner & VR/AR Headset (Meta Quest / HoloLens)",
        "category": "hardware",
        "status": "unavailable",
        "quantity": "0 units",
        "specifications": "Velodyne 3D LiDAR and mixed-reality headsets.",
        "constraints": "Not owned by the department.",
        "cost_limit": "Unavailable",
        "location": "Not in Inventory",
        "alternative_suggestions": "Use public LiDAR datasets (KITTI, nuScenes) or WebXR / Three.js browser-based 3D simulation.",
        "keywords": ["lidar", "velodyne", "hololens", "vr headset", "meta quest", "ar glasses", "3d scanner"],
    },
    {
        "code": "RES-DS-01",
        "name": "Open Academic Datasets & Public APIs (Kaggle, HuggingFace, UCI, GitHub, ArXiv, OpenStreetMap)",
        "category": "dataset",
        "status": "available",
        "quantity": "Unlimited",
        "specifications": "Publicly licensed ML/NLP/CV benchmarks, ArXiv API, OpenStreetMap Overpass API, OpenWeather free tier.",
        "constraints": "Must verify dataset license (MIT, Apache, CC-BY) and avoid scraping sites that prohibit automated access.",
        "cost_limit": "$0",
        "location": "Public Online Repositories",
        "alternative_suggestions": None,
        "keywords": ["dataset", "kaggle", "huggingface", "uci", "arxiv", "openstreetmap", "openweather", "weather", "public dataset", "open data", "csv"],
    },
    {
        "code": "RES-DS-02",
        "name": "Restricted Clinical / Patient Hospital EHR Data",
        "category": "dataset",
        "status": "unavailable",
        "quantity": "0 datasets",
        "specifications": "Live hospital patient records / private medical imaging.",
        "constraints": "Prohibited without IRB Ethics Board approval and hospital MOU (takes 6+ months).",
        "cost_limit": "Requires IRB approval",
        "location": "Restricted",
        "alternative_suggestions": "Use de-identified open benchmarks such as MIMIC-IV Demo, PhysioNet, CheXpert sample, or synthetic patient generators.",
        "keywords": ["hospital data", "patient records", "ehr", "clinical trial", "private medical", "phi"],
    },
    {
        "code": "RES-BUD-01",
        "name": "Department Student Project Budget & Procurement Cap",
        "category": "budget",
        "status": "limited",
        "quantity": "$150 max per team",
        "specifications": "Maximum reimbursable hardware/cloud/dataset budget per project team is $150 USD.",
        "constraints": "Any proposal estimating costs above $150 requires formal mentor justification and Head of Department budget sign-off.",
        "cost_limit": "$150 hard standard cap",
        "location": "Department Finance Office",
        "alternative_suggestions": "Replace paid hardware/cloud services with open-source tooling, simulators, and existing lab kits (RES-HW-01, RES-SW-01).",
        "keywords": ["budget", "cost", "funding", "procurement", "purchase", "hardware cost", "cloud bill"],
    },
]


SEED_GUIDELINES = [
    {
        "code": "GDL-01",
        "kind": "guideline",
        "title": "Mandatory Proposal Structure & Completeness",
        "category": "Structure",
        "description": (
            "Every project proposal must explicitly include: (1) Clear Title, (2) Concise Abstract (problem + approach), "
            "(3) 2-5 Measurable Objectives, (4) Technical Methodology & Architecture, (5) Specified Technologies/Tools, "
            "(6) Week-by-Week or Phase-Based Timeline, and (7) Quantifiable Expected Outcomes."
        ),
        "max_points": 0,
        "weight_percent": 0,
        "mandatory": True,
        "keywords": ["title", "abstract", "objectives", "methodology", "technologies", "timeline", "expected outcomes"],
    },
    {
        "code": "GDL-02",
        "kind": "guideline",
        "title": "Duration & Realistic Scope Constraint",
        "category": "Scope & Schedule",
        "description": (
            "Standard capstone/semester projects span 12 to 16 weeks. Projects must define realistic milestones "
            "(Design, Implementation, Integration, Testing/Evaluation, Documentation) achievable by a 1-4 student team."
        ),
        "max_points": 0,
        "weight_percent": 0,
        "mandatory": True,
        "keywords": ["timeline", "weeks", "milestones", "scope", "team size", "schedule"],
    },
    {
        "code": "GDL-03",
        "kind": "guideline",
        "title": "Resource Verification & No Assumed Availability",
        "category": "Resources",
        "description": (
            "All required hardware, software licenses, datasets, and compute must be verified against the official "
            "Departmental Resource Catalogue. Unknown or unlisted resources must NOT be assumed available. "
            "Unavailable resources or budgets exceeding $150 require mentor escalation or substitution with approved alternatives."
        ),
        "max_points": 0,
        "weight_percent": 0,
        "mandatory": True,
        "keywords": ["resource", "hardware", "software", "dataset", "budget", "catalogue", "mentor"],
    },
    {
        "code": "GDL-04",
        "kind": "guideline",
        "title": "Evaluation Metrics & Validation Requirement",
        "category": "Validation",
        "description": (
            "Proposals must specify objective testing and evaluation criteria (e.g., accuracy/F1, latency, unit/integration "
            "test coverage, user study metrics, or benchmark comparisons) rather than vague claims of 'good performance'."
        ),
        "max_points": 0,
        "weight_percent": 0,
        "mandatory": True,
        "keywords": ["testing", "validation", "metrics", "accuracy", "benchmark", "evaluation", "expected outcomes"],
    },
    {
        "code": "GDL-05",
        "kind": "guideline",
        "title": "Data Privacy, Ethics & Licensing Compliance",
        "category": "Ethics & Compliance",
        "description": (
            "Projects involving human data, medical records, surveillance, or scraped content must comply with IRB/privacy "
            "rules and use properly licensed open or synthetic datasets."
        ),
        "max_points": 0,
        "weight_percent": 0,
        "mandatory": True,
        "keywords": ["privacy", "ethics", "irb", "medical", "patient", "license", "security"],
    },
    {
        "code": "RUB-01",
        "kind": "rubric",
        "title": "Problem Definition & Measurable Objectives",
        "category": "Problem & Objectives",
        "description": "Clarity of problem statement, motivation, and 2-5 SMART (Specific, Measurable, Achievable) objectives.",
        "max_points": 20.0,
        "weight_percent": 20.0,
        "mandatory": True,
        "keywords": ["abstract", "problem", "objectives", "measurable"],
    },
    {
        "code": "RUB-02",
        "kind": "rubric",
        "title": "Technical Methodology & System Architecture",
        "category": "Methodology",
        "description": "Depth and soundness of architecture, algorithms, data flow, and concrete technology choices.",
        "max_points": 25.0,
        "weight_percent": 25.0,
        "mandatory": True,
        "keywords": ["methodology", "architecture", "technologies", "algorithm", "pipeline"],
    },
    {
        "code": "RUB-03",
        "kind": "rubric",
        "title": "Resource Alignment & Technical Feasibility",
        "category": "Feasibility",
        "description": "Compatibility with verified departmental hardware, software, compute quotas, datasets, and $150 budget cap.",
        "max_points": 20.0,
        "weight_percent": 20.0,
        "mandatory": True,
        "keywords": ["feasibility", "resources", "budget", "hardware", "compute", "datasets"],
    },
    {
        "code": "RUB-04",
        "kind": "rubric",
        "title": "Project Timeline & Milestone Planning",
        "category": "Timeline",
        "description": "Realistic phased schedule with clear deliverables, buffer for testing, and alignment with 12-16 week term.",
        "max_points": 15.0,
        "weight_percent": 15.0,
        "mandatory": True,
        "keywords": ["timeline", "schedule", "milestones", "phases", "weeks"],
    },
    {
        "code": "RUB-05",
        "kind": "rubric",
        "title": "Expected Outcomes & Validation Plan",
        "category": "Outcomes & Testing",
        "description": "Concrete deliverables, quantifiable evaluation metrics, and clear verification strategy.",
        "max_points": 10.0,
        "weight_percent": 10.0,
        "mandatory": True,
        "keywords": ["outcomes", "deliverables", "metrics", "testing", "validation"],
    },
    {
        "code": "RUB-06",
        "kind": "rubric",
        "title": "Academic Rigor, Novelty & Risk Awareness",
        "category": "Rigor & Ethics",
        "description": "Original contribution, awareness of limitations/risks, and ethical/licensing compliance.",
        "max_points": 10.0,
        "weight_percent": 10.0,
        "mandatory": True,
        "keywords": ["innovation", "novelty", "risk", "ethics", "compliance"],
    },
]


def seed_initial_data(db: Session) -> None:
    if db.query(ResourceItem).count() == 0:
        for item in SEED_RESOURCES:
            db.add(ResourceItem(**item))

    if db.query(DepartmentGuideline).count() == 0:
        for g in SEED_GUIDELINES:
            db.add(DepartmentGuideline(**g))

    if db.query(User).count() == 0:
        db.add(
            User(
                name="Aarav Sharma",
                email="student@college.edu",
                password_hash=hash_password("Student@123"),
                role="student",
                department="Computer Science & Engineering",
                student_id_number="CSE-2026-042",
            )
        )
        db.add(
            User(
                name="Dr. Priya Nair",
                email="mentor@college.edu",
                password_hash=hash_password("Mentor@123"),
                role="mentor",
                department="Computer Science & Engineering",
                student_id_number="FAC-CSE-108",
            )
        )

    db.commit()
