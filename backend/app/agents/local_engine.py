import re
from typing import Any, Dict, List, Optional, Tuple

from app.agents.schemas import (
    BudgetAssessment,
    EvidenceRecommendation,
    FeasibilityReport,
    ImplementationPhase,
    MissingItem,
    RecommendedTechItem,
    RequirementReport,
    ResourceCheckItem,
    ReviewReport,
    RevisedProposal,
    RiskItem,
    RubricScoreItem,
    TechnicalGap,
)


HARDWARE_HINTS = [
    "gpu", "rtx", "a100", "h100", "tpu", "raspberry pi", "arduino", "esp32",
    "sensor", "lidar", "robotic arm", "drone", "uav", "camera", "jetson", "vr", "hololens",
    "microcontroller", "server", "cluster", "fpga", "quantum",
]

DATASET_API_HINTS = [
    "dataset", "kaggle", "huggingface", "uci", "arxiv", "hospital", "ehr", "patient",
    "bloomberg", "epic", "arcgis", "twitter", "x api", "weather", "openstreetmap", "mimic",
    "imagenet", "coco", "custom data", "proprietary api",
]


def _split_items(text: str) -> List[str]:
    if not text:
        return []
    lines = re.split(r"[\n;•]+", text)
    cleaned = []
    for line in lines:
        item = re.sub(r"^\s*[\d\.\-\*\)]+\s*", "", line).strip()
        if len(item) >= 4:
            cleaned.append(item)
    return cleaned


def _extract_matching_phrases(text: str, hints: List[str]) -> List[str]:
    lower = text.lower()
    found = []
    for hint in hints:
        if re.search(r"\b" + re.escape(hint) + r"\b", lower):
            found.append(hint)
    return found


