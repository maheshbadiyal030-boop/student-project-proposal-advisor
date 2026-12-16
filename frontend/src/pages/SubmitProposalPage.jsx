import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { FileUp, Send, Sparkles, Wand2 } from "lucide-react";
import { api } from "../api/client";

const SAMPLE_FEASIBLE = {
  title: "Smart Campus Energy & Classroom Occupancy Optimizer",
  abstract:
    "An IoT and machine learning system using department ESP32 kits and open campus building datasets to monitor room occupancy and forecast HVAC load, helping reduce wasted electricity across lecture halls.",
  objectives:
    "1. Deploy 4 ESP32 + DHT22 sensor nodes streaming environmental telemetry via MQTT.\n2. Train a Scikit-learn occupancy predictor achieving F1 >= 0.85 on open UCI building datasets.\n3. Build a React + FastAPI dashboard with < 300ms API latency and >= 80% automated test coverage.",
  methodology:
    "1. Acquire UCI occupancy benchmark dataset and calibrate ESP32 sensor nodes.\n2. Build FastAPI ingestion service and PostgreSQL/SQLite time-series schema.\n3. Train and evaluate Gradient Boosting / Random Forest models in Python.\n4. Develop React + Tailwind analytics dashboard and run end-to-end validation.",
  technologies: "Python, FastAPI, React, Tailwind CSS, Scikit-learn, ESP32, SQLite",
  timeline:
    "Weeks 1-3: Architecture & ESP32 Setup; Weeks 4-7: Backend API & ML Pipeline; Weeks 8-12: React Dashboard; Weeks 13-16: Benchmark Testing & Documentation.",
  expected_outcomes:
    "Functional prototype, quantitative F1/RMSE evaluation report, reproducible GitHub repo, and >= 80% test coverage.",
  requested_resources: "ESP32, Python, React, Kaggle/UCI Dataset",
  estimated_budget: "40",
  team_size: "3",
  duration_weeks: "16",
};

const SAMPLE_CONFLICT = {
  title: "Autonomous Surgical Assistant with Live Hospital EHR & 6-DOF Arm",
  abstract:
    "Build a real-time surgical robotics platform using a 6-DOF industrial robotic arm, NVIDIA A100 8-GPU cluster, and private hospital patient EHR records.",
  objectives: "Control a 6-DOF surgical robot autonomously using live patient records.",
  methodology:
    "Pretrain a multimodal transformer from scratch on the A100 cluster using live clinical patient EHR streams and deploy directly onto the UR5e robotic arm.",
  technologies: "6-DOF Robotic Arm, NVIDIA A100 Cluster, Hospital Patient EHR, Quantum Vision Accelerator",
  timeline: "16 weeks",
  expected_outcomes: "Autonomous robotic execution.",
  requested_resources: "6-DOF Robotic Arm, A100 Cluster, Hospital Patient EHR, Quantum Vision Accelerator",
  estimated_budget: "480",
  team_size: "2",
  duration_weeks: "16",
};

