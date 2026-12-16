const API_BASE = "/api";

export function getToken() {
  return localStorage.getItem("advisor_token");
}

export function setToken(token) {
  if (token) {
    localStorage.setItem("advisor_token", token);
  } else {
    localStorage.removeItem("advisor_token");
  }
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    const rawText = await res.text().catch(() => "");
    if (rawText) {
      try {
        const errData = JSON.parse(rawText);
        message = errData.detail || JSON.stringify(errData);
      } catch {
        message = rawText;
      }
    }
    throw new Error(message);
  }

  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    return res.json();
  }
  return res;
}

export const api = {
  systemInfo: () => request("/system/info"),
  register: (data) => request("/auth/register", { method: "POST", body: JSON.stringify(data) }),
  login: (data) => request("/auth/login", { method: "POST", body: JSON.stringify(data) }),
  me: () => request("/auth/me"),

  getResources: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "")
    ).toString();
    return request(`/catalogue/resources${qs ? `?${qs}` : ""}`);
  },
  createResource: (data) => request("/catalogue/resources", { method: "POST", body: JSON.stringify(data) }),
  updateResource: (id, data) => request(`/catalogue/resources/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  getGuidelines: () => request("/catalogue/guidelines"),

  parseDocument: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/proposals/parse-document", { method: "POST", body: form });
  },
  submitProposal: (data) => request("/proposals", { method: "POST", body: JSON.stringify(data) }),
  uploadProposal: (formData) => request("/proposals/upload", { method: "POST", body: formData }),
  listProposals: () => request("/proposals"),
  getProposal: (id) => request(`/proposals/${id}`),
  getProposalStatus: (id) => request(`/proposals/${id}/status`),
  updateProposal: (id, data) => request(`/proposals/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  reanalyzeProposal: (id) => request(`/proposals/${id}/reanalyze`, { method: "POST" }),

  getMentorQueue: (statusFilter = "all") =>
    request(`/mentor/queue?status=${encodeURIComponent(statusFilter)}`),
  submitMentorDecision: (id, data) =>
    request(`/mentor/proposals/${id}/decision`, { method: "POST", body: JSON.stringify(data) }),

  downloadFile: async (id, fmt) => {
    const token = getToken();
    const res = await fetch(`${API_BASE}/proposals/${id}/download/${fmt}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Download failed" }));
      throw new Error(err.detail || "Download failed");
    }
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `revised_proposal_${id}.${fmt}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  },
};
