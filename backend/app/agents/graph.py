import json
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.agents.local_engine import (
    run_local_feasibility_agent,
    run_local_proposal_analyst,
    run_local_proposal_improvement,
    run_local_review_agent,
)
from app.agents.prompts import (
    FEASIBILITY_AGENT_PROMPT,
    PROPOSAL_ANALYST_PROMPT,
    PROPOSAL_IMPROVEMENT_PROMPT,
    REVIEW_AGENT_PROMPT,
)
from app.agents.schemas import (
    FeasibilityReport,
    ProposalGraphState,
    RequirementReport,
    ReviewReport,
    RevisedProposal,
)
from app.config import get_settings
from app.models import DepartmentGuideline, Proposal, ProposalAssessment, ResourceItem
from app.rag.retriever import DepartmentKnowledgeRetriever


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _build_llm():
    settings = get_settings()
    provider = settings.resolved_llm_provider()
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.gemini_api_key,
            temperature=0.1,
        ), "gemini"
    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            temperature=0.1,
        ), "openai"
    return None, "local_grounded"


def _trace_event(
    agent: str,
    action: str,
    status: str,
    summary: str,
    citations: Optional[List[str]] = None,
    payload_preview: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    return {
        "timestamp": _now_iso(),
        "agent": agent,
        "action": action,
        "status": status,
        "summary": summary,
        "citations": citations or [],
        "payload_preview": payload_preview or {},
    }


def _invoke_structured_llm(llm, schema_cls, system_prompt: str, user_payload: str):
    structured_llm = llm.with_structured_output(schema_cls)
    return structured_llm.invoke(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_payload},
        ]
    )