export default function SubmitProposalPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    title: "",
    abstract: "",
    objectives: "",
    methodology: "",
    technologies: "",
    timeline: "",
    expected_outcomes: "",
    requested_resources: "",
    estimated_budget: "",
    team_size: "2",
    duration_weeks: "16",
    original_raw_text: "",
    original_filename: null,
  });

  const [uploading, setUploading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [uploadMsg, setUploadMsg] = useState("");

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    setUploadMsg("");
    setUploading(true);
    try {
      const parsed = await api.parseDocument(file);
      setForm((prev) => ({
        ...prev,
        title: parsed.title || prev.title,
        abstract: parsed.abstract || prev.abstract,
        objectives: parsed.objectives || prev.objectives,
        methodology: parsed.methodology || prev.methodology,
        technologies: (parsed.technologies || []).join(", "),
        timeline: parsed.timeline || prev.timeline,
        expected_outcomes: parsed.expected_outcomes || prev.expected_outcomes,
        requested_resources: (parsed.requested_resources || []).join(", "),
        estimated_budget:
          parsed.estimated_budget != null ? String(parsed.estimated_budget) : prev.estimated_budget,
        original_raw_text: parsed.original_raw_text || "",
        original_filename: parsed.original_filename || file.name,
      }));
      setUploadMsg(
        `Extracted fields from "${file.name}". Review or refine the extracted sections below before launching agents.`
      );
    } catch (err) {
      setError(err.message || "Failed to parse uploaded document.");
    } finally {
      setUploading(false);
    }
  };

  const splitCsv = (val) =>
    val
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const payload = {
        title: form.title,
        abstract: form.abstract,
        objectives: form.objectives,
        methodology: form.methodology,
        technologies: splitCsv(form.technologies),
        timeline: form.timeline,
        expected_outcomes: form.expected_outcomes,
        requested_resources: splitCsv(form.requested_resources),
        estimated_budget: form.estimated_budget !== "" ? parseFloat(form.estimated_budget) : null,
        team_size: parseInt(form.team_size || "1", 10),
        duration_weeks: parseInt(form.duration_weeks || "16", 10),
        original_raw_text: form.original_raw_text,
        original_filename: form.original_filename,
      };
      const created = await api.submitProposal(payload);
      navigate(`/proposals/${created.id}/progress`);
    } catch (err) {
      setError(err.message || "Failed to submit proposal");
      setSubmitting(false);
    }
  };

  const loadSample = (sample) => {
    setError("");
    setUploadMsg("");
    setForm({ ...sample, original_raw_text: "", original_filename: null });
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Submit Project Proposal</h1>
          <p className="text-sm text-slate-600 mt-0.5">
            Upload a PDF/DOCX file for automatic extraction or enter your proposal manually.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => loadSample(SAMPLE_FEASIBLE)}
            className="px-3 py-1.5 rounded-lg border border-emerald-200 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 text-xs font-semibold flex items-center gap-1.5"
          >
            <Wand2 className="w-3.5 h-3.5" />
            Sample: Feasible Proposal
          </button>
          <button
            type="button"
            onClick={() => loadSample(SAMPLE_CONFLICT)}
            className="px-3 py-1.5 rounded-lg border border-amber-200 bg-amber-50 hover:bg-amber-100 text-amber-800 text-xs font-semibold flex items-center gap-1.5"
          >
            <Sparkles className="w-3.5 h-3.5" />
            Sample: Resource Conflict (HITL)
          </button>
        </div>
      </div>

      {/* File Upload Zone */}
      <div className="card p-5 mb-6 border-dashed border-2 border-brand-200 bg-brand-50/30">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-brand-100 text-brand-700 flex items-center justify-center">
              <FileUp className="w-5 h-5" />
            </div>
            <div>
              <div className="font-semibold text-slate-900 text-sm">
                Upload Proposal Document (PDF or DOCX)
              </div>
              <div className="text-xs text-slate-500">
                PyPDF &amp; python-docx automatically extract sections while keeping your original text untouched.
              </div>
            </div>
          </div>
          <label className="px-4 py-2 rounded-lg bg-white border border-slate-300 hover:bg-slate-50 text-xs font-semibold text-slate-700 cursor-pointer shrink-0">
            {uploading ? "Extracting..." : "Choose PDF / DOCX"}
            <input
              type="file"
              accept=".pdf,.docx,.txt,.md"
              onChange={handleFileUpload}
              disabled={uploading}
              className="hidden"
            />
          </label>
        </div>
        {uploadMsg && (
          <div className="mt-3 text-xs text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2">
            {uploadMsg}
          </div>
        )}
      </div>

      {error && (
        <div className="mb-5 p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="card p-6 space-y-5">
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Project Title <span className="text-rose-500">*</span>
          </label>
          <input
            type="text"
            required
            minLength={4}
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            placeholder="e.g., Smart Campus Energy & Occupancy Optimizer"
            className="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Abstract &amp; Problem Statement
          </label>
          <textarea
            rows={3}
            value={form.abstract}
            onChange={(e) => setForm({ ...form, abstract: e.target.value })}
            placeholder="Describe the problem, motivation, and high-level solution..."
            className="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Project Objectives (one per line)
            </label>
            <textarea
              rows={4}
              value={form.objectives}
              onChange={(e) => setForm({ ...form, objectives: e.target.value })}
              placeholder="1. Build...&#10;2. Achieve F1 >= 0.85..."
              className="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Methodology &amp; System Architecture
            </label>
            <textarea
              rows={4}
              value={form.methodology}
              onChange={(e) => setForm({ ...form, methodology: e.target.value })}
              placeholder="Step 1: Data ingestion...&#10;Step 2: Model training / API..."
              className="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Technologies &amp; Frameworks (comma-separated)
            </label>
            <input
              type="text"
              value={form.technologies}
              onChange={(e) => setForm({ ...form, technologies: e.target.value })}
              placeholder="Python, FastAPI, React, Scikit-learn, ESP32"
              className="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Requested Hardware, Datasets &amp; Labs (comma-separated)
            </label>
            <input
              type="text"
              value={form.requested_resources}
              onChange={(e) => setForm({ ...form, requested_resources: e.target.value })}
              placeholder="ESP32, RTX 4090 Cluster, Kaggle Dataset"
              className="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Timeline &amp; Milestones
            </label>
            <textarea
              rows={3}
              value={form.timeline}
              onChange={(e) => setForm({ ...form, timeline: e.target.value })}
              placeholder="Weeks 1-4: Design; Weeks 5-10: Implementation; Weeks 11-16: Testing"
              className="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Expected Outcomes &amp; Evaluation Metrics
            </label>
            <textarea
              rows={3}
              value={form.expected_outcomes}
              onChange={(e) => setForm({ ...form, expected_outcomes: e.target.value })}
              placeholder="Deliverables, accuracy/latency benchmarks, unit test coverage..."
              className="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Estimated Budget (USD)
            </label>
            <input
              type="number"
              min="0"
              step="1"
              value={form.estimated_budget}
              onChange={(e) => setForm({ ...form, estimated_budget: e.target.value })}
              placeholder="e.g., 50 (Dept cap: $150)"
              className="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Team Size</label>
            <input
              type="number"
              min="1"
              max="10"
              value={form.team_size}
              onChange={(e) => setForm({ ...form, team_size: e.target.value })}
              className="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Duration (Weeks)
            </label>
            <input
              type="number"
              min="2"
              max="52"
              value={form.duration_weeks}
              onChange={(e) => setForm({ ...form, duration_weeks: e.target.value })}
              className="w-full px-3.5 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
        </div>

        <div className="pt-3 flex items-center justify-end gap-3 border-t border-slate-200">
          <button
            type="submit"
            disabled={submitting}
            className="px-6 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-sm flex items-center gap-2 shadow-sm disabled:opacity-60"
          >
            <Send className="w-4 h-4" />
            {submitting ? "Launching Multi-Agent Pipeline..." : "Submit & Run 4-Agent Evaluation"}
          </button>
        </div>
      </form>
    </div>
  );
}