def run_local_proposal_analyst(
    proposal: Dict[str, Any],
    guidelines: List[Dict[str, Any]],
    rubric: List[Dict[str, Any]],
    critique_note: Optional[str] = None,
) -> RequirementReport:
    title = (proposal.get("title") or "").strip()
    abstract = (proposal.get("abstract") or "").strip()
    objectives_raw = (proposal.get("objectives") or "").strip()
    methodology_raw = (proposal.get("methodology") or "").strip()
    technologies = [str(t).strip() for t in (proposal.get("technologies") or []) if str(t).strip()]
    timeline_raw = (proposal.get("timeline") or "").strip()
    outcomes_raw = (proposal.get("expected_outcomes") or "").strip()
    requested_resources = [str(r).strip() for r in (proposal.get("requested_resources") or []) if str(r).strip()]
    estimated_budget = proposal.get("estimated_budget")
    duration_weeks = int(proposal.get("duration_weeks") or 16)

    full_text = " ".join(
        [title, abstract, objectives_raw, methodology_raw, " ".join(technologies), timeline_raw, outcomes_raw, " ".join(requested_resources)]
    )

    extracted_objectives = _split_items(objectives_raw)
    extracted_methodology_steps = _split_items(methodology_raw)
    if not extracted_methodology_steps and len(methodology_raw) > 20:
        extracted_methodology_steps = [s.strip() for s in methodology_raw.split(".") if len(s.strip()) > 10][:6]

    hw_from_text = _extract_matching_phrases(full_text, HARDWARE_HINTS)
    ds_from_text = _extract_matching_phrases(full_text, DATASET_API_HINTS)

    extracted_hw = list(dict.fromkeys([r for r in requested_resources if any(h in r.lower() for h in HARDWARE_HINTS)] + hw_from_text))
    extracted_ds = list(dict.fromkeys([r for r in requested_resources if any(d in r.lower() for d in DATASET_API_HINTS)] + ds_from_text))

    missing_items: List[MissingItem] = []
    technical_gaps: List[TechnicalGap] = []
    citations = ["GDL-01", "GDL-02", "GDL-03", "GDL-04"]

    if len(abstract) < 60:
        missing_items.append(
            MissingItem(
                field="abstract",
                severity="major",
                guideline_ref="GDL-01",
                description="Abstract is missing or too brief (< 60 chars) to clearly establish problem, approach, and scope.",
            )
        )
    if len(extracted_objectives) < 2:
        missing_items.append(
            MissingItem(
                field="objectives",
                severity="critical",
                guideline_ref="GDL-01",
                description="Proposal specifies fewer than 2 clear, measurable objectives (GDL-01 requires 2-5 SMART objectives).",
            )
        )
    if len(methodology_raw) < 60:
        missing_items.append(
            MissingItem(
                field="methodology",
                severity="critical",
                guideline_ref="GDL-01",
                description="Technical methodology and architecture lack sufficient implementation detail.",
            )
        )
    if len(technologies) == 0:
        missing_items.append(
            MissingItem(
                field="technologies",
                severity="major",
                guideline_ref="GDL-01",
                description="No explicit technology stack or development tools were listed.",
            )
        )
    if len(timeline_raw) < 30:
        missing_items.append(
            MissingItem(
                field="timeline",
                severity="major",
                guideline_ref="GDL-02",
                description="Missing phased/week-by-week project schedule and milestone checkpoints.",
            )
        )
    if len(outcomes_raw) < 30:
        missing_items.append(
            MissingItem(
                field="expected_outcomes",
                severity="major",
                guideline_ref="GDL-04",
                description="Expected outcomes do not specify concrete deliverables or evaluation metrics.",
            )
        )
    if not requested_resources and not extracted_hw and not extracted_ds:
        missing_items.append(
            MissingItem(
                field="requested_resources",
                severity="minor",
                guideline_ref="GDL-03",
                description="Requested hardware, datasets, and compute resources were not explicitly itemized.",
            )
        )
    if estimated_budget is None:
        missing_items.append(
            MissingItem(
                field="estimated_budget",
                severity="minor",
                guideline_ref="GDL-03",
                description="Estimated budget was not stated (default assumption cannot exceed $150 cap without verification).",
            )
        )

    # Check technical gaps
    has_metrics = bool(re.search(r"(accuracy|f1|precision|recall|latency|rmse|bleu|test|benchmark|metric|%|evaluation)", full_text.lower()))
    if not has_metrics:
        technical_gaps.append(
            TechnicalGap(
                gap="No quantitative evaluation metrics or testing benchmarks specified",
                impact="Cannot objectively verify whether project objectives are achieved.",
                guideline_ref="GDL-04",
            )
        )
    if duration_weeks > 18 or duration_weeks < 8:
        technical_gaps.append(
            TechnicalGap(
                gap=f"Proposed duration ({duration_weeks} weeks) falls outside standard 12-16 week capstone window",
                impact="Scope may be mismatched with departmental semester schedule.",
                guideline_ref="GDL-02",
            )
        )
    if any(k in full_text.lower() for k in ["patient", "hospital", "ehr", "medical", "surveillance", "biometric"]):
        citations.append("GDL-05")
        technical_gaps.append(
            TechnicalGap(
                gap="Sensitive human/medical data domain requires explicit IRB/privacy & licensing plan",
                impact="Project risks compliance rejection without anonymized/open benchmark dataset verification.",
                guideline_ref="GDL-05",
            )
        )
    if len(extracted_methodology_steps) < 2:
        technical_gaps.append(
            TechnicalGap(
                gap="Methodology lacks modular pipeline breakdown (data -> model/logic -> API/UI -> testing)",
                impact="Increases integration risk during later project phases.",
                guideline_ref="RUB-02",
            )
        )

    # Completion score out of 7 core GDL-01 sections
    checks = [
        len(title) >= 8,
        len(abstract) >= 60,
        len(extracted_objectives) >= 2,
        len(methodology_raw) >= 60,
        len(technologies) >= 1,
        len(timeline_raw) >= 30,
        len(outcomes_raw) >= 30,
    ]
    completion_pct = round((sum(checks) / len(checks)) * 100.0, 1)

    # Preliminary rubric scores
    rubric_map = {r["code"]: r for r in rubric}
    prelim_scores: List[RubricScoreItem] = []

    s_rub01 = 20.0 * (0.35 * (len(abstract) >= 60) + 0.4 * min(1.0, len(extracted_objectives) / 3.0) + 0.25 * (len(title) >= 10))
    s_rub02 = 25.0 * (0.5 * min(1.0, len(methodology_raw) / 180.0) + 0.3 * min(1.0, len(technologies) / 4.0) + 0.2 * min(1.0, len(extracted_methodology_steps) / 3.0))
    s_rub03 = 20.0 * (0.65 if (requested_resources or technologies) else 0.45)
    if critique_note and "feasibility" in critique_note.lower():
        s_rub03 = min(s_rub03, 9.0)
    s_rub04 = 15.0 * (min(1.0, len(timeline_raw) / 100.0) * (1.0 if 10 <= duration_weeks <= 18 else 0.7))
    s_rub05 = 10.0 * (0.5 * min(1.0, len(outcomes_raw) / 80.0) + 0.5 * (1.0 if has_metrics else 0.2))
    s_rub06 = 10.0 * (0.6 + (0.4 if len(technical_gaps) <= 1 else 0.15))

    score_values = {
        "RUB-01": (round(s_rub01, 1), "Based on title clarity, abstract depth, and measurable objectives count.", "GDL-01"),
        "RUB-02": (round(s_rub02, 1), "Based on methodology modularity and concrete technology specification.", "GDL-01"),
        "RUB-03": (round(s_rub03, 1), "Preliminary alignment pending Feasibility Agent resource verification.", "GDL-03"),
        "RUB-04": (round(s_rub04, 1), f"Based on phased timeline detail and {duration_weeks}-week term fit.", "GDL-02"),
        "RUB-05": (round(s_rub05, 1), "Based on quantifiable expected outcomes and testing metrics.", "GDL-04"),
        "RUB-06": (round(s_rub06, 1), "Based on technical rigor, ethical compliance, and risk clarity.", "GDL-05"),
    }

    for code in ["RUB-01", "RUB-02", "RUB-03", "RUB-04", "RUB-05", "RUB-06"]:
        r_def = rubric_map.get(code, {"title": code, "max_points": 15.0})
        awarded, rationale, gref = score_values[code]
        max_pts = float(r_def.get("max_points", 15.0))
        prelim_scores.append(
            RubricScoreItem(
                code=code,
                title=r_def.get("title", code),
                max_points=max_pts,
                awarded_points=min(max_pts, max(0.0, awarded)),
                rationale=rationale,
                guideline_ref=gref,
            )
        )

    summary = (
        f"Proposal '{title}' aims to {abstract[:220]}{'...' if len(abstract) > 220 else ''}. "
        f"Identified {len(extracted_objectives)} objective(s), {len(technologies)} declared technologies, "
        f"and {len(missing_items)} missing/incomplete requirement(s) against GDL-01..GDL-05."
    )

    return RequirementReport(
        project_summary=summary,
        extracted_objectives=extracted_objectives,
        extracted_methodology_steps=extracted_methodology_steps,
        extracted_technologies=technologies,
        extracted_hardware_and_infra=extracted_hw,
        extracted_datasets_and_apis=extracted_ds,
        missing_information=missing_items,
        technical_gaps=technical_gaps,
        rubric_preliminary_scores=prelim_scores,
        requirement_completion_percent=completion_pct,
        guideline_citations=sorted(list(set(citations))),
    )