def build_proposal_workflow_graph(
    progress_callback: Optional[Callable[[str, List[Dict[str, Any]]], None]] = None,
):
    llm, agent_mode = _build_llm()

    def _emit(stage: str, trace: List[Dict[str, Any]]):
        if progress_callback:
            progress_callback(stage, trace)

    def proposal_analyst_node(state: ProposalGraphState) -> Dict[str, Any]:
        proposal = state["proposal_data"]
        guidelines = state["guideline_definitions"]
        rubric = state["rubric_definitions"]
        trace = list(state.get("agent_trace") or [])

        critique = None
        if state.get("review_report"):
            critique = state["review_report"].get("disagreement_details")

        report: Optional[RequirementReport] = None
        used_mode = agent_mode
        if llm is not None:
            try:
                user_msg = (
                    f"PROPOSAL DATA:\n{json.dumps(proposal, indent=2)}\n\n"
                    f"DEPARTMENTAL GUIDELINES & RUBRIC (RAG CONTEXT):\n{state['retrieved_guidelines_context']}\n\n"
                    f"ALL RUBRIC DEFINITIONS:\n{json.dumps(rubric, indent=2)}\n"
                    + (f"\nREVIEW CRITIQUE TO ADDRESS:\n{critique}\n" if critique else "")
                )
                report = _invoke_structured_llm(llm, RequirementReport, PROPOSAL_ANALYST_PROMPT, user_msg)
            except Exception as exc:
                trace.append(
                    _trace_event(
                        "Proposal Analyst",
                        "LLM Fallback",
                        "warning",
                        f"External LLM call failed ({type(exc).__name__}); using grounded RAG analyzer.",
                    )
                )
                used_mode = "local_grounded"

        if report is None:
            report = run_local_proposal_analyst(proposal, guidelines, rubric, critique_note=critique)

        report_dict = report.model_dump()
        trace.append(
            _trace_event(
                "Proposal Analyst",
                "Requirement & Rubric Extraction",
                "completed",
                f"Extracted {len(report.extracted_objectives)} objectives, {len(report.missing_information)} missing items, completion {report.requirement_completion_percent}%.",
                citations=report.guideline_citations,
                payload_preview={
                    "completion_percent": report.requirement_completion_percent,
                    "missing_count": len(report.missing_information),
                    "gaps_count": len(report.technical_gaps),
                },
            )
        )
        _emit("Feasibility Agent Checking Resources", trace)
        return {
            "requirement_report": report_dict,
            "agent_trace": trace,
            "agent_mode": used_mode,
        }

    def feasibility_agent_node(state: ProposalGraphState) -> Dict[str, Any]:
        proposal = state["proposal_data"]
        req_report = RequirementReport(**state["requirement_report"])
        catalogue = state["resource_catalogue"]
        trace = list(state.get("agent_trace") or [])

        report: Optional[FeasibilityReport] = None
        if llm is not None and state.get("agent_mode") != "local_grounded":
            try:
                user_msg = (
                    f"PROPOSAL DATA:\n{json.dumps(proposal, indent=2)}\n\n"
                    f"PROPOSAL ANALYST REPORT:\n{json.dumps(state['requirement_report'], indent=2)}\n\n"
                    f"DEPARTMENTAL RESOURCE CATALOGUE (ONLY SOURCE OF TRUTH):\n{json.dumps(catalogue, indent=2)}\n"
                )
                report = _invoke_structured_llm(llm, FeasibilityReport, FEASIBILITY_AGENT_PROMPT, user_msg)
            except Exception as exc:
                trace.append(
                    _trace_event(
                        "Feasibility Agent",
                        "LLM Fallback",
                        "warning",
                        f"External LLM call failed ({type(exc).__name__}); using grounded catalogue checker.",
                    )
                )

        if report is None:
            report = run_local_feasibility_agent(proposal, req_report, catalogue)

        report_dict = report.model_dump()
        trace.append(
            _trace_event(
                "Feasibility Agent",
                "Catalogue Verification & Risk Check",
                "completed",
                f"Feasibility: {report.technical_feasibility_rating} | Complexity: {report.complexity_level} | Conflicts: {len(report.conflict_reasons)}.",
                citations=report.catalogue_citations,
                payload_preview={
                    "rating": report.technical_feasibility_rating,
                    "critical_conflict": report.has_critical_resource_conflict,
                    "major_risk": report.has_major_implementation_risk,
                    "checked_resources": len(report.resource_checks),
                },
            )
        )
        _emit("Review Agent Auditing Findings", trace)
        return {
            "feasibility_report": report_dict,
            "agent_trace": trace,
        }

    def review_agent_node(state: ProposalGraphState) -> Dict[str, Any]:
        req_report = RequirementReport(**state["requirement_report"])
        feas_report = FeasibilityReport(**state["feasibility_report"])
        loop_count = int(state.get("revision_loop_count") or 0)
        trace = list(state.get("agent_trace") or [])

        report: Optional[ReviewReport] = None
        if llm is not None and state.get("agent_mode") != "local_grounded":
            try:
                user_msg = (
                    f"REVISION LOOP COUNT: {loop_count}\n\n"
                    f"GUIDELINES & RUBRIC:\n{state['retrieved_guidelines_context']}\n\n"
                    f"AGENT 1 (PROPOSAL ANALYST) REPORT:\n{json.dumps(state['requirement_report'], indent=2)}\n\n"
                    f"AGENT 2 (FEASIBILITY AGENT) REPORT:\n{json.dumps(state['feasibility_report'], indent=2)}\n"
                )
                report = _invoke_structured_llm(llm, ReviewReport, REVIEW_AGENT_PROMPT, user_msg)
            except Exception as exc:
                trace.append(
                    _trace_event(
                        "Review Agent",
                        "LLM Fallback",
                        "warning",
                        f"External LLM call failed ({type(exc).__name__}); using grounded audit rules.",
                    )
                )

        if report is None:
            report = run_local_review_agent(req_report, feas_report, revision_loop_count=loop_count)

        # Enforce safety invariant: never auto-approve when a critical resource conflict or major risk exists
        if feas_report.has_critical_resource_conflict or feas_report.has_major_implementation_risk:
            if report.review_decision == "approved_for_improvement":
                report.mentor_review_required = True
                report.review_decision = "escalate_to_mentor"
                for reason in feas_report.conflict_reasons:
                    if reason not in report.mentor_trigger_reasons:
                        report.mentor_trigger_reasons.append(reason)

        report_dict = report.model_dump()
        next_loop = loop_count + (1 if report.review_decision == "needs_agent_revision" else 0)

        trace.append(
            _trace_event(
                "Review Agent",
                "Cross-Agent Verification",
                "completed" if not report.mentor_review_required else "escalated",
                report.review_summary,
                citations=list(set(req_report.guideline_citations + feas_report.catalogue_citations)),
                payload_preview={
                    "decision": report.review_decision,
                    "overall_score": report.overall_score,
                    "mentor_required": report.mentor_review_required,
                },
            )
        )

        if report.review_decision == "needs_agent_revision":
            _emit("Reconciling Agent Findings", trace)
        elif report.mentor_review_required:
            _emit("Awaiting Mentor Review (Conflict Detected)", trace)
        else:
            _emit("Proposal Improvement Agent Rewriting Proposal", trace)

        return {
            "review_report": report_dict,
            "revision_loop_count": next_loop,
            "agent_trace": trace,
            "final_status": "awaiting_mentor" if report.mentor_review_required else "improving",
        }

    def proposal_improvement_node(state: ProposalGraphState) -> Dict[str, Any]:
        proposal = state["proposal_data"]
        req_report = RequirementReport(**state["requirement_report"])
        feas_report = FeasibilityReport(**state["feasibility_report"])
        review_report = ReviewReport(**state["review_report"])
        catalogue = state["resource_catalogue"]
        mentor_feedback = state.get("mentor_feedback")
        trace = list(state.get("agent_trace") or [])

        revised: Optional[RevisedProposal] = None
        if llm is not None and state.get("agent_mode") != "local_grounded":
            try:
                user_msg = (
                    f"ORIGINAL PROPOSAL (DO NOT ALTER ORIGINAL):\n{json.dumps(proposal, indent=2)}\n\n"
                    f"REQUIREMENT REPORT:\n{json.dumps(state['requirement_report'], indent=2)}\n\n"
                    f"FEASIBILITY REPORT:\n{json.dumps(state['feasibility_report'], indent=2)}\n\n"
                    f"REVIEW REPORT:\n{json.dumps(state['review_report'], indent=2)}\n\n"
                    f"VERIFIED RESOURCE CATALOGUE:\n{json.dumps(catalogue, indent=2)}\n\n"
                    f"MENTOR FEEDBACK:\n{json.dumps(mentor_feedback or {}, indent=2)}\n"
                )
                revised = _invoke_structured_llm(llm, RevisedProposal, PROPOSAL_IMPROVEMENT_PROMPT, user_msg)
            except Exception as exc:
                trace.append(
                    _trace_event(
                        "Proposal Improvement Agent",
                        "LLM Fallback",
                        "warning",
                        f"External LLM call failed ({type(exc).__name__}); using grounded proposal generator.",
                    )
                )

        if revised is None:
            revised = run_local_proposal_improvement(
                proposal,
                req_report,
                feas_report,
                review_report,
                catalogue,
                mentor_feedback=mentor_feedback,
            )

        trace.append(
            _trace_event(
                "Proposal Improvement Agent",
                "Revised Proposal Generation",
                "completed",
                f"Generated revised proposal '{revised.revised_title}' (projected score: {revised.projected_score_after_revisions}/100).",
                citations=feas_report.catalogue_citations,
                payload_preview={
                    "projected_score": revised.projected_score_after_revisions,
                    "phases": len(revised.implementation_plan),
                    "tech_stack_items": len(revised.recommended_tech_stack),
                },
            )
        )
        _emit("Completed", trace)
        return {
            "revised_proposal": revised.model_dump(),
            "agent_trace": trace,
            "final_status": "completed",
        }

    def route_after_review(state: ProposalGraphState) -> str:
        review = state.get("review_report") or {}
        decision = review.get("review_decision")
        if decision == "needs_agent_revision" and int(state.get("revision_loop_count") or 0) <= 1:
            return "proposal_analyst"
        if decision == "escalate_to_mentor" or review.get("mentor_review_required"):
            return END
        return "proposal_improvement"

    graph = StateGraph(ProposalGraphState)
    graph.add_node("proposal_analyst", proposal_analyst_node)
    graph.add_node("feasibility_agent", feasibility_agent_node)
    graph.add_node("review_agent", review_agent_node)
    graph.add_node("proposal_improvement", proposal_improvement_node)

    graph.set_entry_point("proposal_analyst")
    graph.add_edge("proposal_analyst", "feasibility_agent")
    graph.add_edge("feasibility_agent", "review_agent")
    graph.add_conditional_edges(
        "review_agent",
        route_after_review,
        {
            "proposal_analyst": "proposal_analyst",
            "proposal_improvement": "proposal_improvement",
            END: END,
        },
    )
    graph.add_edge("proposal_improvement", END)

    return graph.compile()


