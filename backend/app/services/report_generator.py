import io
from typing import Any, Dict, Optional

from docx import Document as DocxDocument
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _safe(text: Any) -> str:
    s = str(text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return s.replace("\n", "<br/>")


def generate_revised_proposal_pdf(
    proposal: Dict[str, Any],
    assessment: Dict[str, Any],
) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=LETTER, leftMargin=50, rightMargin=50, topMargin=50, bottomMargin=50)
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontSize=17,
        spaceAfter=10,
        textColor=colors.HexColor("#1e293b"),
    )
    h2_style = ParagraphStyle(
        "SectionH2",
        parent=styles["Heading2"],
        fontSize=12,
        spaceBefore=12,
        spaceAfter=4,
        textColor=colors.HexColor("#1d4ed8"),
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["BodyText"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#334155"),
    )

    revised = assessment.get("revised_proposal") or {}
    review = assessment.get("review_report") or {}
    rubric_scores = (assessment.get("rubric_evaluation") or {}).get("scores") or []

    story = []
    story.append(Paragraph(_safe(revised.get("revised_title") or proposal.get("title")), title_style))
    story.append(
        Paragraph(
            f"<b>Status:</b> {_safe(proposal.get('status'))} | "
            f"<b>Original Score:</b> {_safe(review.get('overall_score', 'N/A'))}/100 | "
            f"<b>Projected Revised Score:</b> {_safe(revised.get('projected_score_after_revisions', 'N/A'))}/100",
            body_style,
        )
    )
    story.append(Spacer(1, 10))

    story.append(Paragraph("1. Revised Abstract", h2_style))
    story.append(Paragraph(_safe(revised.get("revised_abstract") or proposal.get("abstract")), body_style))

    story.append(Paragraph("2. SMART Project Objectives", h2_style))
    for idx, obj in enumerate(revised.get("revised_objectives") or [], 1):
        story.append(Paragraph(f"{idx}. {_safe(obj)}", body_style))

    story.append(Paragraph("3. Revised Methodology & Architecture", h2_style))
    story.append(Paragraph(_safe(revised.get("revised_methodology") or proposal.get("methodology")), body_style))

    story.append(Paragraph("4. Resource-Verified Technology Stack", h2_style))
    tech_rows = [["Technology", "Role", "Status", "Catalogue Ref"]]
    for t in revised.get("recommended_tech_stack") or []:
        tech_rows.append(
            [
                _safe(t.get("technology")),
                _safe(t.get("role")),
                _safe(t.get("resource_status")),
                _safe(t.get("catalogue_ref")),
            ]
        )
    if len(tech_rows) > 1:
        tbl = Table(tech_rows, colWidths=[165, 135, 95, 95])
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eff6ff")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tbl)

    story.append(Paragraph("5. Phased Implementation Plan", h2_style))
    plan_rows = [["Phase", "Weeks", "Deliverables", "Validation Checkpoint"]]
    for p in revised.get("implementation_plan") or []:
        plan_rows.append(
            [
                _safe(p.get("phase")),
                _safe(p.get("weeks")),
                _safe(p.get("deliverables")),
                _safe(p.get("validation_checkpoint")),
            ]
        )
    if len(plan_rows) > 1:
        p_tbl = Table(plan_rows, colWidths=[115, 70, 175, 130])
        p_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eff6ff")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(p_tbl)

    story.append(Paragraph("6. Expected Outcomes & Metrics", h2_style))
    for out in revised.get("revised_expected_outcomes") or []:
        story.append(Paragraph(f"• {_safe(out)}", body_style))

    story.append(Paragraph("7. Risk Mitigation Plan", h2_style))
    for risk in revised.get("risk_mitigation_plan") or []:
        story.append(Paragraph(f"• {_safe(risk)}", body_style))

    if rubric_scores:
        story.append(Paragraph("8. Departmental Rubric Assessment Summary", h2_style))
        r_rows = [["Code", "Criterion", "Score", "Rationale"]]
        for r in rubric_scores:
            r_rows.append(
                [
                    _safe(r.get("code")),
                    _safe(r.get("title")),
                    f"{r.get('awarded_points', 0)}/{r.get('max_points', 0)}",
                    _safe(r.get("rationale")),
                ]
            )
        r_tbl = Table(r_rows, colWidths=[55, 145, 60, 230])
        r_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(r_tbl)

    doc.build(story)
    return buffer.getvalue()


def generate_revised_proposal_docx(
    proposal: Dict[str, Any],
    assessment: Dict[str, Any],
) -> bytes:
    revised = assessment.get("revised_proposal") or {}
    review = assessment.get("review_report") or {}

    doc = DocxDocument()
    doc.add_heading(revised.get("revised_title") or proposal.get("title") or "Revised Project Proposal", level=0)
    doc.add_paragraph(
        f"Status: {proposal.get('status')} | Original Evaluation Score: {review.get('overall_score', 'N/A')}/100 | "
        f"Projected Revised Score: {revised.get('projected_score_after_revisions', 'N/A')}/100"
    )

    doc.add_heading("1. Revised Abstract", level=1)
    doc.add_paragraph(revised.get("revised_abstract") or proposal.get("abstract") or "")

    doc.add_heading("2. SMART Objectives", level=1)
    for obj in revised.get("revised_objectives") or []:
        doc.add_paragraph(str(obj), style="List Bullet")

    doc.add_heading("3. Revised Methodology & Architecture", level=1)
    doc.add_paragraph(revised.get("revised_methodology") or proposal.get("methodology") or "")

    doc.add_heading("4. Resource-Verified Technology Stack", level=1)
    for t in revised.get("recommended_tech_stack") or []:
        doc.add_paragraph(
            f"{t.get('technology')} — {t.get('role')} [{t.get('catalogue_ref')} | {t.get('resource_status')}]",
            style="List Bullet",
        )

    doc.add_heading("5. Implementation Plan & Milestones", level=1)
    for p in revised.get("implementation_plan") or []:
        doc.add_paragraph(
            f"{p.get('phase')} ({p.get('weeks')}): {p.get('deliverables')} | Checkpoint: {p.get('validation_checkpoint')}",
            style="List Bullet",
        )

    doc.add_heading("6. Expected Outcomes", level=1)
    for o in revised.get("revised_expected_outcomes") or []:
        doc.add_paragraph(str(o), style="List Bullet")

    doc.add_heading("7. Risk Mitigation Plan", level=1)
    for r in revised.get("risk_mitigation_plan") or []:
        doc.add_paragraph(str(r), style="List Bullet")

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
