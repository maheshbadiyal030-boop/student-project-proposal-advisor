import io
import re
from typing import Any, Dict, List

from docx import Document as DocxDocument
from pypdf import PdfReader


SECTION_HEADERS = {
    "title": ["title", "project title"],
    "abstract": ["abstract", "summary", "problem statement", "overview"],
    "objectives": ["objectives", "goals", "aims", "project objectives"],
    "methodology": ["methodology", "approach", "system architecture", "proposed method", "implementation"],
    "technologies": ["technologies", "tech stack", "tools", "software", "frameworks"],
    "timeline": ["timeline", "schedule", "milestones", "gantt", "work plan"],
    "expected_outcomes": ["expected outcomes", "outcomes", "deliverables", "results", "evaluation"],
    "requested_resources": ["resources", "requested resources", "hardware", "requirements", "infrastructure"],
    "budget": ["budget", "estimated budget", "cost"],
}


def extract_text_from_bytes(filename: str, content: bytes) -> str:
    lower = filename.lower()
    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip()
    if lower.endswith(".docx"):
        doc = DocxDocument(io.BytesIO(content))
        parts = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        return "\n".join(parts).strip()
    if lower.endswith(".txt") or lower.endswith(".md"):
        return content.decode("utf-8", errors="ignore").strip()
    raise ValueError("Unsupported file format. Please upload a PDF or DOCX file.")


def parse_proposal_sections(raw_text: str, fallback_title: str = "") -> Dict[str, Any]:
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    buckets: Dict[str, List[str]] = {k: [] for k in SECTION_HEADERS}
    current_section: str = "abstract"

    for idx, line in enumerate(lines):
        clean_header = re.sub(r"[:\-\d\.]+", " ", line).strip().lower()
        matched_section = None
        if len(line) <= 65:
            for sec_key, aliases in SECTION_HEADERS.items():
                if any(clean_header == alias or clean_header.startswith(alias + " ") for alias in aliases):
                    matched_section = sec_key
                    break
        if matched_section:
            current_section = matched_section
            # Also capture inline value after colon if present
            if ":" in line:
                after = line.split(":", 1)[1].strip()
                if after:
                    buckets[current_section].append(after)
            continue

        if idx == 0 and not buckets["title"] and len(line) < 140:
            buckets["title"].append(line)
        else:
            buckets[current_section].append(line)

    title = " ".join(buckets["title"]).strip() or fallback_title or "Uploaded Project Proposal"
    abstract = "\n".join(buckets["abstract"]).strip()
    if not abstract and raw_text:
        abstract = raw_text[:600].strip()

    tech_raw = ", ".join(buckets["technologies"])
    technologies = [
        t.strip() for t in re.split(r"[,;\n•\|]+", tech_raw) if len(t.strip()) >= 2
    ]

    res_raw = ", ".join(buckets["requested_resources"])
    requested_resources = [
        r.strip() for r in re.split(r"[,;\n•\|]+", res_raw) if len(r.strip()) >= 2
    ]

    budget_val = None
    budget_text = " ".join(buckets["budget"]) + " " + raw_text
    m = re.search(r"\$\s*([0-9]+(?:\.[0-9]+)?)", budget_text)
    if m:
        try:
            budget_val = float(m.group(1))
        except ValueError:
            budget_val = None

    return {
        "title": title[:280],
        "abstract": abstract,
        "objectives": "\n".join(buckets["objectives"]).strip(),
        "methodology": "\n".join(buckets["methodology"]).strip(),
        "technologies": technologies[:20],
        "timeline": "\n".join(buckets["timeline"]).strip(),
        "expected_outcomes": "\n".join(buckets["expected_outcomes"]).strip(),
        "requested_resources": requested_resources[:20],
        "estimated_budget": budget_val,
        "original_raw_text": raw_text,
    }