def _serialize_proposal(proposal: Proposal) -> Dict[str, Any]:
    return {
        "id": proposal.id,
        "title": proposal.title,
        "abstract": proposal.abstract,
        "objectives": proposal.objectives,
        "methodology": proposal.methodology,
        "technologies": proposal.technologies or [],
        "timeline": proposal.timeline,
        "expected_outcomes": proposal.expected_outcomes,
        "requested_resources": proposal.requested_resources or [],
        "estimated_budget": proposal.estimated_budget,
        "team_size": proposal.team_size,
        "duration_weeks": proposal.duration_weeks,
        "original_filename": proposal.original_filename,
    }


def _build_initial_state(db: Session, proposal: Proposal) -> ProposalGraphState:
    retriever = DepartmentKnowledgeRetriever(db)
    proposal_dict = _serialize_proposal(proposal)
    query = (
        f"{proposal.title} {proposal.abstract} {proposal.methodology} "
        f"{' '.join(proposal.technologies or [])} {' '.join(proposal.requested_resources or [])}"
    )
    gdl_ev = retriever.retrieve(query, top_k=12, kinds=["guideline", "rubric"])
    res_ev = retriever.retrieve(query, top_k=14, kinds=["resource"])

    guidelines = [
        {
            "code": g.code,
            "kind": g.kind,
            "title": g.title,
            "category": g.category,
            "description": g.description,
            "mandatory": g.mandatory,
        }
        for g in retriever.get_all_guidelines()
    ]
    rubric = [
        {
            "code": r.code,
            "title": r.title,
            "category": r.category,
            "description": r.description,
            "max_points": r.max_points,
            "weight_percent": r.weight_percent,
        }
        for r in retriever.get_all_rubric_criteria()
    ]
    catalogue = [
        {
            "code": r.code,
            "name": r.name,
            "category": r.category,
            "status": r.status,
            "quantity": r.quantity,
            "specifications": r.specifications,
            "constraints": r.constraints,
            "cost_limit": r.cost_limit,
            "alternative_suggestions": r.alternative_suggestions,
            "keywords": r.keywords or [],
        }
        for r in retriever.get_all_resources()
    ]

    return {
        "proposal_id": proposal.id,
        "proposal_data": proposal_dict,
        "retrieved_guidelines_context": retriever.format_context_block(gdl_ev),
        "retrieved_resources_context": retriever.format_context_block(res_ev),
        "guideline_definitions": guidelines,
        "rubric_definitions": rubric,
        "resource_catalogue": catalogue,
        "revision_loop_count": 0,
        "agent_trace": [
            _trace_event(
                "Orchestrator",
                "RAG Knowledge Retrieval",
                "completed",
                f"Retrieved {len(gdl_ev)} guideline/rubric entries and {len(res_ev)} resource catalogue entries.",
                citations=[e.source_id for e in (gdl_ev + res_ev)],
            )
        ],
    }


