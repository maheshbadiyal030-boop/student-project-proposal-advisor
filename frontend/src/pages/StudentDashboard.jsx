import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  Award,
  CheckCircle2,
  FileCheck2,
  FilePlus2,
  FolderKanban,
  Sparkles,
} from "lucide-react";
import { api } from "../api/client";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

export default function StudentDashboard() {
  const { user } = useAuth();
  const [proposals, setProposals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .listProposals()
      .then(setProposals)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const completed = proposals.filter((p) => p.status === "completed").length;
  const awaitingMentor = proposals.filter((p) => p.status === "awaiting_mentor").length;
  const avgScore =
    proposals.filter((p) => p.overall_score != null).length > 0
      ? (
          proposals
            .filter((p) => p.overall_score != null)
            .reduce((acc, p) => acc + p.overall_score, 0) /
          proposals.filter((p) => p.overall_score != null).length
        ).toFixed(1)
      : "—";

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Student Dashboard</h1>
          <p className="text-sm text-slate-600 mt-0.5">
            Welcome, {user?.name} ({user?.department})
          </p>
        </div>
        <Link
          to="/submit"
          className="px-4 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-sm flex items-center gap-2 self-start shadow-sm"
        >
          <FilePlus2 className="w-4 h-4" />
          Submit New Proposal
        </Link>
      </div>

      {/* KPI cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <div className="card p-5 flex items-center gap-4">
          <div className="w-11 h-11 rounded-xl bg-brand-50 text-brand-600 flex items-center justify-center">
            <FolderKanban className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xs text-slate-500 font-medium">Total Proposals</div>
            <div className="text-2xl font-bold text-slate-900">{proposals.length}</div>
          </div>
        </div>
        <div className="card p-5 flex items-center gap-4">
          <div className="w-11 h-11 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
            <CheckCircle2 className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xs text-slate-500 font-medium">Completed &amp; Revised</div>
            <div className="text-2xl font-bold text-slate-900">{completed}</div>
          </div>
        </div>
        <div className="card p-5 flex items-center gap-4">
          <div className="w-11 h-11 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center">
            <AlertTriangle className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xs text-slate-500 font-medium">Mentor Escalations</div>
            <div className="text-2xl font-bold text-slate-900">{awaitingMentor}</div>
          </div>
        </div>
        <div className="card p-5 flex items-center gap-4">
          <div className="w-11 h-11 rounded-xl bg-purple-50 text-purple-600 flex items-center justify-center">
            <Award className="w-5 h-5" />
          </div>
          <div>
            <div className="text-xs text-slate-500 font-medium">Average Rubric Score</div>
            <div className="text-2xl font-bold text-slate-900">
              {avgScore}
              {avgScore !== "—" && <span className="text-xs text-slate-400 font-normal"> /100</span>}
            </div>
          </div>
        </div>
      </div>

      {error && (
        <div className="mb-6 p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
          {error}
        </div>
      )}

      {/* Proposals List */}
      <div className="card overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between">
          <h2 className="font-bold text-slate-900">Your Submitted Proposals</h2>
          <span className="text-xs text-slate-500">Original proposals remain preserved</span>
        </div>

        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading proposals...</div>
        ) : proposals.length === 0 ? (
          <div className="p-12 text-center">
            <FilePlus2 className="w-10 h-10 text-slate-300 mx-auto mb-3" />
            <h3 className="font-semibold text-slate-800">No proposals submitted yet</h3>
            <p className="text-xs text-slate-500 mt-1 mb-4">
              Upload a PDF/DOCX or fill out the structured form to run the 4-agent evaluation.
            </p>
            <Link
              to="/submit"
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-brand-600 text-white text-sm font-semibold"
            >
              Submit Your First Proposal
            </Link>
          </div>
        ) : (
          <div className="divide-y divide-slate-200">
            {proposals.map((p) => (
              <div
                key={p.id}
                className="p-5 hover:bg-slate-50/70 transition flex flex-col lg:flex-row lg:items-center justify-between gap-4"
              >
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <Link
                      to={`/proposals/${p.id}`}
                      className="font-bold text-slate-900 hover:text-brand-600 text-base"
                    >
                      {p.title}
                    </Link>
                    <StatusBadge status={p.status} />
                  </div>
                  <div className="text-xs text-slate-500 flex flex-wrap items-center gap-3">
                    <span>Stage: <strong className="text-slate-700">{p.current_stage}</strong></span>
                    {p.overall_score != null && (
                      <span>
                        Rubric Score: <strong className="text-slate-800">{p.overall_score}/100</strong>
                      </span>
                    )}
                    {p.estimated_budget != null && (
                      <span>Budget: <strong className="text-slate-700">${p.estimated_budget}</strong></span>
                    )}
                  </div>
                  {p.technologies?.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {p.technologies.slice(0, 6).map((t, i) => (
                        <span
                          key={i}
                          className="px-2 py-0.5 rounded bg-slate-100 text-slate-600 text-[11px]"
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-2 shrink-0">
                  <Link
                    to={`/proposals/${p.id}/progress`}
                    className="px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-white text-xs font-medium text-slate-700 flex items-center gap-1.5"
                  >
                    <Activity className="w-3.5 h-3.5 text-blue-600" />
                    Agent Trace
                  </Link>
                  <Link
                    to={`/proposals/${p.id}`}
                    className="px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-white text-xs font-medium text-slate-700 flex items-center gap-1.5"
                  >
                    <FileCheck2 className="w-3.5 h-3.5 text-brand-600" />
                    Evaluation Report
                  </Link>
                  {p.status === "completed" && (
                    <Link
                      to={`/proposals/${p.id}/revised`}
                      className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center gap-1.5"
                    >
                      <Sparkles className="w-3.5 h-3.5" />
                      Revised Proposal
                    </Link>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
