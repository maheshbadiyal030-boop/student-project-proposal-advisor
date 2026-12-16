import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  Cpu,
  FileSearch,
  FileText,
  Scale,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

const AGENTS = [
  {
    num: "Agent 1",
    name: "Proposal Analyst",
    icon: FileSearch,
    color: "text-blue-600 bg-blue-50 border-blue-200",
    desc: "Extracts objectives, methodology, and tech stack; detects missing sections and technical gaps against departmental guidelines.",
  },
  {
    num: "Agent 2",
    name: "Feasibility Agent",
    icon: Cpu,
    color: "text-emerald-600 bg-emerald-50 border-emerald-200",
    desc: "Verifies every hardware, software, dataset, compute quota, and budget item against the live Resource Catalogue via RAG.",
  },
  {
    num: "Agent 3",
    name: "Review Agent",
    icon: Scale,
    color: "text-amber-600 bg-amber-50 border-amber-200",
    desc: "Audits Agent 1 & 2 findings, enforces rubric rules, resolves contradictions, and triggers Mentor HITL on critical conflicts.",
  },
  {
    num: "Agent 4",
    name: "Proposal Improvement Agent",
    icon: Sparkles,
    color: "text-purple-600 bg-purple-50 border-purple-200",
    desc: "Rewrites unclear objectives into SMART goals, replaces unavailable tech with verified alternatives, and exports PDF/DOCX.",
  },
];

export default function LandingPage() {
  const { user } = useAuth();
  const [sysInfo, setSysInfo] = useState(null);

  useEffect(() => {
    api.systemInfo().then(setSysInfo).catch(() => {});
  }, []);

  return (
    <div className="min-h-[calc(100vh-4rem)]">
      {/* Hero */}
      <section className="bg-gradient-to-b from-white via-brand-50/40 to-slate-50 border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-14 sm:py-20">
          <div className="max-w-3xl">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-50 border border-brand-200 text-brand-700 text-xs font-semibold mb-5">
              <Bot className="w-3.5 h-3.5" />
              LangGraph Multi-Agent Orchestration + Departmental RAG
            </div>
            <h1 className="text-3xl sm:text-5xl font-extrabold text-slate-900 tracking-tight leading-tight">
              Student Project Proposal Advisor
            </h1>
            <p className="mt-4 text-base sm:text-lg text-slate-600 leading-relaxed">
              Submit your project proposal as a PDF, DOCX, or structured form. Four specialized AI
              agents collaborate to evaluate rubric alignment, verify departmental lab resources,
              escalate critical conflicts to faculty mentors, and generate a professionally revised
              proposal.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3">
              {user ? (
                <Link
                  to={user.role === "mentor" ? "/mentor" : "/dashboard"}
                  className="px-6 py-3 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-sm flex items-center gap-2 shadow-sm"
                >
                  Open {user.role === "mentor" ? "Mentor Queue" : "Student Dashboard"}
                  <ArrowRight className="w-4 h-4" />
                </Link>
              ) : (
                <>
                  <Link
                    to="/login"
                    className="px-6 py-3 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-sm flex items-center gap-2 shadow-sm"
                  >
                    Sign In / Demo Access
                    <ArrowRight className="w-4 h-4" />
                  </Link>
                  <Link
                    to="/register"
                    className="px-6 py-3 rounded-xl bg-white hover:bg-slate-50 text-slate-800 border border-slate-300 font-semibold text-sm"
                  >
                    Create Student Account
                  </Link>
                </>
              )}
              <Link
                to="/catalogue"
                className="px-5 py-3 rounded-xl bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 font-medium text-sm flex items-center gap-2"
              >
                <FileText className="w-4 h-4 text-brand-600" />
                Inspect Resource Catalogue &amp; Rubric
              </Link>
            </div>

            {sysInfo && (
              <div className="mt-6 flex flex-wrap gap-3 text-xs text-slate-500">
                <span className="px-2.5 py-1 rounded-md bg-white border border-slate-200">
                  Engine: <strong className="text-slate-700">{sysInfo.llm_provider}</strong>
                </span>
                <span className="px-2.5 py-1 rounded-md bg-white border border-slate-200">
                  DB: <strong className="text-slate-700">{sysInfo.database_backend}</strong>
                </span>
                <span className="px-2.5 py-1 rounded-md bg-white border border-slate-200">
                  HITL Gate: <strong className="text-emerald-700">Active</strong>
                </span>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Multi-Agent Architecture */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-12">
        <div className="mb-8">
          <h2 className="text-2xl font-bold text-slate-900">4-Agent Collaborative Architecture</h2>
          <p className="text-sm text-slate-600 mt-1">
            Each agent operates over grounded departmental data—never inventing rules or assuming
            unknown resources are available.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
          {AGENTS.map((a) => {
            const Icon = a.icon;
            return (
              <div key={a.num} className="card p-5 flex flex-col justify-between">
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <span className={`px-2.5 py-1 rounded-lg text-xs font-bold border ${a.color}`}>
                      {a.num}
                    </span>
                    <Icon className="w-5 h-5 text-slate-400" />
                  </div>
                  <h3 className="font-bold text-slate-900 text-base">{a.name}</h3>
                  <p className="mt-2 text-xs text-slate-600 leading-relaxed">{a.desc}</p>
                </div>
              </div>
            );
          })}
        </div>

        {/* Human-in-the-Loop Banner */}
        <div className="mt-10 card p-6 bg-amber-50/60 border-amber-200 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div className="flex items-start gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-amber-100 text-amber-700 flex items-center justify-center shrink-0">
              <ShieldAlert className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-slate-900 text-base">
                Human-in-the-Loop Mentor Safeguard
              </h3>
              <p className="text-xs sm:text-sm text-slate-700 mt-1">
                Proposals requesting unavailable hardware/software, exceeding the $150 budget cap,
                carrying major implementation risks, or triggering agent disagreements are
                automatically paused and routed to the Mentor Dashboard—never auto-approved.
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 text-xs font-semibold text-emerald-700 bg-white px-3 py-2 rounded-lg border border-emerald-200 shrink-0">
            <CheckCircle2 className="w-4 h-4" />
            Original Proposal Preserved Untouched
          </div>
        </div>
      </section>
    </div>
  );
}