def _persist_assessment(
    db: Session,
    proposal: Proposal,
    state: Dict[str, Any],
) -> ProposalAssessment:
    req = state.get("requirement_report") or {}
    feas = state.get("feasibility_report") or {}
    rev = state.get("review_report") or {}
    revised = state.get("revised_proposal") or {}

    assessment = db.query(ProposalAssessment).filter(ProposalAssessment.proposal_id == proposal.id).first()
    if assessment is None:
        assessment = ProposalAssessment(proposal_id=proposal.id)
        db.add(assessment)

    assessment.agent_mode = state.get("agent_mode", "local_grounded")
    assessment.requirement_report = req
    assessment.rubric_evaluation = {
        "scores": rev.get("rubric_final_scores") or req.get("rubric_preliminary_scores") or [],
        "overall_score": rev.get("overall_score", 0.0),
    }
    assessment.resource_report = {
        "checks": feas.get("resource_checks", []),
        "budget": feas.get("budget_assessment", {}),
        "catalogue_citations": feas.get("catalogue_citations", []),
    }
    assessment.feasibility_report = feas
    assessment.review_report = rev
    assessment.risk_analysis = {
        "risks": feas.get("identified_risks", []),
        "has_major_implementation_risk": feas.get("has_major_implementation_risk", False),
    }
    assessment.recommendations = rev.get("evidence_backed_recommendations", [])
    assessment.revised_proposal = revised
    assessment.agent_trace = state.get("agent_trace", [])
    assessment.mentor_required = bool(rev.get("mentor_review_required", False))
    assessment.conflict_reasons = rev.get("mentor_trigger_reasons") or feas.get("conflict_reasons") or []

    proposal.overall_score = rev.get("overall_score")
    if state.get("final_status") == "awaiting_mentor" or assessment.mentor_required and not revised:
        proposal.status = "awaiting_mentor"
        proposal.current_stage = "Awaiting Mentor Review"
    elif revised:
        proposal.status = "completed"
        proposal.current_stage = "Completed"

    db.commit()
    db.refresh(assessment)
    return assessment


