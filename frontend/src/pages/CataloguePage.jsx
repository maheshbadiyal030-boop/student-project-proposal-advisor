import React, { useEffect, useState } from "react";
import { BookOpen, Cpu, Plus, Search } from "lucide-react";
import { api } from "../api/client";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

export default function CataloguePage() {
  const { user } = useAuth();
  const [resources, setResources] = useState([]);
  const [guidelines, setGuidelines] = useState([]);
  const [rubric, setRubric] = useState([]);
  const [category, setCategory] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [q, setQ] = useState("");
  const [showAdd, setShowAdd] = useState(false);
  const [newRes, setNewRes] = useState({
    code: "",
    name: "",
    category: "hardware",
    status: "available",
    quantity: "1",
    specifications: "",
    constraints: "",
    cost_limit: "$0",
    location: "Department Lab",
    alternative_suggestions: "",
    keywords: "",
  });
  const [error, setError] = useState("");

  const fetchCatalogue = () => {
    api
      .getResources({ category, status: statusFilter, q })
      .then(setResources)
      .catch((e) => setError(e.message));
  };

  useEffect(() => {
    fetchCatalogue();
  }, [category, statusFilter, q]);

  useEffect(() => {
    api
      .getGuidelines()
      .then((res) => {
        setGuidelines(res.guidelines || []);
        setRubric(res.rubric || []);
      })
      .catch(() => {});
  }, []);

  const handleAddResource = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await api.createResource({
        ...newRes,
        keywords: newRes.keywords
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      });
      setShowAdd(false);
      fetchCatalogue();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      {/* Resource Catalogue */}
      <section>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-5">
          <div>
            <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
              <Cpu className="w-6 h-6 text-brand-600" />
              Departmental Resource Catalogue
            </h1>
            <p className="text-sm text-slate-600 mt-0.5">
              Authoritative inventory used by the Feasibility Agent. Unlisted items are never assumed available.
            </p>
          </div>
          {user?.role === "mentor" && (
            <button
              onClick={() => setShowAdd(!showAdd)}
              className="px-4 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold flex items-center gap-1.5 self-start"
            >
              <Plus className="w-4 h-4" />
              Add Catalogue Item
            </button>
          )}
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs">
            {error}
          </div>
        )}

        {showAdd && (
          <form onSubmit={handleAddResource} className="card p-5 mb-6 grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            <input
              required
              placeholder="Code (e.g. RES-HW-05)"
              value={newRes.code}
              onChange={(e) => setNewRes({ ...newRes, code: e.target.value })}
              className="px-3 py-2 rounded-lg border border-slate-300"
            />
            <input
              required
              placeholder="Resource Name"
              value={newRes.name}
              onChange={(e) => setNewRes({ ...newRes, name: e.target.value })}
              className="px-3 py-2 rounded-lg border border-slate-300 sm:col-span-2"
            />
            <select
              value={newRes.category}
              onChange={(e) => setNewRes({ ...newRes, category: e.target.value })}
              className="px-3 py-2 rounded-lg border border-slate-300 bg-white"
            >
              <option value="software">Software</option>
              <option value="hardware">Hardware</option>
              <option value="dataset">Dataset / API</option>
              <option value="compute">Compute</option>
              <option value="budget">Budget</option>
            </select>
            <select
              value={newRes.status}
              onChange={(e) => setNewRes({ ...newRes, status: e.target.value })}
              className="px-3 py-2 rounded-lg border border-slate-300 bg-white"
            >
              <option value="available">Available</option>
              <option value="limited">Limited</option>
              <option value="unavailable">Unavailable</option>
            </select>
            <input
              placeholder="Quantity"
              value={newRes.quantity}
              onChange={(e) => setNewRes({ ...newRes, quantity: e.target.value })}
              className="px-3 py-2 rounded-lg border border-slate-300"
            />
            <input
              placeholder="Specifications"
              value={newRes.specifications}
              onChange={(e) => setNewRes({ ...newRes, specifications: e.target.value })}
              className="px-3 py-2 rounded-lg border border-slate-300 sm:col-span-3"
            />
            <input
              placeholder="Constraints"
              value={newRes.constraints}
              onChange={(e) => setNewRes({ ...newRes, constraints: e.target.value })}
              className="px-3 py-2 rounded-lg border border-slate-300 sm:col-span-2"
            />
            <input
              placeholder="Keywords (comma-separated)"
              value={newRes.keywords}
              onChange={(e) => setNewRes({ ...newRes, keywords: e.target.value })}
              className="px-3 py-2 rounded-lg border border-slate-300"
            />
            <div className="sm:col-span-3 flex justify-end gap-2">
              <button type="button" onClick={() => setShowAdd(false)} className="px-4 py-2 rounded-lg border text-slate-600">
                Cancel
              </button>
              <button type="submit" className="px-4 py-2 rounded-lg bg-brand-600 text-white font-semibold">
                Save Resource
              </button>
            </div>
          </form>
        )}

        {/* Filters */}
        <div className="flex flex-wrap items-center gap-3 mb-4">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search tools, hardware, datasets, codes..."
              className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-300 text-xs bg-white"
            />
          </div>
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-300 text-xs bg-white"
          >
            <option value="all">All Categories</option>
            <option value="software">Software</option>
            <option value="hardware">Hardware</option>
            <option value="compute">Compute</option>
            <option value="dataset">Datasets &amp; APIs</option>
            <option value="budget">Budget</option>
          </select>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-300 text-xs bg-white"
          >
            <option value="all">All Statuses</option>
            <option value="available">Available</option>
            <option value="limited">Limited</option>
            <option value="unavailable">Unavailable</option>
          </select>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {resources.map((r) => (
            <div key={r.id} className="card p-4 text-xs space-y-2">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="font-bold text-brand-700 mr-2">{r.code}</span>
                  <span className="uppercase text-[10px] font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-600">
                    {r.category}
                  </span>
                  <h3 className="font-bold text-slate-900 text-sm mt-1">{r.name}</h3>
                </div>
                <StatusBadge status={r.status} />
              </div>
              <p className="text-slate-600">{r.specifications}</p>
              <div className="text-slate-500">
                <strong>Quantity:</strong> {r.quantity} • <strong>Location:</strong> {r.location}
              </div>
              {r.constraints && (
                <div className="text-amber-800 bg-amber-50 border border-amber-200 rounded px-2.5 py-1.5">
                  <strong>Constraints:</strong> {r.constraints}
                </div>
              )}
              {r.alternative_suggestions && (
                <div className="text-emerald-800 bg-emerald-50 border border-emerald-200 rounded px-2.5 py-1.5">
                  <strong>Recommended Alternative:</strong> {r.alternative_suggestions}
                </div>
              )}
            </div>
          ))}
        </div>
      </section>

      {/* Guidelines & Rubric */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <h2 className="font-bold text-slate-900 mb-3 flex items-center gap-2">
            <BookOpen className="w-4 h-4 text-brand-600" />
            Departmental Guidelines
          </h2>
          <div className="space-y-3">
            {guidelines.map((g) => (
              <div key={g.id} className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                <div className="font-bold text-slate-900">
                  <span className="text-brand-700 mr-1.5">{g.code}</span>
                  {g.title}
                </div>
                <p className="text-slate-600 mt-1">{g.description}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="card p-5">
          <h2 className="font-bold text-slate-900 mb-3">Evaluation Rubric (100 Points Total)</h2>
          <div className="space-y-3">
            {rubric.map((r) => (
              <div key={r.id} className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                <div className="flex justify-between font-bold text-slate-900">
                  <span>
                    <span className="text-brand-700 mr-1.5">{r.code}</span>
                    {r.title}
                  </span>
                  <span className="text-brand-700">{r.max_points} pts</span>
                </div>
                <p className="text-slate-600 mt-1">{r.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