def _match_resource_in_catalogue(
    item_text: str, catalogue: List[Dict[str, Any]]
) -> Optional[Dict[str, Any]]:
    q = item_text.lower().strip()
    if not q:
        return None

    best_match = None
    best_score = 0
    for res in catalogue:
        score = 0
        keywords = [str(k).lower() for k in (res.get("keywords") or [])]
        name_l = str(res.get("name") or "").lower()
        specs_l = str(res.get("specifications") or "").lower()
        for kw in keywords:
            if kw in q or q in kw:
                score += 4 if len(kw) >= 4 else 2
        q_tokens = [tok for tok in re.findall(r"[a-z0-9\+\-]+", q) if len(tok) >= 3]
        for tok in q_tokens:
            if tok in name_l:
                score += 2
            elif tok in specs_l:
                score += 1
        if score > best_score:
            best_score = score
            best_match = res

    return best_match if best_score >= 2 else None


def run_local_feasibility_agent(
    proposal: Dict[str, Any],
    req_report: RequirementReport,
    catalogue: List[Dict[str, Any]],
) -> FeasibilityReport:
    technologies = [str(t).strip() for t in (proposal.get("technologies") or []) if str(t).strip()]
    requested = [str(r).strip() for r in (proposal.get("requested_resources") or []) if str(r).strip()]
    estimated_budget = float(proposal.get("estimated_budget") or 0.0)
    duration_weeks = int(proposal.get("duration_weeks") or 16)

    candidates = list(
        dict.fromkeys(
            requested
            + technologies
            + req_report.extracted_hardware_and_infra
            + req_report.extracted_datasets_and_apis
        )
    )

    resource_checks: List[ResourceCheckItem] = []
    citations: List[str] = ["RES-BUD-01"]
    conflict_reasons: List[str] = []
    alternatives: List[str] = []
    risks: List[RiskItem] = []

    has_unavailable = False
    has_unknown_critical = False
    has_scarce_conflict = False

    for item in candidates:
        matched = _match_resource_in_catalogue(item, catalogue)
        if matched is None:
            is_hw_or_explicit = (
                item in requested
                or any(h in item.lower() for h in HARDWARE_HINTS + DATASET_API_HINTS)
            )
            resource_checks.append(
                ResourceCheckItem(
                    requested_item=item,
                    matched_catalogue_code=None,
                    matched_catalogue_name=None,
                    status="unknown",
                    evidence="Not found in Departmental Resource Catalogue (GDL-03: unknown resources must NOT be treated as available).",
                    alternative_suggestion="Confirm availability with lab mentor or substitute with a verified RES-SW/RES-HW catalogue resource.",
                )
            )
            if is_hw_or_explicit:
                has_unknown_critical = True
                conflict_reasons.append(
                    f"Unverified/unknown required resource '{item}' is not listed in the Departmental Resource Catalogue (GDL-03)."
                )
        else:
            code = matched["code"]
            status = matched["status"]
            citations.append(code)
            alt = matched.get("alternative_suggestions")
            evidence = (
                f"[{code}] {matched['name']} — Status: {status.upper()} | "
                f"Quantity: {matched.get('quantity', 'N/A')} | Constraints: {matched.get('constraints', 'None')}"
            )
            resource_checks.append(
                ResourceCheckItem(
                    requested_item=item,
                    matched_catalogue_code=code,
                    matched_catalogue_name=matched["name"],
                    status=status,
                    evidence=evidence,
                    alternative_suggestion=alt,
                )
            )
            if status == "unavailable":
                has_unavailable = True
                conflict_reasons.append(
                    f"Required resource '{item}' matches [{code}] ({matched['name']}), which is UNAVAILABLE ({matched.get('constraints', '')})."
                )
                if alt:
                    alternatives.append(f"For {item} [{code}]: {alt}")
            elif status == "limited":
                if code in ("RES-HW-02", "RES-CMP-01", "RES-CMP-03"):
                    has_scarce_conflict = True
                    risks.append(
                        RiskItem(
                            risk=f"Scarce/quota-limited resource dependency: {item} [{code}] ({matched.get('constraints', '')})",
                            severity="high" if code == "RES-HW-02" else "medium",
                            mitigation=alt or "Reserve lab slot early and implement lightweight fallback.",
                            source_ref=code,
                        )
                    )
                if alt:
                    alternatives.append(f"For limited resource {item} [{code}]: {alt}")

    # Budget check against RES-BUD-01 ($150 cap)
    budget_cap = 150.0
    within_budget = estimated_budget <= budget_cap
    if not within_budget:
        conflict_reasons.append(
            f"Estimated budget (${estimated_budget:.2f}) exceeds the departmental standard cap of ${budget_cap:.2f} [RES-BUD-01]."
        )
        risks.append(
            RiskItem(
                risk=f"Budget overrun: ${estimated_budget:.2f} requested vs ${budget_cap:.2f} cap.",
                severity="critical",
                mitigation="Reduce paid hardware/cloud costs using lab kits (RES-HW-01) and open-source tools (RES-SW-01), or obtain mentor budget approval.",
                source_ref="RES-BUD-01",
            )
        )
        alternatives.append("Reduce hardware/cloud expenditure below $150 using existing lab kits and open-source software [RES-BUD-01].")

    budget_assessment = BudgetAssessment(
        estimated_budget=estimated_budget,
        department_cap=budget_cap,
        within_budget=within_budget,
        evidence=f"[RES-BUD-01] Requested ${estimated_budget:.2f} against standard team cap of ${budget_cap:.2f}.",
    )

    # Complexity & timeline risk analysis
    full_text = (
        f"{proposal.get('title', '')} {proposal.get('abstract', '')} {proposal.get('methodology', '')}"
    ).lower()
    complexity = "Medium"
    if any(k in full_text for k in ["from scratch", "pretrain", "multi-agent", "autonomous", "real-time lidar", "clinical"]):
        complexity = "High"
    if has_unavailable and len(conflict_reasons) >= 2:
        complexity = "Very High"

    if duration_weeks < 10:
        risks.append(
            RiskItem(
                risk=f"Compressed {duration_weeks}-week timeline may be insufficient for testing and validation.",
                severity="high",
                mitigation="Reduce feature scope to an MVP and enforce weekly milestone tracking (GDL-02).",
                source_ref="GDL-02",
            )
        )

    if any(k in full_text for k in ["patient", "hospital", "ehr", "clinical"]):
        risks.append(
            RiskItem(
                risk="Restricted clinical/patient data requires IRB approval and hospital MOU (RES-DS-02, GDL-05).",
                severity="critical",
                mitigation="Switch to de-identified open datasets such as MIMIC-IV Demo or synthetic patient data.",
                source_ref="RES-DS-02",
            )
        )

    if len(req_report.missing_information) >= 3:
        risks.append(
            RiskItem(
                risk=f"{len(req_report.missing_information)} required proposal sections are incomplete or missing.",
                severity="high",
                mitigation="Complete missing methodology, timeline, and validation metrics per GDL-01 and GDL-04.",
                source_ref="GDL-01",
            )
        )

    has_major_risk = any(r.severity in ("high", "critical") for r in risks)
    has_critical_conflict = has_unavailable or has_unknown_critical or (not within_budget) or (has_scarce_conflict and any("edge tpu" in c.lower() or "raspberry pi" in c.lower() for c in candidates))

    if has_critical_conflict:
        rating = "Critical Conflict"
    elif has_major_risk:
        rating = "Low"
    elif has_scarce_conflict or req_report.requirement_completion_percent < 75:
        rating = "Moderate"
    else:
        rating = "High"

    if not risks:
        risks.append(
            RiskItem(
                risk="Standard integration & schedule slippage risk during late testing phase.",
                severity="low",
                mitigation="Reserve final 2 weeks exclusively for integration testing and documentation (GDL-02, GDL-04).",
                source_ref="GDL-02",
            )
        )

    return FeasibilityReport(
        technical_feasibility_rating=rating,
        complexity_level=complexity,
        resource_checks=resource_checks,
        budget_assessment=budget_assessment,
        identified_risks=risks,
        alternative_approaches=list(dict.fromkeys(alternatives)),
        has_critical_resource_conflict=has_critical_conflict,
        has_major_implementation_risk=has_major_risk,
        conflict_reasons=list(dict.fromkeys(conflict_reasons)),
        catalogue_citations=sorted(list(set(citations))),
    )


