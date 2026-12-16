import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  Bot,
  CheckCircle2,
  Clock,
  Loader2,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { api } from "../api/client";
import StatusBadge from "../components/StatusBadge";

const PIPELINE_STEPS = [
  { key: "Orchestrator", label: "RAG Knowledge Retrieval", desc: "Guidelines, rubric & catalogue loaded" },
  { key: "Proposal Analyst", label: "Agent 1: Proposal Analyst", desc: "Requirements & missing sections extracted" },
  { key: "Feasibility Agent", label: "Agent 2: Feasibility Agent", desc: "Catalogue availability & risk audit" },
  { key: "Review Agent", label: "Agent 3: Review Agent", desc: "Cross-agent verification & rubric scoring" },
  { key: "Proposal Improvement Agent", label: "Agent 4: Proposal Improvement", desc: "SMART revision & timeline generation" },
];

export default function AgentProgressPage() {
  const { id } = useParams();
  const [statusData, setStatusData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    let timer = null;

    const poll = async () => {
      try {
        const res = await api.getProposalStatus(id);
        if (!active) return;
        setStatusData(res);
        if (res.status === "analyzing" || res.status === "submitted") {
          timer = setTimeout(poll, 1500);
        }
      } catch (err) {
        if (active) setError(err.message);
      }
    };

    poll();
    return () => {
      active = false;
      if (timer) clearTimeout(timer);
    };
  }, [id]);

  const trace = statusData?.agent_trace || [];
  const completedAgents = new Set(trace.map((t) => t.agent));
  const isRunning = statusData?.status === "analyzing" || statusData?.status === "submitted";
  const isMentorHold = statusData?.status === "awaiting_mentor";

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <div className="text-xs font-semibold text-brand-600 uppercase tracking-wider">
            Live Multi-Agent Pipeline
          </div>
          <h1 className="text-2xl font-bold text-slate-900 mt-0.5">
            Agent Analysis Progress — Proposal #{id}
          </h1>
        </div>
        {statusData && <StatusBadge status={statusData.status} />}
      </div>

      {error && (
        <div className="mb-6 p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
          {error}
        </div>
      )}

      {/* Visual Stepper */}
      <div className="card p-6 mb-6">
        <div className="flex items-center justify-between mb-4">
          <div className="text-sm font-bold text-slate-900">
            Current Stage: <span className="text-brand-700">{statusData?.current_stage || "Loading..."}</span>
          </div>
          {isRunning && (
            <span className="inline-flex items-center gap-1.5 text-xs text-blue-600 font-medium">
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              Polling live agent state...
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
          {PIPELINE_STEPS.map((step) => {
            const done = completedAgents.has(step.key);
            const blockedByMentor =
              step.key === "Proposal Improvement Agent" && isMentorHold && !done;
            return (
              <div
                key={step.key}
                className={`p-3.5 rounded-xl border text-xs ${
                  done
                    ? "bg-emerald-50/70 border-emerald-200"
                    : blockedByMentor
                    ? "bg-amber-50 border-amber-200"
                    : "bg-slate-50 border-slate-200"
                }`}
              >
                <div className="flex items-center justify-between mb-1.5">
                  {done ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  ) : blockedByMentor ? (
                    <ShieldAlert className="w-4 h-4 text-amber-600" />
                  ) : isRunning ? (
                    <Clock className="w-4 h-4 text-blue-500 animate-pulse" />
                  ) : (
                    <Clock className="w-4 h-4 text-slate-400" />
                  )}
                  <span className="text-[10px] font-bold uppercase text-slate-500">
                    {done ? "Done" : blockedByMentor ? "Mentor Hold" : "Pending"}
                  </span>
                </div>
                <div className="font-bold text-slate-900">{step.label}</div>
                <div className="text-[11px] text-slate-600 mt-1">{step.desc}</div>
              </div>
            );
          })}
        </div>

        {isMentorHold && (
          <div className="mt-5 p-4 rounded-xl bg-amber-50 border border-amber-200 flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
            <div className="text-xs text-amber-900">
              <div className="font-bold text-sm">Human-in-the-Loop Mentor Review Triggered</div>
              <p className="mt-1">
                Critical resource conflicts or major implementation risks were detected. Per departmental
                policy, the system paused before generating the final revised proposal until a mentor
                reviews and approves or requests changes.
              </p>
            </div>
          </div>
        )}
      </div>

      {/* Action Buttons */}
      {!isRunning && statusData && (
        <div className="flex flex-wrap gap-3 mb-6">
          <Link
            to={`/proposals/${id}`}
            className="px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold flex items-center gap-2"
          >
            View Full Evaluation Report
            <ArrowRight className="w-4 h-4" />
          </Link>
          {statusData.status === "completed" && (
            <Link
              to={`/proposals/${id}/revised`}
              className="px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold flex items-center gap-2"
            >
              <Sparkles className="w-4 h-4" />
              Preview &amp; Download Revised Proposal
            </Link>
          )}
        </div>
      )}

      {/* Inter-Agent Trace Log */}
      <div className="card overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-200 flex items-center gap-2">
          <Bot className="w-4 h-4 text-brand-600" />
          <h2 className="font-bold text-slate-900 text-sm">Inter-Agent Collaboration &amp; Evidence Log</h2>
        </div>
        <div className="divide-y divide-slate-200">
          {trace.length === 0 ? (
            <div className="p-6 text-sm text-slate-500">Waiting for first agent event...</div>
          ) : (
            trace.map((ev, idx) => (
              <div key={idx} className="p-4 flex flex-col sm:flex-row sm:items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-slate-900 text-sm">{ev.agent}</span>
                    <span className="text-xs px-2 py-0.5 rounded bg-slate-100 text-slate-600">
                      {ev.action}
                    </span>
                    <StatusBadge status={ev.status === "escalated" ? "awaiting_mentor" : ev.status === "completed" ? "completed" : ev.status} />
                  </div>
                  <p className="text-xs text-slate-700 mt-1.5">{ev.summary}</p>
                  {ev.citations?.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {ev.citations.map((c, ci) => (
                        <span
                          key={ci}
                          className="px-2 py-0.5 rounded bg-brand-50 text-brand-700 border border-brand-200 text-[10px] font-semibold"
                        >
                          {c}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
                <div className="text-[11px] text-slate-400 shrink-0">
                  {ev.timestamp ? new Date(ev.timestamp).toLocaleTimeString() : ""}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
