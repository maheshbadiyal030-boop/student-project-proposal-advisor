from typing import Any, Dict, List, Literal, Optional, TypedDict
from pydantic import BaseModel, Field


class MissingItem(BaseModel):
    field: str
    severity: Literal["critical", "major", "minor"] = "major"
    guideline_ref: str
    description: str


class TechnicalGap(BaseModel):
    gap: str
    impact: str
    guideline_ref: str


class RubricScoreItem(BaseModel):
    code: str
    title: str
    max_points: float
    awarded_points: float
    rationale: str
    guideline_ref: str = ""


class RequirementReport(BaseModel):
    project_summary: str
    extracted_objectives: List[str] = Field(default_factory=list)
    extracted_methodology_steps: List[str] = Field(default_factory=list)
    extracted_technologies: List[str] = Field(default_factory=list)
    extracted_hardware_and_infra: List[str] = Field(default_factory=list)
    extracted_datasets_and_apis: List[str] = Field(default_factory=list)
    missing_information: List[MissingItem] = Field(default_factory=list)
    technical_gaps: List[TechnicalGap] = Field(default_factory=list)
    rubric_preliminary_scores: List[RubricScoreItem] = Field(default_factory=list)
    requirement_completion_percent: float = 0.0
    guideline_citations: List[str] = Field(default_factory=list)


class ResourceCheckItem(BaseModel):
    requested_item: str
    matched_catalogue_code: Optional[str] = None
    matched_catalogue_name: Optional[str] = None
    status: Literal["available", "limited", "unavailable", "unknown"] = "unknown"
    evidence: str
    alternative_suggestion: Optional[str] = None


class BudgetAssessment(BaseModel):
    estimated_budget: float = 0.0
    department_cap: float = 150.0
    within_budget: bool = True
    evidence: str


class RiskItem(BaseModel):
    risk: str
    severity: Literal["low", "medium", "high", "critical"] = "medium"
    mitigation: str
    source_ref: str


class FeasibilityReport(BaseModel):
    technical_feasibility_rating: Literal["High", "Moderate", "Low", "Critical Conflict"] = "Moderate"
    complexity_level: Literal["Low", "Medium", "High", "Very High"] = "Medium"
    resource_checks: List[ResourceCheckItem] = Field(default_factory=list)
    budget_assessment: BudgetAssessment
    identified_risks: List[RiskItem] = Field(default_factory=list)
    alternative_approaches: List[str] = Field(default_factory=list)
    has_critical_resource_conflict: bool = False
    has_major_implementation_risk: bool = False
    conflict_reasons: List[str] = Field(default_factory=list)
    catalogue_citations: List[str] = Field(default_factory=list)


class EvidenceRecommendation(BaseModel):
    recommendation: str
    priority: Literal["high", "medium", "low"] = "medium"
    evidence_ref: str
    expected_impact: str


class ReviewReport(BaseModel):
    review_decision: Literal[
        "approved_for_improvement", "needs_agent_revision", "escalate_to_mentor"
    ] = "approved_for_improvement"
    guidelines_followed: bool = True
    satisfies_core_requirements: bool = True
    agents_in_agreement: bool = True
    disagreement_details: Optional[str] = None
    verified_missing_evidence: List[str] = Field(default_factory=list)
    conflicting_recommendations: List[str] = Field(default_factory=list)
    rubric_final_scores: List[RubricScoreItem] = Field(default_factory=list)
    overall_score: float = 0.0
    mentor_review_required: bool = False
    mentor_trigger_reasons: List[str] = Field(default_factory=list)
    evidence_backed_recommendations: List[EvidenceRecommendation] = Field(default_factory=list)
    review_summary: str = ""


class RecommendedTechItem(BaseModel):
    technology: str
    role: str
    resource_status: str
    catalogue_ref: str


class ImplementationPhase(BaseModel):
    phase: str
    weeks: str
    deliverables: str
    validation_checkpoint: str


class RevisedProposal(BaseModel):
    revised_title: str
    revised_abstract: str
    revised_objectives: List[str] = Field(default_factory=list)
    revised_methodology: str
    recommended_tech_stack: List[RecommendedTechItem] = Field(default_factory=list)
    implementation_plan: List[ImplementationPhase] = Field(default_factory=list)
    revised_expected_outcomes: List[str] = Field(default_factory=list)
    risk_mitigation_plan: List[str] = Field(default_factory=list)
    projected_score_after_revisions: float = 0.0
    improvement_highlights: List[str] = Field(default_factory=list)


class ProposalGraphState(TypedDict, total=False):
    proposal_id: int
    proposal_data: Dict[str, Any]
    retrieved_guidelines_context: str
    retrieved_resources_context: str
    rubric_definitions: List[Dict[str, Any]]
    resource_catalogue: List[Dict[str, Any]]
    guideline_definitions: List[Dict[str, Any]]
    requirement_report: Dict[str, Any]
    feasibility_report: Dict[str, Any]
    review_report: Dict[str, Any]
    revised_proposal: Dict[str, Any]
    mentor_feedback: Optional[Dict[str, Any]]
    revision_loop_count: int
    agent_trace: List[Dict[str, Any]]
    agent_mode: str
    final_status: str