def run_local_review_agent(
    req_report: RequirementReport,
    feas_report: FeasibilityReport,
    revision_loop_count: int = 0,
) -> ReviewReport:
    # Check alignment between Agent 1 preliminary feasibility rubric score (RUB-03) and Agent 2 findings
    prelim_scores = {s.code: s for s in req_report.rubric_preliminary_scores}
    rub03_prelim = prelim_scores.get("RUB-03")
    agents_agree = True
    disagreement_details = None
    conflicting_recs: List[str] = []

    if rub03_prelim and feas_report.has_critical_resource_conflict and rub03_prelim.awarded_points >= 13.0:
        agents_agree = False
        disagreement_details = (
            f"Proposal Analyst scored RUB-03 (Feasibility) at {rub03_prelim.awarded_points}/20, "
            f"whereas Feasibility Agent detected critical resource conflict(s): {'; '.join(feas_report.conflict_reasons)}."
        )
        conflicting_recs.append(disagreement_details)

        if revision_loop_count == 0:
            return ReviewReport(
                review_decision="needs_agent_revision",
                guidelines_followed=True,
                satisfies_core_requirements=len([m for m in req_report.missing_information if m.severity == "critical"]) == 0,
                agents_in_agreement=False,
                disagreement_details=disagreement_details,
                verified_missing_evidence=[m.description for m in req_report.missing_information],
                conflicting_recommendations=conflicting_recs,
                rubric_final_scores=req_report.rubric_preliminary_scores,
                overall_score=round(sum(s.awarded_points for s in req_report.rubric_preliminary_scores), 1),
                mentor_review_required=False,
                mentor_trigger_reasons=[],
                evidence_backed_recommendations=[],
                review_summary="Review Agent detected a scoring discrepancy on RUB-03 and requested agent reconciliation.",
            )

    # Recompute authoritative final rubric scores grounded in both Analyst and Feasibility outputs
    final_scores: List[RubricScoreItem] = []
    for item in req_report.rubric_preliminary_scores:
        awarded = item.awarded_points
        rationale = item.rationale
        if item.code == "RUB-03":
            if feas_report.has_critical_resource_conflict:
                awarded = min(awarded, 7.0)
                rationale = "Reduced due to critical resource/budget conflict verified against Resource Catalogue (GDL-03)."
            elif feas_report.technical_feasibility_rating == "Low":
                awarded = min(awarded, 11.0)
                rationale = "Adjusted for major implementation risks identified by Feasibility Agent."
            elif feas_report.technical_feasibility_rating == "Moderate":
                awarded = min(awarded, 15.0)
                rationale = "Adjusted for limited/quota-gated departmental resources."
            else:
                awarded = max(awarded, 17.0)
                rationale = "All requested technologies and budget verified available in Resource Catalogue."
        final_scores.append(
            RubricScoreItem(
                code=item.code,
                title=item.title,
                max_points=item.max_points,
                awarded_points=round(min(item.max_points, max(0.0, awarded)), 1),
                rationale=rationale,
                guideline_ref=item.guideline_ref,
            )
        )

    overall_score = round(sum(s.awarded_points for s in final_scores), 1)

    mentor_triggers: List[str] = list(feas_report.conflict_reasons)
    if feas_report.has_major_implementation_risk:
        for risk in feas_report.identified_risks:
            if risk.severity in ("high", "critical"):
                mentor_triggers.append(f"[{risk.source_ref}] Major risk ({risk.severity}): {risk.risk}")
    if not agents_agree and disagreement_details:
        mentor_triggers.append(f"Unresolved agent disagreement: {disagreement_details}")

    mentor_triggers = list(dict.fromkeys(mentor_triggers))
    mentor_required = bool(
        feas_report.has_critical_resource_conflict
        or feas_report.has_major_implementation_risk
        or (not agents_agree)
    )

    recs: List[EvidenceRecommendation] = []
    for miss in req_report.missing_information:
        recs.append(
            EvidenceRecommendation(
                recommendation=f"Address missing '{miss.field}': {miss.description}",
                priority="high" if miss.severity == "critical" else "medium",
                evidence_ref=miss.guideline_ref,
                expected_impact="Improves requirement completeness and RUB-01/RUB-02/RUB-04 rubric scores.",
            )
        )
    for gap in req_report.technical_gaps:
        recs.append(
            EvidenceRecommendation(
                recommendation=f"Resolve technical gap: {gap.gap}",
                priority="high",
                evidence_ref=gap.guideline_ref,
                expected_impact=gap.impact,
            )
        )
    for alt in feas_report.alternative_approaches:
        recs.append(
            EvidenceRecommendation(
                recommendation=alt,
                priority="high",
                evidence_ref="GDL-03",
                expected_impact="Eliminates resource conflict using verified departmental resources.",
            )
        )

    decision = "escalate_to_mentor" if mentor_required else "approved_for_improvement"
    satisfies_core = len([m for m in req_report.missing_information if m.severity == "critical"]) == 0 and not feas_report.has_critical_resource_conflict

    summary = (
        f"Review Agent verified {len(final_scores)} rubric criteria (Total: {overall_score}/100). "
        + (
            f"Mentor review REQUIRED due to {len(mentor_triggers)} conflict/risk trigger(s)."
            if mentor_required
            else "No critical resource conflicts detected; approved for automated proposal improvement."
        )
    )

    return ReviewReport(
        review_decision=decision,
        guidelines_followed=True,
        satisfies_core_requirements=satisfies_core,
        agents_in_agreement=True,
        disagreement_details=disagreement_details,
        verified_missing_evidence=[m.description for m in req_report.missing_information],
        conflicting_recommendations=conflicting_recs,
        rubric_final_scores=final_scores,
        overall_score=overall_score,
        mentor_review_required=mentor_required,
        mentor_trigger_reasons=mentor_triggers,
        evidence_backed_recommendations=recs,
        review_summary=summary,
    )


