import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, CheckCircle2, Download, Sparkles } from "lucide-react";
import { api } from "../api/client";
import StatusBadge from "../components/StatusBadge";

export default function RevisedProposalPage() {
  const { id } = useParams();
  const [proposal, setProposal] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .getProposal(id)
      .then(setProposal)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return <div className="max-w-6xl mx-auto px-4 py-12 text-sm text-slate-500">Loading revised proposal...</div>;
  }
  if (error || !proposal) {
    return <div className="max-w-4xl mx-auto px-4 py-12 text-rose-600 text-sm">{error || "Not found"}</div>;
  }

  const revised = proposal.assessment?.revised_proposal || {};
  const hasRevised = Boolean(revised.revised_title);

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <Link
            to={`/proposals/${id}`}
            className="text-xs font-semibold text-brand-600 hover:underline inline-flex items-center gap-1 mb-2"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to Evaluation Report
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold text-slate-900">Revised Project Proposal</h1>
            <StatusBadge status={proposal.status} />
          </div>
        </div>

        {hasRevised && (
          <div className="flex items-center gap-2">
            <button
              onClick={() => api.downloadFile(id, "pdf")}
              className="px-4 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold flex items-center gap-1.5 shadow-sm"
            >
              <Download className="w-4 h-4" />
              Download PDF
            </button>
            <button
              onClick={() => api.downloadFile(id, "docx")}
              className="px-4 py-2 rounded-xl bg-white border border-slate-300 hover:bg-slate-50 text-slate-800 text-xs font-semibold flex items-center gap-1.5"
            >
              <Download className="w-4 h-4" />
              Download DOCX
            </button>
          </div>
        )}
      </div>

      {!hasRevised ? (
        <div className="card p-8 text-center text-sm text-slate-600">
          The revised proposal has not been generated yet. If this proposal is awaiting mentor
          approval, the Improvement Agent will generate the revised proposal automatically once
          approved.
        </div>
      ) : (
        <div className="space-y-6">
          {/* Score Comparison */}
          <div className="card p-5 bg-gradient-to-r from-emerald-50 to-brand-50 border-emerald-200 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <div className="text-xs font-bold uppercase text-emerald-700 flex items-center gap-1.5">
                <Sparkles className="w-4 h-4" />
                Agent 4: Proposal Improvement Summary
              </div>
              <h2 className="text-lg font-bold text-slate-900 mt-1">{revised.revised_title}</h2>
            </div>
            <div className="flex items-center gap-4 shrink-0">
              <div className="text-center px-3 py-1.5 rounded-lg bg-white border border-slate-200">
                <div className="text-[10px] text-slate-500">Original Score</div>
                <div className="text-lg font-bold text-slate-700">{proposal.overall_score ?? "—"}/100</div>
              </div>
              <div className="text-center px-3 py-1.5 rounded-lg bg-emerald-600 text-white">
                <div className="text-[10px] text-emerald-100">Projected Score</div>
                <div className="text-lg font-bold">{revised.projected_score_after_revisions}/100</div>
              </div>
            </div>
          </div>

          {/* Highlights */}
          {revised.improvement_highlights?.length > 0 && (
            <div className="card p-5">
              <h3 className="font-bold text-slate-900 text-sm mb-2">Key Improvements Made</h3>
              <ul className="space-y-1.5 text-xs text-slate-700">
                {revised.improvement_highlights.map((h, i) => (
                  <li key={i} className="flex items-start gap-2">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                    <span>{h}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Side-by-side Abstract Comparison */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="card p-5 bg-slate-50/70">
              <div className="text-xs font-bold uppercase text-slate-400 mb-2">
                Original Abstract (Preserved)
              </div>
              <h4 className="font-semibold text-slate-800 text-sm mb-2">{proposal.title}</h4>
              <p className="text-xs text-slate-600 leading-relaxed whitespace-pre-line">
                {proposal.abstract || "—"}
              </p>
            </div>
            <div className="card p-5 border-emerald-200">
              <div className="text-xs font-bold uppercase text-emerald-700 mb-2">
                Revised Abstract (Rubric &amp; Resource Aligned)
              </div>
              <h4 className="font-semibold text-slate-900 text-sm mb-2">{revised.revised_title}</h4>
              <p className="text-xs text-slate-700 leading-relaxed whitespace-pre-line">
                {revised.revised_abstract}
              </p>
            </div>
          </div>

          {/* SMART Objectives & Methodology */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="card p-5">
              <h3 className="font-bold text-slate-900 text-sm mb-3">SMART Project Objectives</h3>
              <ol className="space-y-2 text-xs text-slate-700 list-decimal list-inside">
                {(revised.revised_objectives || []).map((obj, idx) => (
                  <li key={idx} className="leading-relaxed">
                    {obj}
                  </li>
                ))}
              </ol>
            </div>
            <div className="card p-5">
              <h3 className="font-bold text-slate-900 text-sm mb-3">Revised Methodology</h3>
              <p className="text-xs text-slate-700 leading-relaxed whitespace-pre-line">
                {revised.revised_methodology}
              </p>
            </div>
          </div>

          {/* Verified Tech Stack */}
          <div className="card overflow-hidden">
            <div className="px-5 py-3.5 border-b border-slate-200">
              <h3 className="font-bold text-slate-900 text-sm">
                Resource-Verified Technology Stack
              </h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                  <tr>
                    <th className="py-2.5 px-4 font-semibold">Technology / Substitution</th>
                    <th className="py-2.5 px-4 font-semibold">Role</th>
                    <th className="py-2.5 px-4 font-semibold">Status</th>
                    <th className="py-2.5 px-4 font-semibold">Catalogue Ref</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {(revised.recommended_tech_stack || []).map((t, i) => (
                    <tr key={i}>
                      <td className="py-2.5 px-4 font-semibold text-slate-900">{t.technology}</td>
                      <td className="py-2.5 px-4 text-slate-600">{t.role}</td>
                      <td className="py-2.5 px-4">
                        <StatusBadge status={t.resource_status.includes("available") ? "available" : t.resource_status} />
                      </td>
                      <td className="py-2.5 px-4 font-semibold text-brand-700">{t.catalogue_ref}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Phased Implementation Plan */}
          <div className="card p-5">
            <h3 className="font-bold text-slate-900 text-sm mb-3">
              Phased Implementation Plan &amp; Checkpoints
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {(revised.implementation_plan || []).map((p, i) => (
                <div key={i} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 text-xs">
                  <div className="flex justify-between font-bold text-slate-900">
                    <span>{p.phase}</span>
                    <span className="text-brand-700">{p.weeks}</span>
                  </div>
                  <p className="text-slate-700 mt-1">{p.deliverables}</p>
                  <div className="mt-2 text-[11px] font-semibold text-emerald-700">
                    Checkpoint: {p.validation_checkpoint}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Outcomes & Risk Plan */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="card p-5">
              <h3 className="font-bold text-slate-900 text-sm mb-2">Revised Expected Outcomes</h3>
              <ul className="space-y-1.5 text-xs text-slate-700 list-disc list-inside">
                {(revised.revised_expected_outcomes || []).map((o, i) => (
                  <li key={i}>{o}</li>
                ))}
              </ul>
            </div>
            <div className="card p-5">
              <h3 className="font-bold text-slate-900 text-sm mb-2">Risk Mitigation Plan</h3>
              <ul className="space-y-1.5 text-xs text-slate-700 list-disc list-inside">
                {(revised.risk_mitigation_plan || []).map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
