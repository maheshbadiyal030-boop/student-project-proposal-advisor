import React from "react";

const STATUS_MAP = {
  submitted: { label: "Submitted", cls: "bg-slate-100 text-slate-700 border-slate-200" },
  analyzing: { label: "Analyzing (Agents Active)", cls: "bg-blue-50 text-blue-700 border-blue-200 animate-pulse" },
  awaiting_mentor: { label: "Awaiting Mentor Review", cls: "bg-amber-50 text-amber-800 border-amber-300" },
  approved: { label: "Mentor Approved", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
  changes_requested: { label: "Changes Requested", cls: "bg-orange-50 text-orange-800 border-orange-200" },
  rejected: { label: "Rejected", cls: "bg-rose-50 text-rose-700 border-rose-200" },
  completed: { label: "Completed & Revised", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
  failed: { label: "Failed", cls: "bg-rose-50 text-rose-700 border-rose-200" },
  available: { label: "Available", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
  limited: { label: "Limited / Quota", cls: "bg-amber-50 text-amber-800 border-amber-200" },
  unavailable: { label: "Unavailable", cls: "bg-rose-50 text-rose-700 border-rose-200" },
  unknown: { label: "Unknown (Unverified)", cls: "bg-purple-50 text-purple-800 border-purple-200" },
};

export default function StatusBadge({ status }) {
  const key = (status || "").toLowerCase();
  const entry = STATUS_MAP[key] || {
    label: status || "Unknown",
    cls: "bg-slate-100 text-slate-700 border-slate-200",
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${entry.cls}`}
    >
      {entry.label}
    </span>
  );
}
