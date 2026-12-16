import React, { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  BookOpenCheck,
  CheckCircle2,
  Cpu,
  Download,
  FileText,
  RefreshCw,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import StatusBadge from "../components/StatusBadge";

export default function EvaluationResultsPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [proposal, setProposal] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] = useState("overview");

  useEffect(() => {
    api
      .getProposal(id)
      .then(setProposal)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [id]);

  const handleReanalyze = async () => {
    try {
      await api.reanalyzeProposal(id);
      navigate(`/proposals/${id}/progress`);
    } catch (e) {
      setError(e.message);
    }
  };

  if (loading) {
    return <div className="max-w-7xl mx-auto px-4 py-12 text-sm text-slate-500">Loading evaluation results...</div>;
  }
  if (error || !proposal) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-12">
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
          {error || "Proposal not found"}
        </div>
      </div>
    );
  }

  const assessment = proposal.assessment || {};
  const req = assessment.requirement_report || {};
  const feas = assessment.feasibility_report || {};
  const rev = assessment.review_report || {};
  const rubricScores = assessment.rubric_evaluation?.scores || [];
  const resourceChecks = assessment.resource_report?.checks || [];
  const risks = assessment.risk_analysis?.risks || [];
  const recommendations = assessment.recommendations || [];
  const revised = assessment.revised_proposal || {};

  const chartData = rubricScores.map((s) => ({
    name: s.code,
    Awarded: s.awarded_points,
    Max: s.max_points,
  }));

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 mb-6">
        <div>
          <div className="flex flex-wrap items-center gap-2.5 mb-1">
            <StatusBadge status={proposal.status} />
            <span className="text-xs text-slate-500">
              Proposal #{proposal.id} • Agent Mode: <strong>{assessment.agent_mode || "local_grounded"}</strong>
            </span>
          </div>
          <h1 className="text-2xl font-bold text-slate-900">{proposal.title}</h1>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Link
            to={`/proposals/${id}/progress`}
            className="px-3.5 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700 flex items-center gap-1.5"
          >
            <Activity className="w-4 h-4 text-blue-600" />
            Agent Trace
          </Link>
          <button
            onClick={handleReanalyze}
            className="px-3.5 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700 flex items-center gap-1.5"
          >
            <RefreshCw className="w-4 h-4 text-slate-600" />
            Re-run Agents
          </button>
          {revised.revised_title && (
            <>
              <Link
                to={`/proposals/${id}/revised`}
                className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center gap-1.5"
              >
                <Sparkles className="w-4 h-4" />
                Revised Proposal Preview
              </Link>
              <button
                onClick={() => api.downloadFile(id, "pdf")}
                className="px-3.5 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold flex items-center gap-1.5"
              >
                <Download className="w-4 h-4" />
                PDF
              </button>
            </>
          )}
        </div>
      </div>

      {/* Mentor Escalation Alert if triggered */}
      {assessment.mentor_required && (
        <div
          className={`mb-6 p-5 rounded-xl border ${
            proposal.status === "completed"
              ? "bg-emerald-50/70 border-emerald-200"
              : "bg-amber-50 border-amber-300"
          }`}
        >
          <div className="flex items-start gap-3">
            <ShieldAlert
              className={`w-5 h-5 shrink-0 mt-0.5 ${
                proposal.status === "completed" ? "text-emerald-600" : "text-amber-700"
              }`}
            />
            <div className="flex-1">
              <div className="font-bold text-slate-900 text-sm">
                Mentor Review Status:{" "}
                {proposal.mentor_reviews?.length > 0
                  ? `${proposal.mentor_reviews[0].decision.toUpperCase()} by ${
                      proposal.mentor_reviews[0].mentor_name || "Mentor"
                    }`
                  : "Awaiting Mentor Approval (Critical Conflict Detected)"}
              </div>
              {assessment.conflict_reasons?.length > 0 && (
                <ul className="mt-2 space-y-1 text-xs text-slate-700 list-disc list-inside">
                  {assessment.conflict_reasons.map((reason, idx) => (
                    <li key={idx}>{reason}</li>
                  ))}
                </ul>
              )}
              {proposal.mentor_reviews?.[0] && (
                <div className="mt-3 p-3 rounded-lg bg-white border border-slate-200 text-xs space-y-1">
                  <div>
                    <strong>Comments:</strong> {proposal.mentor_reviews[0].comments || "—"}
                  </div>
                  {proposal.mentor_reviews[0].conditions && (
                    <div>
                      <strong>Conditions:</strong> {proposal.mentor_reviews[0].conditions}
                    </div>
                  )}
                  {proposal.mentor_reviews[0].conflict_resolution && (
                    <div>
                      <strong>Conflict Resolution:</strong>{" "}
                      {proposal.mentor_reviews[0].conflict_resolution}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Top Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <div className="card p-4">
          <div className="text-xs text-slate-500 font-medium">Overall Rubric Score</div>
          <div className="text-2xl font-extrabold text-slate-900 mt-1">
            {proposal.overall_score ?? rev.overall_score ?? "—"}
            <span className="text-xs font-normal text-slate-400"> / 100</span>
          </div>
        </div>
        <div className="card p-4">
          <div className="text-xs text-slate-500 font-medium">Requirement Completion</div>
          <div className="text-2xl font-extrabold text-brand-700 mt-1">
            {req.requirement_completion_percent ?? 0}%
          </div>
        </div>
        <div className="card p-4">
          <div className="text-xs text-slate-500 font-medium">Technical Feasibility</div>
          <div className="text-xl font-bold text-slate-900 mt-1">
            {feas.technical_feasibility_rating || "Pending"}
          </div>
          <div className="text-[11px] text-slate-500">
            Complexity: {feas.complexity_level || "—"}
          </div>
        </div>
        <div className="card p-4">
          <div className="text-xs text-slate-500 font-medium">Budget vs Cap ($150)</div>
          <div className="text-xl font-bold text-slate-900 mt-1">
            ${feas.budget_assessment?.estimated_budget ?? proposal.estimated_budget ?? 0}
          </div>
          <div
            className={`text-[11px] font-semibold ${
              feas.budget_assessment?.within_budget === false ? "text-rose-600" : "text-emerald-600"
            }`}
          >
            {feas.budget_assessment?.within_budget === false ? "Exceeds $150 Cap" : "Within Cap"}
          </div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex flex-wrap gap-2 mb-6 border-b border-slate-200 pb-3">
        {[
          { key: "overview", label: "Rubric & Summary" },
          { key: "resources", label: `Resource Availability (${resourceChecks.length})` },
          { key: "gaps", label: `Requirements & Risks (${(req.missing_information || []).length + risks.length})` },
          { key: "original", label: "Original Proposal (Unchanged)" },
        ].map((t) => (
          <button
            key={t.key}
            onClick={() => setActiveTab(t.key)}
            className={`px-4 py-2 rounded-lg text-xs font-semibold transition ${
              activeTab === t.key
                ? "bg-brand-600 text-white"
                : "bg-white border border-slate-200 text-slate-700 hover:bg-slate-50"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {activeTab === "overview" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Rubric Chart */}
          <div className="card p-5">
            <h2 className="font-bold text-slate-900 mb-1 flex items-center gap-2">
              <BookOpenCheck className="w-4 h-4 text-brand-600" />
              Departmental Rubric Evaluation
            </h2>
            <p className="text-xs text-slate-500 mb-4">{rev.review_summary}</p>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="Awarded" fill="#2563eb" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Max" fill="#cbd5e1" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="mt-4 space-y-2.5">
              {rubricScores.map((r) => (
                <div key={r.code} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                  <div className="flex justify-between font-bold text-slate-900">
                    <span>
                      {r.code}: {r.title}
                    </span>
                    <span className="text-brand-700">
                      {r.awarded_points} / {r.max_points}
                    </span>
                  </div>
                  <div className="text-slate-600 mt-0.5">{r.rationale}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Evidence-Backed Recommendations + Original Summary */}
          <div className="space-y-6">
            <div className="card p-5">
              <h2 className="font-bold text-slate-900 mb-2 flex items-center gap-2">
                <FileText className="w-4 h-4 text-brand-600" />
                Original Proposal Summary
              </h2>
              <p className="text-xs text-slate-700 leading-relaxed">
                {req.project_summary || proposal.abstract}
              </p>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {(req.guideline_citations || []).map((c, idx) => (
                  <span
                    key={idx}
                    className="px-2 py-0.5 rounded bg-brand-50 text-brand-700 border border-brand-200 text-[10px] font-semibold"
                  >
                    {c}
                  </span>
                ))}
              </div>
            </div>

            <div className="card p-5">
              <h2 className="font-bold text-slate-900 mb-3 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                Evidence-Backed Recommendations
              </h2>
              {recommendations.length === 0 ? (
                <p className="text-xs text-slate-500">No major changes needed; proposal aligns well with rubric.</p>
              ) : (
                <div className="space-y-2.5">
                  {recommendations.map((rec, i) => (
                    <div key={i} className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                      <div className="flex items-center justify-between gap-2 mb-1">
                        <span className="px-2 py-0.5 rounded bg-brand-50 text-brand-700 font-bold text-[10px]">
                          {rec.evidence_ref}
                        </span>
                        <span className="uppercase text-[10px] font-bold text-slate-500">
                          {rec.priority} priority
                        </span>
                      </div>
                      <div className="font-semibold text-slate-900">{rec.recommendation}</div>
                      <div className="text-slate-500 mt-0.5">Impact: {rec.expected_impact}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {activeTab === "resources" && (
        <div className="card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
            <div>
              <h2 className="font-bold text-slate-900 flex items-center gap-2">
                <Cpu className="w-4 h-4 text-emerald-600" />
                Resource Catalogue Verification Report
              </h2>
              <p className="text-xs text-slate-500">
                Unknown or unlisted resources are never assumed available (GDL-03).
              </p>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                <tr>
                  <th className="py-3 px-4 font-semibold">Requested Item</th>
                  <th className="py-3 px-4 font-semibold">Catalogue Match</th>
                  <th className="py-3 px-4 font-semibold">Status</th>
                  <th className="py-3 px-4 font-semibold">Evidence &amp; Alternatives</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {resourceChecks.map((rc, idx) => (
                  <tr key={idx}>
                    <td className="py-3 px-4 font-semibold text-slate-900">{rc.requested_item}</td>
                    <td className="py-3 px-4 text-slate-700">
                      {rc.matched_catalogue_code ? (
                        <>
                          <span className="font-bold text-brand-700">{rc.matched_catalogue_code}</span>{" "}
                          — {rc.matched_catalogue_name}
                        </>
                      ) : (
                        <span className="text-slate-400 italic">Not in Catalogue</span>
                      )}
                    </td>
                    <td className="py-3 px-4">
                      <StatusBadge status={rc.status} />
                    </td>
                    <td className="py-3 px-4 text-slate-600">
                      <div>{rc.evidence}</div>
                      {rc.alternative_suggestion && (
                        <div className="mt-1 text-emerald-700 font-medium">
                          Alternative: {rc.alternative_suggestion}
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {activeTab === "gaps" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="card p-5">
            <h2 className="font-bold text-slate-900 mb-3 flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-amber-600" />
              Missing Requirements &amp; Technical Gaps
            </h2>
            <div className="space-y-3">
              {(req.missing_information || []).map((m, i) => (
                <div key={i} className="p-3 rounded-lg bg-amber-50/70 border border-amber-200 text-xs">
                  <div className="flex justify-between font-bold text-slate-900">
                    <span className="uppercase">{m.field}</span>
                    <span className="text-amber-800">{m.guideline_ref} ({m.severity})</span>
                  </div>
                  <p className="text-slate-700 mt-1">{m.description}</p>
                </div>
              ))}
              {(req.technical_gaps || []).map((g, i) => (
                <div key={i} className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                  <div className="flex justify-between font-bold text-slate-900">
                    <span>{g.gap}</span>
                    <span className="text-brand-700">{g.guideline_ref}</span>
                  </div>
                  <p className="text-slate-600 mt-1">Impact: {g.impact}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="card p-5">
            <h2 className="font-bold text-slate-900 mb-3 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-rose-600" />
              Identified Implementation Risks
            </h2>
            <div className="space-y-3">
              {risks.map((r, i) => (
                <div key={i} className="p-3 rounded-lg bg-rose-50/50 border border-rose-200 text-xs">
                  <div className="flex justify-between font-bold text-slate-900">
                    <span>{r.risk}</span>
                    <span className="uppercase text-rose-700">{r.severity} ({r.source_ref})</span>
                  </div>
                  <p className="text-slate-700 mt-1">
                    <strong>Mitigation:</strong> {r.mitigation}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {activeTab === "original" && (
        <div className="card p-6 space-y-4 text-sm">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Preserved Original Submission (Unchanged)
          </div>
          <div>
            <h3 className="font-bold text-slate-800 text-xs uppercase">Abstract</h3>
            <p className="mt-1 text-slate-700 whitespace-pre-line">{proposal.abstract || "—"}</p>
          </div>
          <div>
            <h3 className="font-bold text-slate-800 text-xs uppercase">Objectives</h3>
            <p className="mt-1 text-slate-700 whitespace-pre-line">{proposal.objectives || "—"}</p>
          </div>
          <div>
            <h3 className="font-bold text-slate-800 text-xs uppercase">Methodology</h3>
            <p className="mt-1 text-slate-700 whitespace-pre-line">{proposal.methodology || "—"}</p>
          </div>
          <div>
            <h3 className="font-bold text-slate-800 text-xs uppercase">Timeline</h3>
            <p className="mt-1 text-slate-700 whitespace-pre-line">{proposal.timeline || "—"}</p>
          </div>
          <div>
            <h3 className="font-bold text-slate-800 text-xs uppercase">Expected Outcomes</h3>
            <p className="mt-1 text-slate-700 whitespace-pre-line">{proposal.expected_outcomes || "—"}</p>
          </div>
        </div>
      )}
    </div>
  );
}
