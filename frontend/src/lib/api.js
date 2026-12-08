const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
const SESSION_KEY = "neuroroute.session";

export function resolveAssetUrl(url) {
  if (!url) return "";
  if (url.startsWith("http://") || url.startsWith("https://") || url.startsWith("data:") || url.startsWith("blob:")) {
    return url;
  }
  return `${API_BASE}${url.startsWith("/") ? url : `/${url}`}`;
}

export function getSession() {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(SESSION_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function setSession(session) {
  if (typeof window === "undefined") return;
  if (!session) {
    window.localStorage.removeItem(SESSION_KEY);
    return;
  }
  window.localStorage.setItem(SESSION_KEY, JSON.stringify(session));
}

export function clearSession() {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(SESSION_KEY);
}

export async function apiRequest(path, options = {}) {
  const session = getSession();
  const headers = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (session?.access_token) {
    headers.Authorization = `Bearer ${session.access_token}`;
  }
  const resp = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });
  const isJson = (resp.headers.get("content-type") || "").includes("application/json");
  const data = isJson ? await resp.json() : await resp.blob();
  if (!resp.ok) {
    let msg = `HTTP ${resp.status}`;
    if (isJson) {
      if (Array.isArray(data?.detail)) {
        msg = data.detail
          .map((d) => (typeof d === "string" ? d : d?.msg || JSON.stringify(d)))
          .join("; ");
      } else if (data?.detail) {
        msg = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      } else {
        msg = "Request failed";
      }
    }
    const err = new Error(msg);
    err.status = resp.status;
    throw err;
  }
  return data;
}

