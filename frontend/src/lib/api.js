import { handleStandaloneApi } from "./standalone-backend.js";

const ENV_API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "").trim().replace(/\/+$/, "");
const SESSION_KEY = "neuroroute.session";

let _resolvedTransport = null; // { mode: "direct" | "proxy" | "standalone", base: string }

function isLocalHostname(host) {
  return !host || host === "localhost" || host === "127.0.0.1" || host === "[::1]";
}

async function resolveTransport() {
  if (typeof window === "undefined") {
    return { mode: "direct", base: ENV_API_BASE || "http://localhost:8000" };
  }
  if (_resolvedTransport) return _resolvedTransport;

  const currentHost = window.location.hostname;
  const envIsLocal = !ENV_API_BASE || ENV_API_BASE.includes("localhost") || ENV_API_BASE.includes("127.0.0.1");

  // Explicit remote public backend configured via NEXT_PUBLIC_API_BASE_URL
  if (ENV_API_BASE && !envIsLocal) {
    _resolvedTransport = { mode: "direct", base: ENV_API_BASE };
    return _resolvedTransport;
  }

  // Running locally (http://localhost:3000) -> check FastAPI at localhost:8000; fall back gracefully if backend stopped
  if (isLocalHostname(currentHost)) {
    const localBase = ENV_API_BASE || "http://localhost:8000";
    try {
      const ping = await fetch(`${localBase}/health`, { method: "GET" });
      if (ping.ok) {
        _resolvedTransport = { mode: "direct", base: localBase };
        return _resolvedTransport;
      }
    } catch {
      // If local uvicorn isn't running, fall through to standalone mode smoothly
    }
    _resolvedTransport = { mode: "standalone", base: "" };
    return _resolvedTransport;
  }

  // Deployed web host (e.g. *.vercel.app): check same-origin Next.js proxy (/api/v1/health), else use standalone engine
  try {
    const res = await fetch("/api/v1/health", { cache: "no-store" });
    if (res.ok) {
      const info = await res.json();
      if (info?.proxy_active) {
        _resolvedTransport = { mode: "proxy", base: "" };
        return _resolvedTransport;
      }
    }
  } catch {
    // Use standalone cleanly if health probe fails
  }

  _resolvedTransport = { mode: "standalone", base: "" };
  return _resolvedTransport;
}

export function resolveAssetUrl(url) {
  if (!url) return "";
  if (url.startsWith("http://") || url.startsWith("https://") || url.startsWith("data:") || url.startsWith("blob:")) {
    return url;
  }
  const normalized = url.startsWith("/") ? url : `/${url}`;
  if (_resolvedTransport?.mode === "direct") {
    return `${_resolvedTransport.base}${normalized}`;
  }
  if (_resolvedTransport?.mode === "proxy") {
    return normalized;
  }
  if (typeof window !== "undefined" && isLocalHostname(window.location.hostname)) {
    return `${ENV_API_BASE || "http://localhost:8000"}${normalized}`;
  }
  return normalized;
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

  const transport = await resolveTransport();
  if (transport.mode === "standalone") {
    return handleStandaloneApi(path, { ...options, headers });
  }

  let resp;
  try {
    resp = await fetch(`${transport.base}${path}`, {
      ...options,
      headers,
    });
  } catch (err) {
    // If direct/proxied server is unreachable mid-session, fall back seamlessly on non-local deployments
    if (typeof window !== "undefined" && !isLocalHostname(window.location.hostname)) {
      _resolvedTransport = { mode: "standalone", base: "" };
      return handleStandaloneApi(path, { ...options, headers });
    }
    throw err;
  }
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

export async function detectRuntimeMode() {
  const transport = await resolveTransport();
  return transport.mode;
}

export async function loginAccount(email, password) {
  const data = await apiRequest("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  setSession(data);
  return data;
}

export async function loginDemoJudge() {
  return loginAccount("admin@neuroroute.ai", "NeuroRouteAdmin123!");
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
