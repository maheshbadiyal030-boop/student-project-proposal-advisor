import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, CheckCircle2, FileText, ShieldCheck, XCircle } from "lucide-react";
import { api } from "../api/client";
import StatusBadge from "../components/StatusBadge";

export default function MentorDashboard() {
  const [queue, setQueue] = useState([]);
  const [filter, setFilter] = useState("all");
  const [selected, setSelected] = useState(null);
  const [decisionForm, setDecisionForm] = useState({
    decision: "approved",
    comments: "",
    conditions: "",
    conflict_resolution: "",
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const loadQueue = async (statusFilter = filter) => {
    try {
      const rows = await api.getMentorQueue(statusFilter);
      setQueue(rows);
    } catch (e) {
      setError(e.message);
    }
  };

  useEffect(() => {
    loadQueue(filter);
  }, [filter]);

  const inspectProposal = async (id) => {
    setError("");
    setSuccessMsg("");
    try {
      const detail = await api.getProposal(id);
      setSelected(detail);
      setDecisionForm({
        decision: "approved",
        comments: "",
        conditions: "",
        conflict_resolution: "",
      });
    } catch (e) {
      setError(e.message);
    }
  };

  const submitDecision = async (e) => {
    e.preventDefault();
    if (!selected) return;
    setBusy(true);
    setError("");
    setSuccessMsg("");
    try {
      const updated = await api.submitMentorDecision(selected.id, decisionForm);
      setSelected(updated);
      setSuccessMsg(
        decisionForm.decision === "approved"
          ? "Proposal approved! Proposal Improvement Agent is generating the revised proposal."
          : `Decision '${decisionForm.decision}' recorded.`
      );
      await loadQueue(filter);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const pendingCount = queue.filter((p) => p.status === "awaiting_mentor").length;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
            <ShieldCheck className="w-6 h-6 text-brand-600" />
            Mentor Human-in-the-Loop Dashboard
          </h1>
          <p className="text-sm text-slate-600 mt-0.5">
            Review escalated resource conflicts, agent disagreements, and high-risk student proposals.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {["all", "awaiting_mentor", "completed", "changes_requested", "rejected"].map((st) => (
            <button
              key={st}
              onClick={() => setFilter(st)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize ${
                filter === st
                  ? "bg-brand-600 text-white"
                  : "bg-white border border-slate-200 text-slate-700 hover:bg-slate-50"
              }`}
            >
              {st.replace("_", " ")}
              {st === "awaiting_mentor" && pendingCount > 0 ? ` (${pendingCount})` : ""}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="mb-4 p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
          {error}
        </div>
      )}
      {successMsg && (
        <div className="mb-4 p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-700 text-sm">
          {successMsg}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Queue List */}
        <div className="lg:col-span-5 card overflow-hidden h-fit">
          <div className="px-4 py-3 border-b border-slate-200 font-bold text-sm text-slate-900">
            Submitted Proposals ({queue.length})
          </div>
          <div className="divide-y divide-slate-200 max-h-[650px] overflow-y-auto">
            {queue.length === 0 ? (
              <div className="p-6 text-xs text-slate-500 text-center">No proposals in this filter.</div>
            ) : (
              queue.map((p) => (
                <button
                  key={p.id}
                  onClick={() => inspectProposal(p.id)}
                  className={`w-full text-left p-4 hover:bg-slate-50 transition ${
                    selected?.id === p.id ? "bg-brand-50/70" : ""
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-sm text-slate-900 line-clamp-1">{p.title}</span>
                    <StatusBadge status={p.status} />
                  </div>
                  <div className="mt-1 text-xs text-slate-500 flex items-center justify-between">
                    <span>Student: {p.student_name || `#${p.student_id}`}</span>
                    <span>Score: {p.overall_score ?? "—"}/100</span>
                  </div>
                </button>
              ))
            )}
          </div>
        </div>

        {/* Selected Proposal Inspector & Decision Form */}
        <div className="lg:col-span-7">
          {!selected ? (
            <div className="card p-10 text-center text-sm text-slate-500">
              Select a proposal on the left to inspect agent reports, resource conflicts, and submit
              your mentor decision.
            </div>
          ) : (
            <div className="space-y-5">
              <div className="card p-5">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                  <StatusBadge status={selected.status} />
                  <Link
                    to={`/proposals/${selected.id}`}
                    className="text-xs font-semibold text-brand-600 hover:underline flex items-center gap-1"
                  >
                    <FileText className="w-3.5 h-3.5" />
                    Open Full Report
                  </Link>
                </div>
                <h2 className="text-lg font-bold text-slate-900">{selected.title}</h2>
                <p className="text-xs text-slate-500 mt-1">
                  Submitted by {selected.student_name} ({selected.student_email}) • Budget: $
                  {selected.estimated_budget ?? 0}
                </p>
                <p className="text-xs text-slate-700 mt-3 leading-relaxed">{selected.abstract}</p>
              </div>

              {/* Conflicts & Supporting Evidence */}
              <div className="card p-5 border-amber-200 bg-amber-50/50">
                <h3 className="font-bold text-slate-900 text-sm flex items-center gap-2 mb-2">
                  <AlertTriangle className="w-4 h-4 text-amber-600" />
                  Resource Conflicts &amp; Escalation Triggers
                </h3>
                {(selected.assessment?.conflict_reasons || []).length === 0 ? (
                  <p className="text-xs text-slate-600">No critical resource conflicts flagged.</p>
                ) : (
                  <ul className="space-y-1.5 text-xs text-slate-800 list-disc list-inside">
                    {selected.assessment.conflict_reasons.map((c, idx) => (
                      <li key={idx}>{c}</li>
                    ))}
                  </ul>
                )}

                <div className="mt-4">
                  <div className="text-xs font-bold text-slate-700 mb-1.5">
                    Checked Resources Evidence:
                  </div>
                  <div className="space-y-1.5">
                    {(selected.assessment?.resource_report?.checks || [])
                      .filter((c) => c.status !== "available")
                      .map((c, idx) => (
                        <div
                          key={idx}
                          className="p-2.5 rounded-lg bg-white border border-slate-200 text-xs flex flex-col gap-1"
                        >
                          <div className="flex items-center justify-between">
                            <span className="font-bold text-slate-900">{c.requested_item}</span>
                            <StatusBadge status={c.status} />
                          </div>
                          <div className="text-slate-600">{c.evidence}</div>
                          {c.alternative_suggestion && (
                            <div className="text-emerald-700">
                              Suggested Alternative: {c.alternative_suggestion}
                            </div>
                          )}
                        </div>
                      ))}
                  </div>
                </div>
              </div>

              {/* Mentor Decision Form */}
              <form onSubmit={submitDecision} className="card p-5 space-y-4">
                <h3 className="font-bold text-slate-900 text-sm">Submit Mentor Decision</h3>

                <div className="grid grid-cols-3 gap-2">
                  {[
                    { val: "approved", label: "Approve", icon: CheckCircle2, cls: "border-emerald-300 bg-emerald-50 text-emerald-800" },
                    { val: "changes_requested", label: "Request Changes", icon: AlertTriangle, cls: "border-amber-300 bg-amber-50 text-amber-800" },
                    { val: "rejected", label: "Reject", icon: XCircle, cls: "border-rose-300 bg-rose-50 text-rose-800" },
                  ].map((opt) => {
                    const Icon = opt.icon;
                    const active = decisionForm.decision === opt.val;
                    return (
                      <button
                        type="button"
                        key={opt.val}
                        onClick={() => setDecisionForm({ ...decisionForm, decision: opt.val })}
                        className={`p-2.5 rounded-xl border text-xs font-semibold flex items-center justify-center gap-1.5 transition ${
                          active ? `${opt.cls} ring-2 ring-offset-1 ring-brand-500` : "bg-white border-slate-200 text-slate-700"
                        }`}
                      >
                        <Icon className="w-4 h-4" />
                        {opt.label}
                      </button>
                    );
                  })}
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Mentor Comments &amp; Feedback
                  </label>
                  <textarea
                    rows={3}
                    required
                    value={decisionForm.comments}
                    onChange={(e) => setDecisionForm({ ...decisionForm, comments: e.target.value })}
                    placeholder="Provide feedback on feasibility, methodology, or required changes..."
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 text-xs"
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Approval Conditions (Optional)
                    </label>
                    <input
                      type="text"
                      value={decisionForm.conditions}
                      onChange={(e) => setDecisionForm({ ...decisionForm, conditions: e.target.value })}
                      placeholder="e.g., Use Gazebo simulation instead of UR5e arm"
                      className="w-full px-3 py-2 rounded-lg border border-slate-300 text-xs"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Conflict Resolution Note
                    </label>
                    <input
                      type="text"
                      value={decisionForm.conflict_resolution}
                      onChange={(e) =>
                        setDecisionForm({ ...decisionForm, conflict_resolution: e.target.value })
                      }
                      placeholder="e.g., Cap budget at $120; use RTX 4090 queue"
                      className="w-full px-3 py-2 rounded-lg border border-slate-300 text-xs"
                    />
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={busy}
                  className="w-full py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold disabled:opacity-60"
                >
                  {busy ? "Submitting Decision..." : "Record Mentor Decision"}
                </button>
              </form>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