def run_local_proposal_improvement(
    proposal: Dict[str, Any],
    req_report: RequirementReport,
    feas_report: FeasibilityReport,
    review_report: ReviewReport,
    catalogue: List[Dict[str, Any]],
    mentor_feedback: Optional[Dict[str, Any]] = None,
) -> RevisedProposal:
    orig_title = (proposal.get("title") or "Student Project Proposal").strip()
    orig_abstract = (proposal.get("abstract") or "").strip()
    duration_weeks = int(proposal.get("duration_weeks") or 16)

    mentor_note = ""
    if mentor_feedback:
        cond = mentor_feedback.get("conditions") or ""
        comm = mentor_feedback.get("comments") or ""
        res = mentor_feedback.get("conflict_resolution") or ""
        mentor_note = " ".join(x for x in [comm, cond, res] if x).strip()

    # Build verified tech stack replacing unavailable/unknown items
    recommended_stack: List[RecommendedTechItem] = []
    seen_tech = set()
    for rc in feas_report.resource_checks:
        if rc.status in ("available", "limited") and rc.matched_catalogue_code:
            key = rc.matched_catalogue_code + ":" + rc.requested_item.lower()
            if key not in seen_tech:
                seen_tech.add(key)
                recommended_stack.append(
                    RecommendedTechItem(
                        technology=rc.requested_item,
                        role="Verified core component",
                        resource_status=rc.status,
                        catalogue_ref=rc.matched_catalogue_code,
                    )
                )
        elif rc.status in ("unavailable", "unknown"):
            replacement = rc.alternative_suggestion or "Python / Open-Source Simulator [RES-SW-01]"
            recommended_stack.append(
                RecommendedTechItem(
                    technology=f"Substitute for '{rc.requested_item}': {replacement}",
                    role="Conflict-free replacement",
                    resource_status="available (alternative)",
                    catalogue_ref=rc.matched_catalogue_code or "GDL-03",
                )
            )

    if not recommended_stack:
        recommended_stack = [
            RecommendedTechItem(
                technology="Python 3.12 + FastAPI",
                role="Backend API & Core Processing",
                resource_status="available",
                catalogue_ref="RES-SW-01",
            ),
            RecommendedTechItem(
                technology="React.js + Tailwind CSS",
                role="Frontend Web Interface",
                resource_status="available",
                catalogue_ref="RES-SW-02",
            ),
            RecommendedTechItem(
                technology="Open Academic Datasets (Kaggle / HuggingFace / UCI)",
                role="Benchmark Evaluation Data",
                resource_status="available",
                catalogue_ref="RES-DS-01",
            ),
        ]

    # SMART objectives
    revised_objectives = list(req_report.extracted_objectives)
    if len(revised_objectives) < 3:
        revised_objectives.extend(
            [
                "Design and implement a modular, reproducible system architecture aligned with verified departmental resources (GDL-01, GDL-03).",
                "Validate system accuracy, latency, and reliability against quantitative benchmark metrics and automated unit/integration tests (GDL-04).",
                "Deliver complete technical documentation, deployment guide, and final demonstration within the allotted term (GDL-02).",
            ]
        )
    revised_objectives = revised_objectives[:5]

    revised_abstract = (
        f"{orig_abstract if len(orig_abstract) >= 60 else orig_title + ' addresses a practical academic and engineering problem through an end-to-end modular software pipeline.'} "
        f"This revised proposal aligns all technical dependencies with verified Departmental Resource Catalogue entries "
        f"(staying within the $150 cap [RES-BUD-01]), incorporates explicit quantitative evaluation benchmarks [GDL-04], "
        f"and structures delivery into verifiable milestones across {duration_weeks} weeks [GDL-02]."
        + (f" Mentor conditions incorporated: {mentor_note}" if mentor_note else "")
    )

    revised_methodology = (
        "1. Requirement & Data Preparation: Acquire and preprocess open, properly licensed datasets [RES-DS-01] or lab sensor streams [RES-HW-01], enforcing schema validation and privacy compliance [GDL-05].\n"
        "2. Core Architecture & Model/Logic Pipeline: Implement modular backend services using verified open-source frameworks [RES-SW-01, RES-SW-02] with lightweight/quantized execution compatible with departmental compute limits [RES-CMP-01].\n"
        "3. Interface & Integration: Build an intuitive user interface and REST API layer connecting data ingestion, processing, and visualization.\n"
        "4. Quantitative Validation & Benchmarking: Execute automated unit/integration tests, measure domain-specific KPIs (e.g., F1/accuracy, response latency < 500ms, test coverage >= 80%) [GDL-04]."
    )

    q1 = max(2, duration_weeks // 4)
    q2 = max(q1 + 2, (duration_weeks * 2) // 4)
    q3 = max(q2 + 2, (duration_weeks * 3) // 4)
    implementation_plan = [
        ImplementationPhase(
            phase="Phase 1: Literature Review, Architecture & Environment Setup",
            weeks=f"Weeks 1-{q1}",
            deliverables="System architecture diagram, data schema, verified dev environment, and dataset/lab kit acquisition.",
            validation_checkpoint="Architecture sign-off & reproducible repository setup.",
        ),
        ImplementationPhase(
            phase="Phase 2: Core Module & Algorithm Implementation",
            weeks=f"Weeks {q1 + 1}-{q2}",
            deliverables="Core processing/ML pipeline, backend API endpoints, and initial baseline benchmark.",
            validation_checkpoint="Baseline quantitative metric benchmark achieved.",
        ),
        ImplementationPhase(
            phase="Phase 3: UI Integration & End-to-End Workflow",
            weeks=f"Weeks {q2 + 1}-{q3}",
            deliverables="Complete frontend/UI integration, error handling, and resource-quota optimization.",
            validation_checkpoint="End-to-end integration test suite passes.",
        ),
        ImplementationPhase(
            phase="Phase 4: Rigorous Testing, Evaluation & Final Report",
            weeks=f"Weeks {q3 + 1}-{duration_weeks}",
            deliverables="Comparative evaluation results, latency/ablation tests, final thesis report, and presentation.",
            validation_checkpoint="All GDL-04 metrics documented and verified.",
        ),
    ]

    revised_outcomes = [
        "Fully functional, reproducible prototype built strictly on verified departmental resources [GDL-03].",
        "Documented quantitative evaluation demonstrating measurable performance against baseline metrics (accuracy/F1, latency, and automated test coverage >= 80%) [GDL-04].",
        "Complete technical report, API/user documentation, and final demonstration package [GDL-01].",
    ]

    risk_mitigation = [f"[{r.source_ref}] {r.risk} -> Mitigation: {r.mitigation}" for r in feas_report.identified_risks]

    projected = min(96.0, max(review_report.overall_score + 14.0, 84.0))

    highlights = [
        "Preserved original proposal separately while generating a structured, rubric-aligned revision.",
        "Added quantifiable SMART objectives and explicit validation metrics per GDL-01 and GDL-04.",
        "Verified every technology/hardware dependency against the Departmental Resource Catalogue (GDL-03).",
        f"Structured a {duration_weeks}-week milestone plan with validation checkpoints (GDL-02).",
    ]
    if mentor_note:
        highlights.append(f"Incorporated mentor review guidance: {mentor_note}")

    return RevisedProposal(
        revised_title=f"{orig_title} (Resource-Aligned & Rubric-Optimized)",
        revised_abstract=revised_abstract,
        revised_objectives=revised_objectives,
        revised_methodology=revised_methodology,
        recommended_tech_stack=recommended_stack,
        implementation_plan=implementation_plan,
        revised_expected_outcomes=revised_outcomes,
        risk_mitigation_plan=risk_mitigation,
        projected_score_after_revisions=round(projected, 1),
        improvement_highlights=highlights,
    )