export async function loginAccount(email, password) {
  const data = await apiRequest("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  setSession(data);
  return data;
}

export async function signupAccount(payload) {
  const data = await apiRequest("/api/v1/auth/signup", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  setSession(data);
  return data;
}

export async function fetchMe() {
  return apiRequest("/api/v1/me");
}

export async function listExperiments() {
  return apiRequest("/api/v1/experiments");
}

export async function createExperiment(payload) {
  return apiRequest("/api/v1/experiments", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function controlExperiment(id, action) {
  return apiRequest(`/api/v1/experiments/${id}/${action}`, { method: "POST" });
}

export async function updateExperimentConfig(id, payload) {
  return apiRequest(`/api/v1/experiments/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function getExperimentAnalytics(id) {
  return apiRequest(`/api/v1/experiments/${id}/analytics`);
}

export async function runLiveInference(payload) {
  return apiRequest("/api/v1/inference", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function submitFeedback(requestId, payload) {
  return apiRequest(`/api/v1/inference/${requestId}/feedback`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function startAutoStream(experimentId, intervalSeconds = 1.5, maxSteps = 50) {
  return apiRequest(`/api/v1/experiments/${experimentId}/auto-stream/start`, {
    method: "POST",
    body: JSON.stringify({ interval_seconds: intervalSeconds, max_steps: maxSteps }),
  });
}

export async function stopAutoStream(experimentId) {
  return apiRequest(`/api/v1/experiments/${experimentId}/auto-stream/stop`, { method: "POST" });
}

export async function getAutoStreamStatus(experimentId) {
  return apiRequest(`/api/v1/experiments/${experimentId}/auto-stream/status`);
}

export async function runCtrSweep(experimentId) {
  return apiRequest(`/api/v1/experiments/${experimentId}/automation/ctr-sweep`, {
    method: "POST",
  });
}

export async function simulateLiveVisitors(experimentId, count = 25) {
  return apiRequest(`/api/v1/experiments/${experimentId}/simulate-visitors?count=${count}`, {
    method: "POST",
  });
}

export async function getExperimentBudget(experimentId) {
  return apiRequest(`/api/v1/experiments/${experimentId}/budget`);
}

export async function updateExperimentBudget(experimentId, payload) {
  return apiRequest(`/api/v1/experiments/${experimentId}/budget`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function optimizeAllocation(experimentId, payload = {}) {
  return apiRequest(`/api/v1/experiments/${experimentId}/allocation/optimize`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function getAllocationHistory(experimentId) {
  return apiRequest(`/api/v1/experiments/${experimentId}/allocation/history`);
}

export async function getBudgetLedger(experimentId) {
  return apiRequest(`/api/v1/experiments/${experimentId}/ledger`);
}

export async function listRoutes(experimentId) {
  return apiRequest(`/api/v1/routes?experiment_id=${encodeURIComponent(experimentId)}`);
}

export async function uploadDataset(file, allowContinuous = false) {
  const form = new FormData();
  form.append("file", file);
  return apiRequest(`/api/v1/static/datasets/upload?allow_continuous=${allowContinuous}`, {
    method: "POST",
    body: form,
  });
}

export async function listDatasets() {
  return apiRequest("/api/v1/static/datasets");
}

export async function runStaticExperiment(payload) {
  return apiRequest("/api/v1/static/run", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function compareStaticModels(payload) {
  return apiRequest("/api/v1/static/compare", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchBenchmarkSuite(rounds = 300, budgetLimit = 4.0) {
  return apiRequest(`/api/v1/static/benchmark-suite?rounds=${rounds}&budget_limit=${budgetLimit}`);
}

export async function fetchGraphBenchmark(rounds = 300, budgetLimit = 3.0) {
  return apiRequest(`/api/v1/static/graph-benchmark?rounds=${rounds}&budget_limit=${budgetLimit}`);
}

export async function fetchAdminOverview() {
  return apiRequest("/api/v1/admin/overview");
}

export async function fetchAuditLogs() {
  return apiRequest("/api/v1/admin/audit-logs");
}

export async function uploadAdShowcaseCreatives({
  files,
  metadata = [],
  campaignName = "GrowKaro Live Ad Image Showcase",
  algorithm = "thompson_sampling",
  totalBudget = 500,
  experimentId = "",
  replaceExisting = true,
}) {
  const form = new FormData();
  for (const file of files) {
    form.append("files", file);
  }
  form.append("campaign_name", campaignName);
  form.append("algorithm", algorithm);
  form.append("total_budget", String(totalBudget));
  form.append("replace_existing", String(replaceExisting));
  form.append("metadata_json", JSON.stringify(metadata));
  if (experimentId) {
    form.append("experiment_id", experimentId);
  }
  return apiRequest("/api/v1/ad-showcase/upload", {
    method: "POST",
    body: form,
  });
}

export async function createSampleAdShowcase({
  campaignName = "GrowKaro Live Ad Image Showcase",
  algorithm = "thompson_sampling",
  totalBudget = 500,
  count = 6,
} = {}) {
  const params = new URLSearchParams({
    campaign_name: campaignName,
    algorithm,
    total_budget: String(totalBudget),
    count: String(count),
  });
  return apiRequest(`/api/v1/ad-showcase/sample-creatives?${params.toString()}`, {
    method: "POST",
  });
}

export async function downloadExperimentPdf(experimentId) {
  const blob = await apiRequest(`/api/v1/experiments/${experimentId}/report.pdf`);
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `growkaro-live-report-${experimentId.slice(0, 8)}.pdf`;
  a.click();
  URL.revokeObjectURL(url);
}

export async function downloadExperimentTsv(experimentId) {
  const blob = await apiRequest(`/api/v1/experiments/${experimentId}/report.tsv`);
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `growkaro-live-report-${experimentId.slice(0, 8)}.tsv`;
  a.click();
  URL.revokeObjectURL(url);
}

export async function downloadExperimentDocx(experimentId) {
  const blob = await apiRequest(`/api/v1/experiments/${experimentId}/report.docx`);
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `growkaro-live-report-${experimentId.slice(0, 8)}.docx`;
  a.click();
  URL.revokeObjectURL(url);
}