def execute_proposal_pipeline(db: Session, proposal_id: int) -> ProposalAssessment:
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal:
        raise ValueError(f"Proposal {proposal_id} not found")

    proposal.status = "analyzing"
    proposal.current_stage = "Proposal Analyst Extracting Requirements"
    proposal.error_message = None
    db.commit()

    def on_progress(stage: str, trace: List[Dict[str, Any]]):
        proposal.current_stage = stage
        existing = db.query(ProposalAssessment).filter(ProposalAssessment.proposal_id == proposal_id).first()
        if existing is None:
            existing = ProposalAssessment(proposal_id=proposal_id, agent_trace=trace)
            db.add(existing)
        else:
            existing.agent_trace = trace
        db.commit()

    initial_state = _build_initial_state(db, proposal)
    compiled = build_proposal_workflow_graph(progress_callback=on_progress)
    final_state = compiled.invoke(initial_state)

    return _persist_assessment(db, proposal, final_state)


def resume_proposal_after_mentor_approval(
    db: Session,
    proposal_id: int,
    mentor_feedback: Dict[str, Any],
) -> ProposalAssessment:
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    assessment = db.query(ProposalAssessment).filter(ProposalAssessment.proposal_id == proposal_id).first()
    if not proposal or not assessment:
        raise ValueError(f"Proposal or assessment {proposal_id} not found")

    retriever = DepartmentKnowledgeRetriever(db)
    catalogue = [
        {
            "code": r.code,
            "name": r.name,
            "category": r.category,
            "status": r.status,
            "quantity": r.quantity,
            "specifications": r.specifications,
            "constraints": r.constraints,
            "cost_limit": r.cost_limit,
            "alternative_suggestions": r.alternative_suggestions,
            "keywords": r.keywords or [],
        }
        for r in retriever.get_all_resources()
    ]

    req_report = RequirementReport(**assessment.requirement_report)
    feas_report = FeasibilityReport(**assessment.feasibility_report)
    review_report = ReviewReport(**assessment.review_report)

    proposal.status = "analyzing"
    proposal.current_stage = "Proposal Improvement Agent Incorporating Mentor Approval"
    db.commit()

    llm, mode = _build_llm()
    revised: Optional[RevisedProposal] = None
    proposal_dict = _serialize_proposal(proposal)

    if llm is not None:
        try:
            user_msg = (
                f"ORIGINAL PROPOSAL (DO NOT ALTER ORIGINAL):\n{json.dumps(proposal_dict, indent=2)}\n\n"
                f"REQUIREMENT REPORT:\n{json.dumps(assessment.requirement_report, indent=2)}\n\n"
                f"FEASIBILITY REPORT:\n{json.dumps(assessment.feasibility_report, indent=2)}\n\n"
                f"REVIEW REPORT:\n{json.dumps(assessment.review_report, indent=2)}\n\n"
                f"VERIFIED RESOURCE CATALOGUE:\n{json.dumps(catalogue, indent=2)}\n\n"
                f"MENTOR APPROVAL & FEEDBACK:\n{json.dumps(mentor_feedback, indent=2)}\n"
            )
            revised = _invoke_structured_llm(llm, RevisedProposal, PROPOSAL_IMPROVEMENT_PROMPT, user_msg)
        except Exception:
            revised = None

    if revised is None:
        revised = run_local_proposal_improvement(
            proposal_dict,
            req_report,
            feas_report,
            review_report,
            catalogue,
            mentor_feedback=mentor_feedback,
        )

    trace = list(assessment.agent_trace or [])
    trace.append(
        _trace_event(
            "Mentor Review Gate",
            "Human-in-the-Loop Decision",
            "approved",
            f"Mentor approved proposal. Comments: {mentor_feedback.get('comments') or 'Approved to proceed.'}",
        )
    )
    trace.append(
        _trace_event(
            "Proposal Improvement Agent",
            "Revised Proposal Generation (Post-Mentor)",
            "completed",
            f"Generated revised proposal '{revised.revised_title}' incorporating mentor conditions.",
            citations=feas_report.catalogue_citations,
        )
    )

    assessment.revised_proposal = revised.model_dump()
    assessment.agent_trace = trace
    proposal.status = "completed"
    proposal.current_stage = "Completed (Mentor Approved)"
    db.commit()
    db.refresh(assessment)
    return assessment
