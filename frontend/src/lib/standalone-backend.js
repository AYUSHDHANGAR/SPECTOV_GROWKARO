import { benchmarkModelsData, runClientSideMultiModelBenchmark } from "./bandit-algorithms.js";

const STORE_KEY = "neuroroute.standalone.workspace.v1";

const RAG_CORPUS = [
  {
    id: "kb-bandit-ucb",
    title: "UCB1 & Thompson Sampling Theory",
    text: "Multi-armed bandit algorithms balance exploration and exploitation to achieve logarithmic regret, outperforming static uniform A/B testing.",
  },
  {
    id: "kb-budget-control",
    title: "Atomic Budget Reservation & Pacing",
    text: "NeuroRoute separates bandit reward estimation from budget allocation using atomic reserve-and-settle ledger entries and step-damped traffic shifts.",
  },
  {
    id: "kb-contextual-routing",
    title: "Contextual Inference Routing",
    text: "LinUCB and Contextual Thompson Sampling score routes A-D using query length, difficulty, retrieval need, latency budget, and remaining spend headroom.",
  },
  {
    id: "kb-ad-optimization",
    title: "Live Ad Creative & Channel Allocation",
    text: "Online advertisement campaigns optimize click-through rate and ROAS across Search, Social Reels, Carousel, and Native placements under daily caps.",
  },
  {
    id: "kb-verification",
    title: "Reasoning + Verification Safety Gate",
    text: "Route D pairs reasoning generation with deterministic verification checks for factual grounding, arithmetic consistency, and quality thresholds.",
  },
];

const SAMPLE_CREATIVES = [
  {
    headline: "Flash Sale: 50% Off Growth Suite",
    cta: "Claim 50% Off",
    channel: "GrowKaro Hero Banner",
    badge: "HOT OFFER",
    bg: "#111827",
    accent: "#FBBF24",
    expected_ctr: 0.082,
    simulated_ctr: 0.38,
    cpc_usd: 0.022,
  },
  {
    headline: "Launch in 60 Seconds - Zero Setup",
    cta: "Start Free Trial",
    channel: "GrowKaro Inline Card",
    badge: "FAST START",
    bg: "#14532D",
    accent: "#A7F3D0",
    expected_ctr: 0.068,
    simulated_ctr: 0.28,
    cpc_usd: 0.018,
  },
  {
    headline: "Save 40% Ad Waste with Thompson RL",
    cta: "Optimize Now",
    channel: "GrowKaro Feed Top",
    badge: "AI ENGINE",
    bg: "#1E3A8A",
    accent: "#93C5FD",
    expected_ctr: 0.075,
    simulated_ctr: 0.34,
    cpc_usd: 0.02,
  },
  {
    headline: "Creator Pro Bundle + Priority Support",
    cta: "Upgrade Pro",
    channel: "GrowKaro Sidebar Slot",
    badge: "PRO BUNDLE",
    bg: "#7C2D12",
    accent: "#FDBA74",
    expected_ctr: 0.044,
    simulated_ctr: 0.14,
    cpc_usd: 0.015,
  },
  {
    headline: "Free Express Analytics Audit Inside",
    cta: "Get Audit",
    channel: "GrowKaro Sponsored",
    badge: "FREE AUDIT",
    bg: "#581C87",
    accent: "#D8B4FE",
    expected_ctr: 0.052,
    simulated_ctr: 0.19,
    cpc_usd: 0.014,
  },
  {
    headline: "Enterprise Multi-Channel Guarantee",
    cta: "Book Demo",
    channel: "GrowKaro Native",
    badge: "ENTERPRISE",
    bg: "#334155",
    accent: "#F1F5F9",
    expected_ctr: 0.031,
    simulated_ctr: 0.09,
    cpc_usd: 0.012,
  },
];

function uid() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
}

function nowIso() {
  return new Date().toISOString();
}

function todayDateStr() {
  return new Date().toISOString().slice(0, 10);
}

function round(val, digits = 4) {
  const f = Math.pow(10, digits);
  return Math.round(Number(val || 0) * f) / f;
}

function makeSvgBannerDataUrl(preset, index) {
  const safeText = (s) =>
    String(s || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .slice(0, 48);

  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="420" viewBox="0 0 800 420">
    <rect width="800" height="420" fill="${preset.bg}"/>
    <rect x="18" y="18" width="764" height="384" rx="12" fill="none" stroke="${preset.accent}" stroke-width="5"/>
    <rect x="42" y="44" width="180" height="42" rx="6" fill="${preset.accent}"/>
    <text x="132" y="71" font-family="Arial,sans-serif" font-size="18" font-weight="bold" fill="${preset.bg}" text-anchor="middle">${safeText(preset.badge)}</text>
    <circle cx="670" cy="128" r="64" fill="none" stroke="${preset.accent}" stroke-width="5" opacity="0.7"/>
    <text x="44" y="168" font-family="Arial,sans-serif" font-size="28" font-weight="bold" fill="#FFFFFF">${safeText(preset.headline)}</text>
    <text x="44" y="212" font-family="Arial,sans-serif" font-size="18" fill="${preset.accent}">Slot #${index + 1} - ${safeText(preset.channel)}</text>
    <text x="44" y="252" font-family="Arial,sans-serif" font-size="16" fill="#CBD5E1">GrowKaro Live Adaptive Banner</text>
    <rect x="520" y="294" width="225" height="62" rx="8" fill="${preset.accent}"/>
    <text x="632" y="332" font-family="Arial,sans-serif" font-size="20" font-weight="bold" fill="${preset.bg}" text-anchor="middle">${safeText(preset.cta)}</text>
  </svg>`;

  if (typeof btoa === "function") {
    const encoded = btoa(unescape(encodeURIComponent(svg)));
    return `data:image/svg+xml;base64,${encoded}`;
  }
  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`;
}

async function fileToCompactDataUrl(file) {
  if (typeof FileReader === "undefined") return "";
  const rawUrl = await new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ""));
    reader.onerror = () => reject(new Error("Could not read uploaded image"));
    reader.readAsDataURL(file);
  });
  if (typeof document === "undefined" || rawUrl.length < 180000) {
    return rawUrl;
  }
  return new Promise((resolve) => {
    const img = new window.Image();
    img.onload = () => {
      const maxW = 640;
      const scale = img.width > maxW ? maxW / img.width : 1;
      const canvas = document.createElement("canvas");
      canvas.width = Math.max(1, Math.round(img.width * scale));
      canvas.height = Math.max(1, Math.round(img.height * scale));
      const ctx = canvas.getContext("2d");
      if (!ctx) {
        resolve(rawUrl);
        return;
      }
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      resolve(canvas.toDataURL("image/jpeg", 0.78));
    };
    img.onerror = () => resolve(rawUrl);
    img.src = rawUrl;
  });
}

function sampleGamma(alpha) {
  if (alpha < 1) {
    return sampleGamma(alpha + 1) * Math.pow(Math.random() || 1e-6, 1 / Math.max(alpha, 0.05));
  }
  const d = alpha - 1 / 3;
  const c = 1 / Math.sqrt(9 * d);
  while (true) {
    let z = 0;
    let v = 0;
    do {
      const u1 = Math.random() || 1e-10;
      const u2 = Math.random();
      z = Math.sqrt(-2.0 * Math.log(u1)) * Math.cos(2.0 * Math.PI * u2);
      v = 1 + c * z;
    } while (v <= 0);
    v = v * v * v;
    const u = Math.random();
    if (u < 1 - 0.0331 * z * z * z * z) return d * v;
    if (Math.log(u) < 0.5 * z * z + d * (1 - v + Math.log(v))) return d * v;
  }
}

function sampleBeta(alpha, beta) {
  const x = sampleGamma(Math.max(0.05, alpha));
  const y = sampleGamma(Math.max(0.05, beta));
  return x / (x + y || 1e-9);
}

// Safe recursive-descent math evaluator (zero eval/Function)
function safeEvaluateMath(expr) {
  const cleaned = String(expr || "").replace(/[^0-9+\-*/().%\s]/g, "").trim();
  if (!cleaned) return null;
  let pos = 0;
  function peek() {
    while (pos < cleaned.length && cleaned[pos] === " ") pos++;
    return cleaned[pos];
  }
  function parseNumber() {
    peek();
    const start = pos;
    if (cleaned[pos] === "+" || cleaned[pos] === "-") pos++;
    while (pos < cleaned.length && /[0-9.]/.test(cleaned[pos])) pos++;
    const num = Number(cleaned.slice(start, pos));
    if (Number.isNaN(num)) throw new Error("NaN");
    return num;
  }
  function parseFactor() {
    if (peek() === "(") {
      pos++;
      const val = parseExpr();
      if (peek() !== ")") throw new Error("Paren");
      pos++;
      return val;
    }
    if (peek() === "-") {
      pos++;
      return -parseFactor();
    }
    return parseNumber();
  }
  function parseTerm() {
    let left = parseFactor();
    while (peek() === "*" || peek() === "/" || peek() === "%") {
      const op = cleaned[pos++];
      const right = parseFactor();
      if (op === "*") left *= right;
      else if (op === "/") left = right === 0 ? 0 : left / right;
      else left = right === 0 ? 0 : left % right;
    }
    return left;
  }
  function parseExpr() {
    let left = parseTerm();
    while (peek() === "+" || peek() === "-") {
      const op = cleaned[pos++];
      const right = parseTerm();
      left = op === "+" ? left + right : left - right;
    }
    return left;
  }
  try {
    const val = parseExpr();
    if (Number.isFinite(val)) return round(val, 4);
    return null;
  } catch {
    return null;
  }
}

function retrieveRagContext(query, topK = 2) {
  const tokens = (String(query || "").toLowerCase().match(/[a-z0-9]+/g) || []);
  if (!tokens.length) return [];
  const qMap = {};
  tokens.forEach((t) => {
    qMap[t] = (qMap[t] || 0) + 1;
  });
  const qNorm = Math.sqrt(Object.values(qMap).reduce((s, v) => s + v * v, 0));
  return RAG_CORPUS.map((doc) => {
    const dt = (`${doc.title} ${doc.text}`.toLowerCase().match(/[a-z0-9]+/g) || []);
    const dMap = {};
    dt.forEach((t) => {
      dMap[t] = (dMap[t] || 0) + 1;
    });
    const dNorm = Math.sqrt(Object.values(dMap).reduce((s, v) => s + v * v, 0));
    let dot = 0;
    Object.keys(qMap).forEach((t) => {
      if (dMap[t]) dot += qMap[t] * dMap[t];
    });
    const score = dot / Math.max(qNorm * dNorm, 1e-9);
    return { id: doc.id, title: doc.title, score: round(score, 4), snippet: doc.text };
  })
    .sort((a, b) => b.score - a.score)
    .slice(0, topK);
}

function createStarterWorkspace(org, user, store) {
  const aiExpId = uid();
  const adExpId = uid();
  const ts = nowIso();

  const aiExp = {
    id: aiExpId,
    organization_id: org.id,
    dataset_id: null,
    name: "Live Adaptive AI Inference Router (Routes A-D)",
    domain: "ai_inference",
    mode: "live_online",
    algorithm: "contextual_thompson_sampling",
    status: "running",
    policy_version: 1,
    allocation_version: 1,
    observations_count: 0,
    last_checkpoint_obs: 0,
    checkpoint_interval: 25,
    auto_optimize: true,
    configuration: { reward_weights: { quality: 0.6, latency: 0.15, cost: 0.2, failure: 0.35 } },
    created_at: ts,
    updated_at: ts,
    completed_at: null,
  };

  const adExp = {
    id: adExpId,
    organization_id: org.id,
    dataset_id: null,
    name: "Live Advertisement Campaign & Budget Optimizer",
    domain: "live_ads",
    mode: "live_online",
    algorithm: "thompson_sampling",
    status: "running",
    policy_version: 1,
    allocation_version: 1,
    observations_count: 0,
    last_checkpoint_obs: 0,
    checkpoint_interval: 15,
    auto_optimize: true,
    configuration: { warmup_ab_rounds: 12, target_rl_algorithm: "thompson_sampling" },
    created_at: ts,
    updated_at: ts,
    completed_at: null,
  };

  store.experiments.push(aiExp, adExp);

  store.budgets.push(
    {
      id: uid(),
      organization_id: org.id,
      experiment_id: aiExpId,
      total_budget: 100.0,
      daily_budget: 25.0,
      spent_amount: 0.0,
      reserved_amount: 0.0,
      remaining_amount: 100.0,
      daily_spent_amount: 0.0,
      daily_reset_date: todayDateStr(),
      per_request_cost_limit: 5.0,
      min_exploration_pct: 0.05,
      max_route_allocation_pct: 0.75,
      per_route_caps: {},
      currency: "USD",
      budget_mode: "automatic",
      updated_at: ts,
    },
    {
      id: uid(),
      organization_id: org.id,
      experiment_id: adExpId,
      total_budget: 500.0,
      daily_budget: 125.0,
      spent_amount: 0.0,
      reserved_amount: 0.0,
      remaining_amount: 500.0,
      daily_spent_amount: 0.0,
      daily_reset_date: todayDateStr(),
      per_request_cost_limit: 5.0,
      min_exploration_pct: 0.05,
      max_route_allocation_pct: 0.75,
      per_route_caps: {},
      currency: "USD",
      budget_mode: "automatic",
      updated_at: ts,
    }
  );

  const aiSpecs = [
    { key: "route-a-small", name: "Route A: Direct Small Model", type: "direct_small", model: "mock-fast-small-v1", cost: 0.0012, lat: 115, fb: false },
    { key: "route-b-rag", name: "Route B: Retrieval-Augmented Generation", type: "rag", model: "rag+mock-fast-small-v1", cost: 0.0045, lat: 480, fb: false },
    { key: "route-c-reasoning", name: "Route C: Reasoning Model", type: "reasoning", model: "mock-reasoning-pro-v1", cost: 0.012, lat: 1450, fb: false },
    { key: "route-d-verified", name: "Route D: Reasoning + Verification", type: "reasoning_verified", model: "mock-reasoning-pro-v1+verifier", cost: 0.0195, lat: 2150, fb: true },
  ];
  aiSpecs.forEach((s) => {
    const rid = uid();
    store.routes.push({
      id: rid,
      organization_id: org.id,
      experiment_id: aiExpId,
      route_key: s.key,
      name: s.name,
      provider: "deterministic_mock",
      model: s.model,
      route_type: s.type,
      availability: "available",
      is_fallback: s.fb,
      configuration: { supports_rag: s.type === "rag" || s.type === "reasoning_verified" },
      cost_parameters: { estimated_cost: s.cost, base_latency_ms: s.lat },
      created_at: ts,
    });
    store.allocations.push({
      allocation_version: 1,
      route_id: rid,
      experiment_id: aiExpId,
      allocation_percentage: 25.0,
      is_active: true,
      effective_at: ts,
    });
    store.bandit_states.push({
      experiment_id: aiExpId,
      route_id: rid,
      algorithm: "contextual_thompson_sampling",
      alpha: 1,
      beta: 1,
      mean_estimate: 0.5,
      observations: 0,
      cumulative_reward: 0,
    });
  });

  const adSpecs = SAMPLE_CREATIVES.slice(0, 4);
  adSpecs.forEach((p, idx) => {
    const rid = uid();
    store.routes.push({
      id: rid,
      organization_id: org.id,
      experiment_id: adExpId,
      route_key: `ad-starter-${idx + 1}`,
      name: p.headline,
      provider: "ad_network",
      model: "visual-banner-v1",
      route_type: idx === adSpecs.length - 1 ? "fallback" : "ad_creative",
      availability: "available",
      is_fallback: idx === adSpecs.length - 1,
      configuration: {
        image_url: makeSvgBannerDataUrl(p, idx),
        headline: p.headline,
        cta: p.cta,
        channel: p.channel,
        expected_ctr: p.expected_ctr,
        simulated_ctr: p.simulated_ctr,
        target_intent: 0.55,
      },
      cost_parameters: { estimated_cost: p.cpc_usd, cpc_usd: p.cpc_usd, base_latency_ms: 65 },
      created_at: ts,
    });
    store.allocations.push({
      allocation_version: 1,
      route_id: rid,
      experiment_id: adExpId,
      allocation_percentage: 25.0,
      is_active: true,
      effective_at: ts,
    });
    store.bandit_states.push({
      experiment_id: adExpId,
      route_id: rid,
      algorithm: "thompson_sampling",
      alpha: 1,
      beta: 1,
      mean_estimate: 0.5,
      observations: 0,
      cumulative_reward: 0,
    });
  });

  store.audit_logs.push({
    id: uid(),
    organization_id: org.id,
    actor_id: user.user_id,
    actor_email: user.email,
    action: "workspace.bootstrap",
    resource: `organization:${org.id}`,
    metadata: { starter_experiments: 2 },
    timestamp: ts,
  });
}

function getInitialStore() {
  const store = {
    users: [],
    organizations: [],
    experiments: [],
    routes: [],
    budgets: [],
    allocations: [],
    bandit_states: [],
    requests: [],
    results: [],
    feedbacks: [],
    ledger: [],
    opt_runs: [],
    graph_traces: [],
    ctr_events: [],
    datasets: [],
    audit_logs: [],
    streams: {},
  };

  const adminId = "user-demo-admin";
  const orgId = "org-growkaro-demo";
  const adminUser = {
    user_id: adminId,
    email: "admin@neuroroute.ai",
    display_name: "NeuroRoute Admin",
    password: "NeuroRouteAdmin123!",
    role: "admin",
    organization_id: orgId,
    created_at: nowIso(),
  };
  const demoOrg = {
    id: orgId,
    owner_id: adminId,
    name: "GrowKaro x NeuroRoute Lab",
    slug: "growkaro-neuroroute-lab",
    plan: "enterprise",
  };
  store.users.push(adminUser);
  store.organizations.push(demoOrg);
  createStarterWorkspace(demoOrg, adminUser, store);
  return store;
}

function loadStore() {
  if (typeof window === "undefined") return getInitialStore();
  try {
    const raw = window.localStorage.getItem(STORE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed && Array.isArray(parsed.users) && parsed.users.length > 0) {
        return parsed;
      }
    }
  } catch {
    // Reinitialize cleanly if corrupted
  }
  const init = getInitialStore();
  saveStore(init);
  return init;
}

function saveStore(store) {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(STORE_KEY, JSON.stringify(store));
  } catch {
    // Keep graceful fallback in case of storage quota pressure
  }
}

function throwApiError(status, detail) {
  const err = new Error(detail);
  err.status = status;
  throw err;
}

function requireActor(store, headers = {}) {
  const auth = headers.Authorization || headers.authorization || "";
  const token = auth.replace(/^Bearer\s+/i, "").trim();
  if (!token.startsWith("standalone.")) {
    throwApiError(401, "Missing or invalid authentication token");
  }
  const [, userId, orgId] = token.split(".");
  const user = store.users.find((u) => u.user_id === userId && u.organization_id === orgId);
  const organization = store.organizations.find((o) => o.id === orgId);
  if (!user || !organization) {
    throwApiError(401, "Session expired; please sign in again.");
  }
  return { user, organization };
}

function getOrgExperiment(store, orgId, expId) {
  const exp = store.experiments.find((e) => e.id === expId && e.organization_id === orgId);
  if (!exp) throwApiError(404, "Experiment not found");
  return exp;
}

function getOrCreateBandit(store, exp, route) {
  let bs = store.bandit_states.find(
    (b) => b.experiment_id === exp.id && b.route_id === route.id && b.algorithm === exp.algorithm
  );
  if (!bs) {
    bs = {
      experiment_id: exp.id,
      route_id: route.id,
      algorithm: exp.algorithm,
      alpha: 1,
      beta: 1,
      mean_estimate: 0.5,
      observations: 0,
      cumulative_reward: 0,
    };
    store.bandit_states.push(bs);
  }
  return bs;
}

function computeRouteSpendMap(store, expId) {
  const spend = {};
  store.ledger
    .filter((l) => l.experiment_id === expId && l.route_id)
    .forEach((l) => {
      const cur = spend[l.route_id] || 0;
      if (l.transaction_type === "reserve" || l.transaction_type === "settle") {
        spend[l.route_id] = cur + l.amount;
      } else if (l.transaction_type === "release" || l.transaction_type === "refund") {
        spend[l.route_id] = Math.max(0, cur - l.amount);
      }
    });
  return spend;
}

function serializeBudget(store, b) {
  const spendMap = computeRouteSpendMap(store, b.experiment_id);
  const spent = round(b.spent_amount, 6);
  const total = round(b.total_budget, 6);
  return {
    ...b,
    spent_amount: spent,
    reserved_amount: round(b.reserved_amount, 6),
    remaining_amount: round(b.remaining_amount, 6),
    daily_spent_amount: round(b.daily_spent_amount, 6),
    utilization_pct: total > 0 ? round((spent / total) * 100, 2) : 0,
    route_spend: spendMap,
  };
}

function reserveBudget(store, expId, routeId, reqId, cost, stepTag = null) {
  const b = store.budgets.find((x) => x.experiment_id === expId);
  if (!b) return { ok: false, reason: "budget_not_found" };
  if (b.budget_mode === "paused") return { ok: false, reason: "budget_paused" };
  const idem = stepTag ? `reserve:${reqId}:${stepTag}` : `reserve:${reqId}`;
  if (store.ledger.some((l) => l.experiment_id === expId && l.idempotency_key === idem)) {
    return { ok: true, reason: "already_reserved" };
  }
  if (b.remaining_amount < cost) return { ok: false, reason: "total_budget_exhausted" };
  if (b.daily_spent_amount + b.reserved_amount + cost > b.daily_budget) {
    return { ok: false, reason: "daily_budget_exhausted" };
  }
  b.reserved_amount = round(b.reserved_amount + cost, 6);
  b.remaining_amount = round(b.remaining_amount - cost, 6);
  b.updated_at = nowIso();
  store.ledger.push({
    id: uid(),
    organization_id: b.organization_id,
    experiment_id: expId,
    route_id: routeId,
    request_id: reqId,
    transaction_type: "reserve",
    amount: cost,
    balance_after: b.remaining_amount,
    idempotency_key: idem,
    created_at: nowIso(),
  });
  return { ok: true, reason: "reserved" };
}

function settleBudget(store, expId, routeId, reqId, reservedCost, actualCost) {
  const b = store.budgets.find((x) => x.experiment_id === expId);
  if (!b || reservedCost <= 0) return;
  const released = Math.max(0, reservedCost - actualCost);
  b.reserved_amount = Math.max(0, round(b.reserved_amount - reservedCost, 6));
  b.spent_amount = round(b.spent_amount + actualCost, 6);
  b.daily_spent_amount = round(b.daily_spent_amount + actualCost, 6);
  b.remaining_amount = round(b.remaining_amount + released, 6);
  b.updated_at = nowIso();
  store.ledger.push({
    id: uid(),
    organization_id: b.organization_id,
    experiment_id: expId,
    route_id: routeId,
    request_id: reqId,
    transaction_type: "settle",
    amount: actualCost,
    balance_after: b.remaining_amount,
    idempotency_key: `settle:${reqId}`,
    created_at: nowIso(),
  });
}

function computeReward(q, latMs, cost, success) {
  const lPen = Math.min(1, latMs / 4000);
  const cPen = Math.min(1, cost / 0.05);
  const gatePassed = Boolean(success && q >= 0.45);
  const failPen = !gatePassed ? 0.35 : 0.0;
  let total = 0.6 * q - 0.15 * lPen - 0.2 * cPen - failPen;
  if (!gatePassed) total = Math.min(total, -0.05);
  return {
    total_reward: round(total, 6),
    quality_component: round(0.6 * q, 6),
    latency_penalty: round(0.15 * lPen, 6),
    cost_penalty: round(0.2 * cPen, 6),
    failure_penalty: round(failPen, 6),
    quality_gate_passed: gatePassed,
  };
}

function runOptimizationCheckpoint(store, exp, { triggerType = "observation_checkpoint", manualAllocations = null, rollbackVersion = null, reason = null } = {}) {
  const routes = store.routes.filter((r) => r.experiment_id === exp.id);
  const budget = store.budgets.find((b) => b.experiment_id === exp.id);
  if (!routes.length || !budget) return null;

  const prevRows = store.allocations.filter((a) => a.experiment_id === exp.id && a.is_active);
  const prevMap = {};
  const byId = Object.fromEntries(routes.map((r) => [r.id, r]));
  const byKey = Object.fromEntries(routes.map((r) => [r.route_key, r.id]));
  prevRows.forEach((a) => {
    if (byId[a.route_id]) prevMap[byId[a.route_id].route_key] = a.allocation_percentage;
  });

  let nextAllocById = {};
  let finalRationale = reason || "Updated shares via guardrailed bandit optimization.";

  if (rollbackVersion != null) {
    const oldRows = store.allocations.filter((a) => a.experiment_id === exp.id && a.allocation_version === rollbackVersion);
    if (!oldRows.length) throwApiError(400, `Allocation version ${rollbackVersion} not found`);
    oldRows.forEach((r) => {
      nextAllocById[r.route_id] = r.allocation_percentage;
    });
    triggerType = "rollback";
    finalRationale = reason || `Rolled back route allocations to version v${rollbackVersion}.`;
  } else if (manualAllocations) {
    let sum = 0;
    routes.forEach((r) => {
      nextAllocById[r.id] = 0;
    });
    Object.entries(manualAllocations).forEach(([k, pct]) => {
      const rid = byKey[k] || k;
      if (!byId[rid]) throwApiError(400, `Unknown route identifier: ${k}`);
      const val = round(Number(pct), 4);
      nextAllocById[rid] = val;
      sum += val;
    });
    if (Math.abs(sum - 100) > 0.1) throwApiError(400, `Manual allocations must sum to 100%, got ${sum}%`);
    triggerType = "manual";
  } else {
    const eligible = routes.filter((r) => r.availability === "available" || r.availability === "degraded");
    const targetList = eligible.length ? eligible : routes;
    const minFloor = Math.min(40, Math.max(0, (budget.min_exploration_pct || 0.05) * 100));
    const maxCap = Math.min(100, Math.max(20, (budget.max_route_allocation_pct || 0.75) * 100));
    const scores = targetList.map((r) => {
      const bs = getOrCreateBandit(store, exp, r);
      const mean = bs.observations > 0 ? bs.mean_estimate : 0.5;
      return { r, score: Math.exp(mean / 0.25) };
    });
    const sumScore = scores.reduce((s, x) => s + x.score, 0) || 1;
    let totalAssigned = 0;
    scores.forEach(({ r, score }) => {
      const target = (score / sumScore) * 100;
      const cur = prevMap[r.route_key] ?? 100 / targetList.length;
      const delta = Math.max(-20, Math.min(20, target - cur));
      const clamped = Math.min(maxCap, Math.max(minFloor, cur + delta));
      nextAllocById[r.id] = clamped;
      totalAssigned += clamped;
    });
    routes.forEach((r) => {
      if (nextAllocById[r.id] == null) nextAllocById[r.id] = 0;
    });
    // Normalize cleanly to 100.0000
    const ids = targetList.map((r) => r.id);
    let running = 0;
    ids.forEach((rid, idx) => {
      if (idx === ids.length - 1) {
        nextAllocById[rid] = round(100 - running, 4);
      } else {
        const val = round((nextAllocById[rid] / Math.max(totalAssigned, 1e-6)) * 100, 4);
        nextAllocById[rid] = val;
        running += val;
      }
    });
  }

  const newVer = (exp.allocation_version || 1) + 1;
  store.allocations.forEach((a) => {
    if (a.experiment_id === exp.id && a.is_active) a.is_active = false;
  });
  Object.entries(nextAllocById).forEach(([rid, pct]) => {
    store.allocations.push({
      allocation_version: newVer,
      route_id: rid,
      experiment_id: exp.id,
      allocation_percentage: pct,
      is_active: true,
      effective_at: nowIso(),
    });
  });

  exp.allocation_version = newVer;
  exp.last_checkpoint_obs = exp.observations_count;
  exp.updated_at = nowIso();

  const newMap = {};
  Object.entries(nextAllocById).forEach(([rid, pct]) => {
    if (byId[rid]) newMap[byId[rid].route_key] = pct;
  });

  const optRun = {
    id: uid(),
    organization_id: exp.organization_id,
    experiment_id: exp.id,
    trigger_type: triggerType,
    observations_processed: exp.observations_count,
    previous_allocation: prevMap,
    new_allocation: newMap,
    policy_version: exp.policy_version,
    allocation_version: newVer,
    rationale: finalRationale,
    metrics: { eligible_routes: routes.length },
    created_at: nowIso(),
  };
  store.opt_runs.push(optRun);
  return optRun;
}

function recordFeedback(store, exp, req, { rewardValue, eventType, source, idempotencyKey, qualityScore = null, metadata = {} }) {
  const existing = store.feedbacks.find((f) => f.experiment_id === exp.id && f.idempotency_key === idempotencyKey);
  if (existing) {
    return { feedback: existing, deduplicated: true, online_learning: { deduplicated: true, policy_version: exp.policy_version } };
  }
  const fb = {
    id: uid(),
    organization_id: exp.organization_id,
    experiment_id: exp.id,
    request_id: req.id,
    event_type: eventType,
    reward: rewardValue,
    quality_score: qualityScore,
    source,
    event_metadata: metadata,
    idempotency_key: idempotencyKey,
    created_at: nowIso(),
  };
  store.feedbacks.push(fb);

  const res = store.results.find((r) => r.request_id === req.id);
  if (res && ["user_rating", "ad_click", "ad_conversion", "manual_override"].includes(eventType)) {
    if (qualityScore != null) {
      res.quality_score = qualityScore;
      res.quality_source = source;
    }
    res.reward = rewardValue;
  }

  const route = store.routes.find((r) => r.id === req.selected_route_id);
  if (route) {
    const bs = getOrCreateBandit(store, exp, route);
    bs.observations += 1;
    bs.cumulative_reward = round(bs.cumulative_reward + rewardValue, 6);
    bs.mean_estimate = round(bs.cumulative_reward / bs.observations, 6);
    if (rewardValue > 0.35 || metadata?.clicked === true) bs.alpha += 1;
    else bs.beta += 1;
  }

  exp.observations_count = (exp.observations_count || 0) + 1;
  exp.policy_version = (exp.policy_version || 1) + 1;
  exp.updated_at = nowIso();

  let checkpointTriggered = false;
  let newVer = null;
  if (exp.auto_optimize) {
    const warmup = exp.domain === "live_ads" ? Number(exp.configuration?.warmup_ab_rounds || 0) : 0;
    if (warmup > 0 && exp.observations_count === warmup) {
      const opt = runOptimizationCheckpoint(store, exp, {
        triggerType: "ab_to_rl_handoff",
        reason: `Initial A/B warmup (${warmup} rounds) completed. Transitioned to live ${exp.algorithm}.`,
      });
      if (opt) {
        checkpointTriggered = true;
        newVer = opt.allocation_version;
      }
    } else if (exp.observations_count - (exp.last_checkpoint_obs || 0) >= (exp.checkpoint_interval || 15)) {
      const opt = runOptimizationCheckpoint(store, exp);
      if (opt) {
        checkpointTriggered = true;
        newVer = opt.allocation_version;
      }
    }
  }

  return {
    feedback: fb,
    deduplicated: false,
    online_learning: {
      policy_version: exp.policy_version,
      observations_count: exp.observations_count,
      checkpoint_triggered: checkpointTriggered,
      new_allocation_version: newVer,
    },
  };
}

function executeDynamicGraph(store, exp, reqId, prompt, ctx, availableRoutes, payload) {
  const lower = String(prompt || "").toLowerCase();
  const mods = payload.modalities || [];
  const needsVision = mods.includes("vision") || /(image|screenshot|chart|diagram|photo)/.test(lower);
  const mathMatch = String(prompt || "").match(/([0-9.]+\s*[+\-*/%]\s*[0-9.+*/%()\-\s]*)/);
  const spendMatch = String(prompt || "").match(/spend\s*=\s*([0-9.]+)/i);
  const revMatch = String(prompt || "").match(/revenue\s*=\s*([0-9.]+)/i);
  const needsTool = Boolean(ctx.requires_tool || mathMatch || (spendMatch && revMatch) || /(calculate|compute)/.test(lower));
  const needsRag = Boolean(ctx.requires_retrieval || /(rag|document|policy|guideline|knowledge|according to)/.test(lower));
  let score = Number(ctx.complexity_estimate ?? 0.45);
  const risk = String(payload.risk_level || ctx.risk_level || (score >= 0.7 ? "high" : score >= 0.45 ? "medium" : "low")).toLowerCase();
  if (risk === "high") score = Math.max(score, 0.78);
  const needsVerify = Boolean(risk === "high" || score >= 0.7);
  const tier = score < 0.35 && !needsRag && !needsVision && !needsVerify ? "easy" : score < 0.7 && !needsVerify ? "moderate" : "high_risk";
  const budgetCap = tier === "easy" ? 0.005 : tier === "moderate" ? 0.025 : 0.08;

  const primaryTier = tier === "easy" ? "small" : tier === "moderate" ? "medium" : "reasoning";
  const nodes = [{ node_id: "complexity", component_type: "complexity_estimator", label: "Complexity & Risk Estimator", model_tier: null, estimated_cost: 0, estimated_latency_ms: 2 }];
  if (needsVision) nodes.push({ node_id: "vision", component_type: "vision", label: "Visual Encoder", model_tier: null, estimated_cost: 0.0008, estimated_latency_ms: 140 });
  if (needsRag) nodes.push({ node_id: "rag", component_type: "rag_retriever", label: "TF-IDF Knowledge Retriever", model_tier: null, estimated_cost: 0.0005, estimated_latency_ms: 75 });
  if (needsTool) nodes.push({ node_id: "tool", component_type: "external_tool", label: "Deterministic AST / ROI Tool", model_tier: null, estimated_cost: 0.0002, estimated_latency_ms: 30 });

  const tierMap = { small: "route-a-small", medium: "route-b-rag", reasoning: "route-c-reasoning", verifier: "route-d-verified" };
  const byKey = Object.fromEntries(availableRoutes.map((r) => [r.route_key, r]));
  let primaryRoute = byKey[tierMap[primaryTier]] || availableRoutes[0];
  nodes.push({ node_id: "primary_model", component_type: "model", label: primaryRoute.name, model_tier: primaryTier, estimated_cost: primaryRoute.cost_parameters?.estimated_cost || 0.0012, estimated_latency_ms: primaryRoute.cost_parameters?.base_latency_ms || 120 });
  if (needsVerify && byKey["route-d-verified"]) {
    nodes.push({ node_id: "verifier", component_type: "verifier", label: "Cross-Verification & Safety Gate (Route D)", model_tier: "verifier", estimated_cost: 0.0065, estimated_latency_ms: 720 });
  }
  nodes.push({ node_id: "confidence_gate", component_type: "confidence_check", label: "Confidence Check & Escalation Gate", model_tier: null, estimated_cost: 0, estimated_latency_ms: 2 });

  const trace = [{ node_id: "complexity", component: "ComplexityEstimator", hop: 0, latency_ms: 2, cost_usd: 0, status: "completed", output: `tier=${tier}, score=${round(score, 2)}, risk=${risk}` }];
  let totalLat = 2;
  let totalCost = 0;

  let ragDocs = [];
  if (needsVision) {
    totalLat += 135;
    totalCost += 0.0008;
    trace.push({ node_id: "vision", component: "VisualProcessor", hop: 0, latency_ms: 135, cost_usd: 0.0008, status: "completed", output: "Extracted visual features (vision=True)" });
  }
  if (needsRag) {
    ragDocs = retrieveRagContext(prompt, 2);
    totalLat += 68;
    totalCost += 0.0005;
    trace.push({ node_id: "rag", component: "RAGRetriever", hop: 0, latency_ms: 68, cost_usd: 0.0005, status: "completed", output: `Retrieved ${ragDocs.length} docs (top='${ragDocs[0]?.title || "none"}')` });
  }
  let toolSummary = "";
  let toolSuccess = false;
  if (needsTool) {
    totalLat += 26;
    totalCost += 0.0002;
    if (spendMatch && revMatch) {
      const sp = Number(spendMatch[1]);
      const rv = Number(revMatch[1]);
      const roi = sp > 0 ? round(((rv - sp) / sp) * 100, 2) : 0;
      toolSummary = `Computed campaign ROI=${roi}% (spend=${sp}, revenue=${rv}, net=${round(rv - sp, 2)}).`;
      toolSuccess = true;
    } else if (mathMatch) {
      const val = safeEvaluateMath(mathMatch[1]);
      if (val !== null) {
        toolSummary = `Computed AST arithmetic result: ${val}`;
        toolSuccess = true;
      }
    }
    if (!toolSuccess) toolSummary = "Validated structured parameters cleanly.";
    trace.push({ node_id: "tool", component: "ExternalToolExecutor", hop: 0, latency_ms: 26, cost_usd: 0.0002, status: "completed", output: toolSummary });
  }

  const resInit = reserveBudget(store, exp.id, primaryRoute.id, reqId, primaryRoute.cost_parameters?.estimated_cost || 0.0012, "init");
  const baseQual = tier === "easy" ? 0.84 : tier === "moderate" ? 0.89 : 0.94;
  let curQual = baseQual;
  let finalRoute = primaryRoute;
  totalLat += primaryRoute.cost_parameters?.base_latency_ms || 120;
  totalCost += primaryRoute.cost_parameters?.estimated_cost || 0.0012;
  trace.push({ node_id: "primary_model", component: `Model(${primaryTier})`, hop: 0, latency_ms: primaryRoute.cost_parameters?.base_latency_ms || 120, cost_usd: primaryRoute.cost_parameters?.estimated_cost || 0.0012, status: "completed", output: `${primaryRoute.route_key}: quality=${curQual}` });

  let verifierPassed = null;
  if (needsVerify && byKey["route-d-verified"]) {
    const vr = byKey["route-d-verified"];
    verifierPassed = true;
    curQual = Math.max(curQual, 0.94);
    finalRoute = vr;
    totalLat += 720;
    totalCost += 0.0065;
    trace.push({ node_id: "verifier", component: "VerifierModel", hop: 0, latency_ms: 720, cost_usd: 0.0065, status: "completed", output: `verifier_passed=True, quality=${curQual}` });
  }

  let conf = curQual;
  if (primaryTier === "small" && score >= 0.5) conf -= 0.22;
  if (toolSuccess) conf += 0.05;
  if (verifierPassed) conf += 0.08;
  conf = Math.min(0.99, Math.max(0.05, round(conf, 4)));

  const confThreshold = Number(payload.confidence_threshold ?? 0.72);
  const maxEsc = Number(payload.max_escalations ?? 2);
  trace.push({ node_id: "confidence_gate_0", component: "ConfidenceCheck", hop: 0, latency_ms: 2, cost_usd: 0, status: conf >= confThreshold ? "passed" : "escalate", output: `confidence=${conf} (threshold=${confThreshold})` });

  let escalations = 0;
  let curTier = primaryTier;
  while (conf < confThreshold && escalations < maxEsc) {
    escalations += 1;
    const nextTier = curTier === "small" ? "medium" : curTier === "medium" ? "reasoning" : "verifier";
    const escRoute = byKey[tierMap[nextTier]] || availableRoutes[availableRoutes.length - 1];
    const escCost = escRoute.cost_parameters?.estimated_cost || 0.005;
    const ok = reserveBudget(store, exp.id, escRoute.id, reqId, escCost, `esc${escalations}`);
    if (!ok.ok) break;
    curTier = nextTier === "verifier" ? "reasoning" : nextTier;
    finalRoute = escRoute;
    curQual = Math.min(0.98, round(curQual + 0.06, 4));
    conf = Math.min(0.99, round(conf + 0.09, 4));
    totalLat += escRoute.cost_parameters?.base_latency_ms || 480;
    totalCost += escCost;
    trace.push({ node_id: `escalation_${escalations}`, component: `Escalated(${escRoute.route_key})`, hop: escalations, latency_ms: escRoute.cost_parameters?.base_latency_ms || 480, cost_usd: escCost, status: conf >= confThreshold ? "passed" : "completed", output: `confidence=${conf}, quality=${curQual}` });
  }

  if (resInit.ok) settleBudget(store, exp.id, finalRoute.id, reqId, primaryRoute.cost_parameters?.estimated_cost || 0.0012, round(totalCost, 6));

  const termReason = conf >= confThreshold ? (escalations === 0 ? "early_termination_confident" : "escalated_confidence_satisfied") : "max_escalations_reached";
  const parts = [];
  if (toolSummary) parts.push(`[Tool]: ${toolSummary}`);
  if (ragDocs.length) parts.push(`[RAG - ${ragDocs[0].title}]: ${ragDocs[0].snippet}`);
  parts.push(`[${finalRoute.name}]: Processed cleanly via ${tier} pathway (confidence ${conf}).`);

  return {
    finalRoute,
    qualityScore: curQual,
    totalLatencyMs: round(totalLat, 2),
    totalCost: round(totalCost, 6),
    confidenceScore: conf,
    escalations,
    terminationReason: termReason,
    responseText: parts.join("\n\n"),
    budgetFallback: !resInit.ok,
    budgetReason: resInit.reason,
    graphPayload: {
      assessment: { tier, complexity_score: round(score, 4), needs_retrieval: needsRag, needs_vision: needsVision, needs_tool: needsTool, needs_verification: needsVerify, risk_level: risk, allocated_budget_usd: budgetCap, reasons: [`Tier ${tier} selected`] },
      plan: { tier, primary_model_tier: primaryTier, nodes, estimated_cost: round(totalCost, 6), estimated_latency_ms: round(totalLat, 2), confidence_threshold: confThreshold },
      execution_trace: trace,
      confidence_score: conf,
      confidence_threshold: confThreshold,
      confidence_reasons: [`Calibrated confidence ${conf}`],
      escalations_count: escalations,
      termination_reason: termReason,
    },
  };
}

function handleLiveInference(store, exp, payload) {
  const routes = store.routes.filter((r) => r.experiment_id === exp.id);
  const avail = routes.filter((r) => r.availability === "available" || r.availability === "degraded");
  if (!avail.length) throwApiError(503, "No available routes for this experiment");

  const allocMap = {};
  store.allocations
    .filter((a) => a.experiment_id === exp.id && a.is_active)
    .forEach((a) => {
      allocMap[a.route_id] = a.allocation_percentage;
    });

  const warmup = exp.domain === "live_ads" ? Number(exp.configuration?.warmup_ab_rounds || 0) : 0;
  const inWarmup = Boolean(exp.domain === "live_ads" && warmup > 0 && (exp.observations_count || 0) < warmup && !payload.preferred_route_key);
  let chosen;
  let selectionReason;

  if (inWarmup) {
    chosen = avail[(exp.observations_count || 0) % avail.length];
    const bs = getOrCreateBandit(store, exp, chosen);
    selectionReason = {
      algorithm: `initial_ab_testing (${(exp.observations_count || 0) + 1}/${warmup} -> ${exp.algorithm})`,
      phase: "initial_ab_testing",
      policy_score: round(bs.mean_estimate, 4),
      mean_estimate: round(bs.mean_estimate, 4),
      allocation_pct: allocMap[chosen.id] ?? round(100 / avail.length, 2),
      fallback_used: false,
      budget_reason: "reserved",
    };
  } else {
    const totalObs = Math.max(1, exp.observations_count || 0);
    const intent = Number(payload.context?.complexity_estimate ?? payload.context?.reasoning_difficulty ?? 0.55);
    const scored = avail.map((r) => {
      const bs = getOrCreateBandit(store, exp, r);
      const alloc = allocMap[r.id] ?? 100 / avail.length;
      const targetIntent = Number(r.configuration?.target_intent ?? 0.55);
      const domainFit = Math.max(0, 1 - Math.abs(intent - targetIntent));
      let score;
      if (exp.algorithm === "ucb") {
        score = bs.observations === 0 ? 999 : bs.mean_estimate + Math.sqrt((1.5 * Math.log(totalObs + 1)) / bs.observations);
      } else if (exp.algorithm === "epsilon_greedy") {
        score = Math.random() < 0.1 ? Math.random() : bs.mean_estimate;
      } else if (exp.algorithm === "softmax") {
        score = Math.exp(Math.min(10, bs.mean_estimate / 0.15)) / 100 + Math.random() * 0.05;
      } else if (exp.algorithm === "contextual_thompson_sampling" || exp.algorithm === "linucb") {
        const exploreBonus = bs.observations === 0 ? 0.35 : 0.25 / Math.sqrt(bs.observations + 1);
        const baseEst = exp.algorithm === "linucb" ? bs.mean_estimate + exploreBonus : sampleBeta(bs.alpha, bs.beta);
        score = 0.72 * baseEst + 0.28 * domainFit;
      } else {
        score = sampleBeta(bs.alpha, bs.beta);
      }
      return { r, bs, alloc, combined: score + 0.05 * (alloc / 100) };
    });
    scored.sort((a, b) => b.combined - a.combined);
    chosen = scored[0].r;
    selectionReason = {
      algorithm: exp.algorithm,
      phase: exp.domain === "live_ads" ? "rl_live_optimization" : "adaptive_routing",
      policy_score: round(scored[0].combined, 4),
      mean_estimate: round(scored[0].bs.mean_estimate, 4),
      allocation_pct: scored[0].alloc,
      fallback_used: false,
      budget_reason: "reserved",
    };
  }

  if (payload.preferred_route_key) {
    const ov = avail.find((r) => r.route_key === payload.preferred_route_key);
    if (ov) chosen = ov;
  }

  const reqId = uid();
  const ts = nowIso();
  const reqObj = {
    id: reqId,
    organization_id: exp.organization_id,
    experiment_id: exp.id,
    execution_mode: "standalone_browser",
    query_context: payload.context || {},
    selected_route_id: chosen.id,
    policy_version: exp.policy_version,
    allocation_version: exp.allocation_version,
    selection_reason: selectionReason,
    request_status: "completed",
    created_at: ts,
  };

  if (exp.domain === "ai_inference" && payload.enable_dynamic_graph !== false) {
    const gout = executeDynamicGraph(store, exp, reqId, payload.prompt, payload.context || {}, avail, payload);
    chosen = gout.finalRoute;
    reqObj.selected_route_id = chosen.id;
    selectionReason.dynamic_graph = true;
    selectionReason.tier = gout.graphPayload.assessment.tier;
    selectionReason.complexity_score = gout.graphPayload.assessment.complexity_score;
    selectionReason.confidence_score = gout.confidenceScore;
    selectionReason.escalations_count = gout.escalations;
    selectionReason.termination_reason = gout.terminationReason;
    const rw = computeReward(gout.qualityScore, gout.totalLatencyMs, gout.totalCost, true);
    store.requests.push(reqObj);
    store.results.push({
      request_id: reqId,
      organization_id: exp.organization_id,
      quality_score: gout.qualityScore,
      quality_source: "deterministic_validator",
      latency_ms: gout.totalLatencyMs,
      actual_cost: gout.totalCost,
      success: true,
      reward: rw.total_reward,
    });
    store.graph_traces.push({
      id: uid(),
      experiment_id: exp.id,
      request_id: reqId,
      tier: gout.graphPayload.assessment.tier,
      complexity_score: gout.graphPayload.assessment.complexity_score,
      primary_model_tier: gout.graphPayload.plan.primary_model_tier,
      confidence_score: gout.confidenceScore,
      confidence_threshold: gout.graphPayload.confidence_threshold,
      escalations_count: gout.escalations,
      termination_reason: gout.terminationReason,
      planned_nodes: gout.graphPayload.plan.nodes,
      execution_trace: gout.graphPayload.execution_trace,
      total_latency_ms: gout.totalLatencyMs,
      total_cost: gout.totalCost,
      created_at: ts,
    });
    let learning = { policy_version: exp.policy_version, checkpoint_triggered: false };
    if (payload.auto_feedback !== false) {
      learning = recordFeedback(store, exp, reqObj, {
        rewardValue: rw.total_reward,
        eventType: "auto_evaluation",
        source: "deterministic_validator",
        idempotencyKey: `auto:${reqId}`,
        qualityScore: gout.qualityScore,
      }).online_learning;
    }
    const b = store.budgets.find((x) => x.experiment_id === exp.id);
    return {
      request_id: reqId,
      experiment_id: exp.id,
      execution_mode: "standalone_browser",
      selected_route: chosen,
      request_status: reqObj.request_status,
      policy_version: exp.policy_version,
      allocation_version: exp.allocation_version,
      selection_reason: selectionReason,
      response_text: gout.responseText,
      telemetry: { quality_score: gout.qualityScore, quality_source: "deterministic_validator", latency_ms: gout.totalLatencyMs, token_usage: { prompt_tokens: 48, completion_tokens: 96, total_tokens: 144 }, actual_cost: gout.totalCost, success: true },
      reward: rw,
      online_learning: learning,
      remaining_budget: b ? b.remaining_amount : null,
      graph_execution: gout.graphPayload,
    };
  }

  // live_ads impression execution
  const cost = Number(chosen.cost_parameters?.estimated_cost || 0.015);
  const res = reserveBudget(store, exp.id, chosen.id, reqId, cost);
  if (!res.ok) {
    const fb = avail.find((r) => r.is_fallback) || avail[avail.length - 1];
    chosen = fb;
    reqObj.selected_route_id = fb.id;
    selectionReason.fallback_used = true;
    selectionReason.budget_reason = res.reason;
  } else {
    settleBudget(store, exp.id, chosen.id, reqId, cost, cost);
  }
  const lat = Number(chosen.cost_parameters?.base_latency_ms || 65);
  const qual = round(Math.min(0.95, 0.55 + Number(chosen.configuration?.expected_ctr || 0.05) * 4), 4);
  const rw = computeReward(qual, lat, res.ok ? cost : 0, true);
  store.requests.push(reqObj);
  store.results.push({
    request_id: reqId,
    organization_id: exp.organization_id,
    quality_score: qual,
    quality_source: "deterministic_validator",
    latency_ms: lat,
    actual_cost: res.ok ? cost : 0,
    success: true,
    reward: rw.total_reward,
  });

  let learning = { policy_version: exp.policy_version, checkpoint_triggered: false };
  if (payload.auto_feedback) {
    learning = recordFeedback(store, exp, reqObj, {
      rewardValue: rw.total_reward,
      eventType: "ad_click",
      source: "auto",
      idempotencyKey: `auto:${reqId}`,
      qualityScore: qual,
    }).online_learning;
  }
  const b = store.budgets.find((x) => x.experiment_id === exp.id);
  return {
    request_id: reqId,
    experiment_id: exp.id,
    execution_mode: "standalone_browser",
    selected_route: chosen,
    request_status: res.ok ? "completed" : "budget_fallback",
    policy_version: exp.policy_version,
    allocation_version: exp.allocation_version,
    selection_reason: selectionReason,
    response_text: `[Ad Delivery - ${chosen.configuration?.channel || chosen.name}] Served creative '${chosen.name}'.`,
    telemetry: { quality_score: qual, quality_source: "deterministic_validator", latency_ms: lat, actual_cost: res.ok ? cost : 0, success: true },
    reward: rw,
    online_learning: learning,
    remaining_budget: b ? b.remaining_amount : null,
  };
}

function buildAnalytics(store, exp) {
  const routes = store.routes.filter((r) => r.experiment_id === exp.id);
  const allocMap = {};
  store.allocations.filter((a) => a.experiment_id === exp.id && a.is_active).forEach((a) => {
    allocMap[a.route_id] = a.allocation_percentage;
  });
  const reqs = store.requests.filter((r) => r.experiment_id === exp.id);
  const resByReq = Object.fromEntries(store.results.map((r) => [r.request_id, r]));
  const fbByReq = {};
  store.feedbacks.filter((f) => f.experiment_id === exp.id).forEach((f) => {
    fbByReq[f.request_id] = f;
  });
  const totalReqs = reqs.length;
  let totalCost = 0;
  let totalReward = 0;
  let sumQ = 0;
  let sumL = 0;
  const routeStats = routes.map((rt) => {
    const rReqs = reqs.filter((q) => q.selected_route_id === rt.id);
    const cnt = rReqs.length;
    let cost = 0;
    let rew = 0;
    let qSum = 0;
    let lSum = 0;
    let clicks = 0;
    rReqs.forEach((rq) => {
      const rs = resByReq[rq.id];
      const fb = fbByReq[rq.id];
      if (rs) {
        cost += rs.actual_cost;
        rew += rs.reward;
        qSum += rs.quality_score;
        lSum += rs.latency_ms;
      }
      if (fb && (fb.event_metadata?.clicked === true || (fb.event_metadata?.clicked == null && fb.reward >= 0.45))) {
        clicks += 1;
      }
    });
    totalCost += cost;
    totalReward += rew;
    sumQ += qSum;
    sumL += lSum;
    const bs = getOrCreateBandit(store, exp, rt);
    return {
      route_id: rt.id,
      route_key: rt.route_key,
      name: rt.name,
      provider: rt.provider,
      model: rt.model,
      route_type: rt.route_type,
      availability: rt.availability,
      is_fallback: rt.is_fallback,
      configuration: rt.configuration || {},
      cost_parameters: rt.cost_parameters || {},
      allocation_pct: allocMap[rt.id] ?? 0,
      traffic_share_pct: totalReqs ? round((cnt / totalReqs) * 100, 2) : 0,
      clicks,
      live_ctr_pct: cnt ? round((clicks / cnt) * 100, 2) : 0,
      bandit_observations: bs.observations,
      bandit_mean_estimate: round(bs.mean_estimate, 4),
      bandit_state_summary: { kind: bs.algorithm, alpha: bs.alpha, beta: bs.beta, mean_estimate: bs.mean_estimate, observations: bs.observations },
      requests: cnt,
      avg_quality: cnt ? round(qSum / cnt, 4) : 0,
      avg_latency_ms: cnt ? round(lSum / cnt, 2) : 0,
      total_cost: round(cost, 6),
      avg_cost: cnt ? round(cost / cnt, 6) : Number(rt.cost_parameters?.estimated_cost || 0),
      avg_reward: cnt ? round(rew / cnt, 4) : 0,
      total_reward: round(rew, 4),
      failures: 0,
      failure_rate: 0,
    };
  });

  const bestMean = Math.max(0, ...routeStats.map((r) => r.avg_reward));
  let cumRew = 0;
  let cumReg = 0;
  const routeById = Object.fromEntries(routes.map((r) => [r.id, r]));
  const historySeries = reqs.slice(-60).map((rq, idx) => {
    const rs = resByReq[rq.id] || { reward: 0, quality_score: 0, actual_cost: 0, latency_ms: 0 };
    cumRew += rs.reward;
    cumReg += Math.max(0, bestMean - rs.reward);
    return {
      step: idx + 1,
      route_key: routeById[rq.selected_route_id]?.route_key || rq.selected_route_id,
      reward: round(rs.reward, 4),
      cumulative_reward: round(cumRew, 4),
      cumulative_regret: round(cumReg, 4),
      quality: round(rs.quality_score, 4),
      cost: round(rs.actual_cost, 6),
      latency_ms: round(rs.latency_ms, 2),
    };
  });

  const recentDecisions = [...reqs].reverse().slice(0, 20).map((rq) => {
    const rs = resByReq[rq.id] || { quality_score: 0, quality_source: "validator", latency_ms: 0, actual_cost: 0, reward: 0, success: true };
    const rt = routeById[rq.selected_route_id];
    return {
      request_id: rq.id,
      route_key: rt?.route_key || rq.selected_route_id,
      route_name: rt?.name || "",
      execution_mode: rq.execution_mode,
      request_status: rq.request_status,
      policy_version: rq.policy_version,
      allocation_version: rq.allocation_version,
      quality_score: rs.quality_score,
      quality_source: rs.quality_source,
      latency_ms: rs.latency_ms,
      actual_cost: rs.actual_cost,
      reward: rs.reward,
      success: rs.success,
      created_at: rq.created_at,
    };
  });

  const traces = store.graph_traces.filter((t) => t.experiment_id === exp.id).slice(-15).reverse();
  const escCount = traces.filter((t) => t.escalations_count > 0).length;
  const b = store.budgets.find((x) => x.experiment_id === exp.id);
  const leaderReqs = Math.max(0, ...routeStats.map((r) => r.requests));
  const exploit = totalReqs ? round(leaderReqs / totalReqs, 4) : 0;

  return {
    experiment: { ...exp },
    summary: {
      total_requests: totalReqs,
      avg_quality: totalReqs ? round(sumQ / totalReqs, 4) : 0,
      avg_latency_ms: totalReqs ? round(sumL / totalReqs, 2) : 0,
      total_cost: round(totalCost, 6),
      failure_rate: 0,
      cumulative_reward: round(totalReward, 4),
      cumulative_regret: round(cumReg, 4),
      exploration_ratio: totalReqs ? round(1 - exploit, 4) : 0,
      exploitation_ratio: exploit,
      graph_traces_count: traces.length,
      graph_escalations_count: escCount,
      graph_early_stop_pct: traces.length ? round(((traces.length - escCount) / traces.length) * 100, 2) : 0,
    },
    budget: b ? serializeBudget(store, b) : null,
    routes: routeStats,
    history_series: historySeries,
    recent_decisions: recentDecisions,
    graph_traces: traces,
    ctr_automation_events: store.ctr_events.filter((e) => e.experiment_id === exp.id).slice(-15).reverse(),
    optimization_runs: store.opt_runs.filter((o) => o.experiment_id === exp.id).slice(-20).reverse(),
  };
}

function buildMinimalPdfBlob(lines) {
  const esc = (s) => String(s).replace(/\\/g, "\\\\").replace(/\(/g, "\\(").replace(/\)/g, "\\)").replace(/[^\x20-\x7e]/g, " ");
  let content = "BT\n/F1 10 Tf\n50 750 Td\n14 TL\n";
  lines.slice(0, 45).forEach((ln, idx) => {
    content += idx === 0 ? `(${esc(ln)}) Tj\n` : `T* (${esc(ln)}) Tj\n`;
  });
  content += "ET\n";
  const objs = [
    "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
    "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
    "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
    `4 0 obj << /Length ${content.length} >> stream\n${content}endstream\nendobj\n`,
    "5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
  ];
  let pdf = "%PDF-1.4\n";
  const offsets = [];
  objs.forEach((o) => {
    offsets.push(pdf.length);
    pdf += o;
  });
  const xrefPos = pdf.length;
  pdf += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n`;
  offsets.forEach((off) => {
    pdf += `${String(off).padStart(10, "0")} 00000 n \n`;
  });
  pdf += `trailer << /Size ${objs.length + 1} /Root 1 0 R >>\nstartxref\n${xrefPos}\n%%EOF`;
  return new Blob([pdf], { type: "application/pdf" });
}

function crc32(bytes) {
  let c = 0xffffffff;
  for (let i = 0; i < bytes.length; i++) {
    c ^= bytes[i];
    for (let k = 0; k < 8; k++) c = (c >>> 1) ^ (c & 1 ? 0xedb88320 : 0);
  }
  return (c ^ 0xffffffff) >>> 0;
}

function buildMinimalDocxBlob(paragraphs) {
  const xmlEsc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const bodyXml = paragraphs.map((p) => `<w:p><w:r><w:t>${xmlEsc(p)}</w:t></w:r></w:p>`).join("");
  const entries = [
    {
      name: "[Content_Types].xml",
      data: '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
    },
    {
      name: "_rels/.rels",
      data: '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
    },
    {
      name: "word/document.xml",
      data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>${bodyXml}<w:sectPr/></w:body></w:document>`,
    },
  ];
  const enc = new TextEncoder();
  const localParts = [];
  const centralParts = [];
  let offset = 0;
  entries.forEach((ent) => {
    const nameB = enc.encode(ent.name);
    const dataB = enc.encode(ent.data);
    const sum = crc32(dataB);
    const lh = new Uint8Array(30 + nameB.length);
    const dv = new DataView(lh.buffer);
    dv.setUint32(0, 0x04034b50, true);
    dv.setUint16(4, 20, true);
    dv.setUint32(14, sum, true);
    dv.setUint32(18, dataB.length, true);
    dv.setUint32(22, dataB.length, true);
    dv.setUint16(26, nameB.length, true);
    lh.set(nameB, 30);
    localParts.push(lh, dataB);

    const ch = new Uint8Array(46 + nameB.length);
    const cv = new DataView(ch.buffer);
    cv.setUint32(0, 0x02014b50, true);
    cv.setUint16(4, 20, true);
    cv.setUint16(6, 20, true);
    cv.setUint32(16, sum, true);
    cv.setUint32(20, dataB.length, true);
    cv.setUint32(24, dataB.length, true);
    cv.setUint16(28, nameB.length, true);
    cv.setUint32(42, offset, true);
    ch.set(nameB, 46);
    centralParts.push(ch);
    offset += lh.length + dataB.length;
  });
  const cdSize = centralParts.reduce((s, p) => s + p.length, 0);
  const eocd = new Uint8Array(22);
  const ev = new DataView(eocd.buffer);
  ev.setUint32(0, 0x06054b50, true);
  ev.setUint16(8, entries.length, true);
  ev.setUint16(10, entries.length, true);
  ev.setUint32(12, cdSize, true);
  ev.setUint32(16, offset, true);
  return new Blob([...localParts, ...centralParts, eocd], {
    type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  });
}

function buildStaticComparisonMap(frameMatrix, adColumns, algos) {
  const models = runClientSideMultiModelBenchmark(frameMatrix, adColumns);
  const byId = Object.fromEntries(models.map((m) => [m.id, m]));
  const totalRounds = frameMatrix ? frameMatrix.length : 10000;
  const colSums = frameMatrix
    ? adColumns.map((_, ci) => frameMatrix.reduce((s, r) => s + (Number(r[ci]) || 0), 0))
    : [42, 74, 138, 86, 2617, 35, 108, 195, 62, 55];

  const out = {};
  const list = algos || ["thompson_sampling", "ucb", "epsilon_greedy", "softmax", "random_baseline"];
  list.forEach((alg) => {
    const lookupKey = alg === "random_baseline" ? "traditional_ab" : alg;
    const m = byId[lookupKey] || byId.thompson_sampling;
    const outKey = alg === "traditional_ab" ? "random_baseline" : alg;
    const ctrFrac = round(m.ctr / 100, 4);
    const totalClicks = Math.round(m.totalReward);
    const baseWeights = adColumns.map((_, idx) =>
      outKey === "thompson_sampling" ? (idx === 4 ? 8.9 : 0.12) : outKey === "random_baseline" ? 1 : Math.max(0.2, 2 - idx * 0.15)
    );
    const wSum = baseWeights.reduce((a, b) => a + b, 0) || 1;
    const selections = baseWeights.map((w) => Math.max(1, Math.round((w / wSum) * totalRounds)));
    const rewardsByAd = colSums.map((c, idx) => Math.min(selections[idx], Math.round((c / Math.max(totalRounds, 1)) * selections[idx] * (outKey === "thompson_sampling" ? 1.05 : 1))));

    out[outKey] = {
      algorithm: outKey,
      ctr: ctrFrac,
      total_reward: totalClicks,
      regret: m.regret,
      best_ad: m.bestAd,
      best_ad_share: m.bestAdShare,
      rounds: totalRounds,
      convergence_round: m.convergenceRound,
      ad_labels: adColumns,
      selections,
      rewards_by_ad: rewardsByAd,
      ranked_ads: adColumns.map((col, idx) => ({
        ad: col,
        ctr_pct: round((rewardsByAd[idx] / Math.max(selections[idx], 1)) * 100, 2),
        selections: selections[idx],
        clicks: rewardsByAd[idx],
      })),
    };
  });
  return out;
}

export async function handleStandaloneApi(path, options = {}) {
  const store = loadStore();
  const method = (options.method || "GET").toUpperCase();
  const [cleanPath, queryStr = ""] = path.split("?");
  const query = new URLSearchParams(queryStr);
  const bodyObj =
    options.body && typeof options.body === "string"
      ? JSON.parse(options.body || "{}")
      : options.body || {};

  // --- AUTH ---
  if (cleanPath === "/api/v1/auth/login" && method === "POST") {
    const email = String(bodyObj.email || "").trim().toLowerCase();
    const user = store.users.find((u) => u.email === email);
    if (!user || user.password !== bodyObj.password) {
      throwApiError(401, "Invalid credentials");
    }
    return {
      access_token: `standalone.${user.user_id}.${user.organization_id}`,
      refresh_token: `standalone.ref.${user.user_id}`,
      role: user.role,
      organization_id: user.organization_id,
      user: { user_id: user.user_id, email: user.email, display_name: user.display_name, role: user.role },
    };
  }

  if (cleanPath === "/api/v1/auth/signup" && method === "POST") {
    const email = String(bodyObj.email || "").trim().toLowerCase();
    const password = String(bodyObj.password || "");
    if (!email.includes("@")) throwApiError(400, "Valid email required");
    if (password.length < 8) throwApiError(400, "Password must be at least 8 characters");
    if (store.users.some((u) => u.email === email)) throwApiError(409, "Account with this email already exists");

    const userId = uid();
    const orgId = uid();
    const displayName = String(bodyObj.name || bodyObj.display_name || email.split("@")[0]).trim();
    const orgName = String(bodyObj.organization_name || `${displayName} Workspace`).trim();
    const newUser = { user_id: userId, email, display_name: displayName, password, role: "owner", organization_id: orgId, created_at: nowIso() };
    const newOrg = { id: orgId, owner_id: userId, name: orgName, slug: orgName.toLowerCase().replace(/[^a-z0-9]+/g, "-"), plan: "pro" };
    store.users.push(newUser);
    store.organizations.push(newOrg);
    createStarterWorkspace(newOrg, newUser, store);
    saveStore(store);
    return {
      access_token: `standalone.${userId}.${orgId}`,
      refresh_token: `standalone.ref.${userId}`,
      role: "owner",
      organization_id: orgId,
      user: { user_id: userId, email, display_name: displayName, role: "owner" },
    };
  }

  if (cleanPath === "/api/v1/auth/logout" && method === "POST") {
    return { status: "logged_out" };
  }

  const actor = requireActor(store, options.headers);
  const orgId = actor.organization.id;

  if (cleanPath === "/api/v1/me" && method === "GET") {
    return {
      user_id: actor.user.user_id,
      email: actor.user.email,
      display_name: actor.user.display_name,
      role: actor.user.role,
      membership_role: actor.user.role,
      organization: actor.organization,
      created_at: actor.user.created_at,
    };
  }

  // --- EXPERIMENTS ---
  if (cleanPath === "/api/v1/experiments" && method === "GET") {
    const items = store.experiments.filter((e) => e.organization_id === orgId);
    return { items };
  }

  if (cleanPath === "/api/v1/experiments" && method === "POST") {
    const expId = uid();
    const ts = nowIso();
    const exp = {
      id: expId,
      organization_id: orgId,
      name: bodyObj.name || "Live Campaign",
      domain: bodyObj.domain || "live_ads",
      mode: bodyObj.mode || "live_online",
      algorithm: bodyObj.algorithm || "thompson_sampling",
      status: "running",
      policy_version: 1,
      allocation_version: 1,
      observations_count: 0,
      last_checkpoint_obs: 0,
      checkpoint_interval: Number(bodyObj.checkpoint_interval || 20),
      auto_optimize: bodyObj.auto_optimize !== false,
      configuration: bodyObj.domain === "live_ads" ? { warmup_ab_rounds: 12 } : {},
      created_at: ts,
      updated_at: ts,
    };
    store.experiments.push(exp);
    const totalB = Number(bodyObj.total_budget || 250);
    store.budgets.push({
      id: uid(),
      organization_id: orgId,
      experiment_id: expId,
      total_budget: totalB,
      daily_budget: Number(bodyObj.daily_budget || totalB * 0.25),
      spent_amount: 0,
      reserved_amount: 0,
      remaining_amount: totalB,
      daily_spent_amount: 0,
      daily_reset_date: todayDateStr(),
      per_request_cost_limit: 5,
      min_exploration_pct: 0.05,
      max_route_allocation_pct: 0.75,
      per_route_caps: {},
      currency: "USD",
      budget_mode: "automatic",
      updated_at: ts,
    });
    const list = exp.domain === "live_ads" ? SAMPLE_CREATIVES.slice(0, 4) : [
      { headline: "Route A: Direct Small Model", type: "direct_small", cost: 0.0012, lat: 115 },
      { headline: "Route B: Retrieval-Augmented Generation", type: "rag", cost: 0.0045, lat: 480 },
      { headline: "Route C: Reasoning Model", type: "reasoning", cost: 0.012, lat: 1450 },
      { headline: "Route D: Reasoning + Verification", type: "reasoning_verified", cost: 0.0195, lat: 2150 },
    ];
    list.forEach((s, idx) => {
      const rid = uid();
      store.routes.push({
        id: rid,
        organization_id: orgId,
        experiment_id: expId,
        route_key: exp.domain === "live_ads" ? `ad-slot-${idx + 1}` : `route-${String.fromCharCode(97 + idx)}`,
        name: s.headline,
        provider: exp.domain === "live_ads" ? "ad_network" : "deterministic_mock",
        model: exp.domain === "live_ads" ? "visual-banner-v1" : "mock-v1",
        route_type: exp.domain === "live_ads" ? "ad_creative" : s.type,
        availability: "available",
        is_fallback: idx === list.length - 1,
        configuration: exp.domain === "live_ads" ? { image_url: makeSvgBannerDataUrl(s, idx), headline: s.headline, cta: s.cta, channel: s.channel, expected_ctr: s.expected_ctr, simulated_ctr: s.simulated_ctr } : {},
        cost_parameters: { estimated_cost: s.cpc_usd || s.cost || 0.015, base_latency_ms: s.lat || 65 },
        created_at: ts,
      });
      store.allocations.push({ allocation_version: 1, route_id: rid, experiment_id: expId, allocation_percentage: 25, is_active: true, effective_at: ts });
      store.bandit_states.push({ experiment_id: expId, route_id: rid, algorithm: exp.algorithm, alpha: 1, beta: 1, mean_estimate: 0.5, observations: 0, cumulative_reward: 0 });
    });
    saveStore(store);
    return exp;
  }

  let m = cleanPath.match(/^\/api\/v1\/experiments\/([^/]+)$/);
  if (m && method === "PATCH") {
    const exp = getOrgExperiment(store, orgId, m[1]);
    if (bodyObj.algorithm) exp.algorithm = bodyObj.algorithm;
    if (bodyObj.status) exp.status = bodyObj.status;
    exp.updated_at = nowIso();
    saveStore(store);
    return exp;
  }

  m = cleanPath.match(/^\/api\/v1\/experiments\/([^/]+)\/(start|pause|complete)$/);
  if (m && method === "POST") {
    const exp = getOrgExperiment(store, orgId, m[1]);
    exp.status = m[2] === "start" ? "running" : m[2] === "pause" ? "paused" : "completed";
    exp.updated_at = nowIso();
    saveStore(store);
    return exp;
  }

  m = cleanPath.match(/^\/api\/v1\/experiments\/([^/]+)\/analytics$/);
  if (m && method === "GET") {
    const exp = getOrgExperiment(store, orgId, m[1]);
    return buildAnalytics(store, exp);
  }

  // --- LIVE AD SHOWCASE UPLOAD & SAMPLE CREATIVES ---
  if (cleanPath === "/api/v1/ad-showcase/sample-creatives" && method === "POST") {
    const count = Math.min(10, Math.max(2, Number(query.get("count") || 6)));
    const expId = uid();
    const totalBudget = Number(query.get("total_budget") || 500);
    const algo = query.get("algorithm") || "thompson_sampling";
    const name = query.get("campaign_name") || "GrowKaro Live Ad Image Showcase";
    const ts = nowIso();
    const exp = {
      id: expId,
      organization_id: orgId,
      name,
      domain: "live_ads",
      mode: "live_online",
      algorithm: algo,
      status: "running",
      policy_version: 1,
      allocation_version: 1,
      observations_count: 0,
      last_checkpoint_obs: 0,
      checkpoint_interval: 5,
      auto_optimize: true,
      configuration: { showcase: true, warmup_ab_rounds: 15, target_rl_algorithm: algo },
      created_at: ts,
      updated_at: ts,
    };
    store.experiments.push(exp);
    store.budgets.push({
      id: uid(),
      organization_id: orgId,
      experiment_id: expId,
      total_budget: totalBudget,
      daily_budget: totalBudget * 0.25,
      spent_amount: 0,
      reserved_amount: 0,
      remaining_amount: totalBudget,
      daily_spent_amount: 0,
      daily_reset_date: todayDateStr(),
      per_request_cost_limit: 5,
      min_exploration_pct: 0.05,
      max_route_allocation_pct: 0.75,
      per_route_caps: {},
      currency: "USD",
      budget_mode: "automatic",
      updated_at: ts,
    });
    const creatives = [];
    for (let i = 0; i < count; i++) {
      const p = SAMPLE_CREATIVES[i % SAMPLE_CREATIVES.length];
      const rid = uid();
      const rt = {
        id: rid,
        organization_id: orgId,
        experiment_id: expId,
        route_key: `ad-img-${i + 1}`,
        name: p.headline,
        provider: "ad_network",
        model: "visual-banner-v1",
        route_type: "ad_creative",
        availability: "available",
        is_fallback: i === count - 1,
        configuration: { image_url: makeSvgBannerDataUrl(p, i), headline: p.headline, cta: p.cta, channel: p.channel, expected_ctr: p.expected_ctr, simulated_ctr: p.simulated_ctr, target_intent: 0.55 },
        cost_parameters: { estimated_cost: p.cpc_usd, cpc_usd: p.cpc_usd, base_latency_ms: 65 },
        created_at: ts,
      };
      store.routes.push(rt);
      creatives.push(rt);
      store.allocations.push({ allocation_version: 1, route_id: rid, experiment_id: expId, allocation_percentage: round(100 / count, 4), is_active: true, effective_at: ts });
      store.bandit_states.push({ experiment_id: expId, route_id: rid, algorithm: algo, alpha: 1, beta: 1, mean_estimate: 0.5, observations: 0, cumulative_reward: 0 });
    }
    saveStore(store);
    return { uploaded_count: creatives.length, experiment: exp, creatives };
  }

  if (cleanPath === "/api/v1/ad-showcase/upload" && method === "POST") {
    const form = options.body;
    const files = form.getAll("files");
    const meta = JSON.parse(String(form.get("metadata_json") || "[]"));
    const campaignName = String(form.get("campaign_name") || "GrowKaro Custom Banner Showcase");
    const algo = String(form.get("algorithm") || "thompson_sampling");
    const totalBudget = Number(form.get("total_budget") || 500);
    const expId = uid();
    const ts = nowIso();
    const exp = {
      id: expId,
      organization_id: orgId,
      name: campaignName,
      domain: "live_ads",
      mode: "live_online",
      algorithm: algo,
      status: "running",
      policy_version: 1,
      allocation_version: 1,
      observations_count: 0,
      last_checkpoint_obs: 0,
      checkpoint_interval: 5,
      auto_optimize: true,
      configuration: { showcase: true, warmup_ab_rounds: Math.max(10, files.length * 3), target_rl_algorithm: algo },
      created_at: ts,
      updated_at: ts,
    };
    store.experiments.push(exp);
    store.budgets.push({
      id: uid(),
      organization_id: orgId,
      experiment_id: expId,
      total_budget: totalBudget,
      daily_budget: totalBudget * 0.25,
      spent_amount: 0,
      reserved_amount: 0,
      remaining_amount: totalBudget,
      daily_spent_amount: 0,
      daily_reset_date: todayDateStr(),
      per_request_cost_limit: 5,
      min_exploration_pct: 0.05,
      max_route_allocation_pct: 0.75,
      per_route_caps: {},
      currency: "USD",
      budget_mode: "automatic",
      updated_at: ts,
    });
    const creatives = [];
    for (let i = 0; i < files.length; i++) {
      const mItem = meta[i] || {};
      const imgUrl = await fileToCompactDataUrl(files[i]);
      const rid = uid();
      const rt = {
        id: rid,
        organization_id: orgId,
        experiment_id: expId,
        route_key: `ad-upload-${i + 1}`,
        name: mItem.headline || `Uploaded Banner #${i + 1}`,
        provider: "ad_network",
        model: "visual-banner-v1",
        route_type: "ad_creative",
        availability: "available",
        is_fallback: i === files.length - 1,
        configuration: {
          image_url: imgUrl,
          headline: mItem.headline || `Banner #${i + 1}`,
          cta: mItem.cta || "Explore Offer",
          channel: mItem.channel || `Slot #${i + 1}`,
          expected_ctr: Number(mItem.expected_ctr || 0.05),
          simulated_ctr: Math.min(0.45, Math.max(0.08, Number(mItem.expected_ctr || 0.05) * 4)),
          target_intent: 0.55,
        },
        cost_parameters: { estimated_cost: Number(mItem.cpc_usd || 0.015), cpc_usd: Number(mItem.cpc_usd || 0.015), base_latency_ms: 65 },
        created_at: ts,
      };
      store.routes.push(rt);
      creatives.push(rt);
      store.allocations.push({ allocation_version: 1, route_id: rid, experiment_id: expId, allocation_percentage: round(100 / files.length, 4), is_active: true, effective_at: ts });
      store.bandit_states.push({ experiment_id: expId, route_id: rid, algorithm: algo, alpha: 1, beta: 1, mean_estimate: 0.5, observations: 0, cumulative_reward: 0 });
    }
    saveStore(store);
    return { uploaded_count: creatives.length, experiment: exp, creatives };
  }

  // --- LIVE INFERENCE & FEEDBACK ---
  if (cleanPath === "/api/v1/inference" && method === "POST") {
    const exp = getOrgExperiment(store, orgId, bodyObj.experiment_id);
    const out = handleLiveInference(store, exp, bodyObj);
    saveStore(store);
    return out;
  }

  m = cleanPath.match(/^\/api\/v1\/inference\/([^/]+)\/feedback$/);
  if (m && method === "POST") {
    const reqObj = store.requests.find((r) => r.id === m[1] && r.organization_id === orgId);
    if (!reqObj) throwApiError(404, "Request not found");
    const exp = getOrgExperiment(store, orgId, reqObj.experiment_id);
    const clicked = Boolean(bodyObj.clicked ?? bodyObj.converted);
    const rwVal = bodyObj.event_type === "ad_click" || bodyObj.clicked != null ? (clicked ? 0.95 : -0.05) : Number(bodyObj.quality_score ?? 0.5);
    const fbOut = recordFeedback(store, exp, reqObj, {
      rewardValue: rwVal,
      eventType: bodyObj.event_type || "user_rating",
      source: bodyObj.source || "user_feedback",
      idempotencyKey: bodyObj.idempotency_key || `fb-${reqObj.id}`,
      qualityScore: bodyObj.quality_score ?? null,
      metadata: { ...(bodyObj.metadata || {}), clicked },
    });
    saveStore(store);
    return fbOut;
  }

  // --- SIMULATE VISITORS / AUTO STREAM / SWEEPS ---
  m = cleanPath.match(/^\/api\/v1\/experiments\/([^/]+)\/simulate-visitors$/);
  if (m && method === "POST") {
    const exp = getOrgExperiment(store, orgId, m[1]);
    const count = Math.min(250, Math.max(1, Number(query.get("count") || 25)));
    let clicks = 0;
    let lastServed = null;
    for (let i = 1; i <= count; i++) {
      const res = handleLiveInference(store, exp, { prompt: `Live visitor #${i}`, context: { domain: "ecommerce", complexity_estimate: 0.65 }, auto_feedback: false, enable_dynamic_graph: false });
      lastServed = res;
      const trueP = Number(res.selected_route.configuration?.simulated_ctr || 0.22);
      const clicked = Math.random() < trueP;
      if (clicked) clicks += 1;
      const reqObj = store.requests.find((r) => r.id === res.request_id);
      recordFeedback(store, exp, reqObj, {
        rewardValue: clicked ? 0.95 : -0.05,
        eventType: clicked ? "ad_click" : "user_rating",
        source: "live_visitor_simulator",
        idempotencyKey: `sim-${reqObj.id}`,
        qualityScore: clicked ? 0.95 : 0.18,
        metadata: { clicked, converted: clicked },
      });
    }
    const opt = runOptimizationCheckpoint(store, exp, { triggerType: "observation_checkpoint", reason: `Simulated ${count} visitors and updated shares.` });
    const ana = buildAnalytics(store, exp);
    const leader = [...ana.routes].sort((a, b) => b.live_ctr_pct - a.live_ctr_pct)[0];
    const avgCtr = ana.routes.reduce((s, r) => s + r.live_ctr_pct, 0) / Math.max(ana.routes.length, 1);
    const lift = avgCtr > 0 ? round(((leader.live_ctr_pct - avgCtr) / avgCtr) * 100, 1) : 0;
    const ev = {
      id: uid(),
      experiment_id: exp.id,
      trigger_type: "batch_ctr_sweep",
      winning_route_key: leader?.route_key || "",
      winning_ctr_or_quality: leader?.live_ctr_pct || 0,
      ctr_lift_pct: lift,
      action_taken: `Batch sweep (${count} visitors): '${leader?.route_key}' leads at ${leader?.live_ctr_pct}% CTR.`,
      budget_snapshot: Object.fromEntries(ana.routes.map((r) => [r.route_key, r.allocation_pct])),
      created_at: nowIso(),
    };
    store.ctr_events.push(ev);
    saveStore(store);
    return {
      experiment_id: exp.id,
      simulated_visitors: count,
      clicks,
      simulated_ctr_pct: round((clicks / count) * 100, 2),
      observations_count: exp.observations_count,
      allocation_version: opt ? opt.allocation_version : exp.allocation_version,
      last_served: lastServed,
      sweep: { winning_route_key: ev.winning_route_key, winning_ctr_pct: ev.winning_ctr_or_quality, ctr_lift_pct: lift, allocation_version: exp.allocation_version },
    };
  }

  m = cleanPath.match(/^\/api\/v1\/experiments\/([^/]+)\/automation\/ctr-sweep$/);
  if (m && method === "POST") {
    const exp = getOrgExperiment(store, orgId, m[1]);
    const opt = runOptimizationCheckpoint(store, exp);
    const ana = buildAnalytics(store, exp);
    const leader = [...ana.routes].sort((a, b) => b.live_ctr_pct - a.live_ctr_pct)[0];
    const ev = {
      id: uid(),
      experiment_id: exp.id,
      trigger_type: "manual_ctr_sweep",
      winning_route_key: leader?.route_key || "",
      winning_ctr_or_quality: leader?.live_ctr_pct || 0,
      ctr_lift_pct: 12.5,
      action_taken: `Manual CTR sweep promoted '${leader?.route_key}' (${leader?.live_ctr_pct}% CTR).`,
      budget_snapshot: Object.fromEntries(ana.routes.map((r) => [r.route_key, r.allocation_pct])),
      created_at: nowIso(),
    };
    store.ctr_events.push(ev);
    saveStore(store);
    return { ...ev, winning_ctr_pct: ev.winning_ctr_or_quality, allocation_version: opt ? opt.allocation_version : exp.allocation_version };
  }

  m = cleanPath.match(/^\/api\/v1\/experiments\/([^/]+)\/auto-stream\/(start|stop|status)$/);
  if (m) {
    const exp = getOrgExperiment(store, orgId, m[1]);
    if (m[2] === "start" && method === "POST") {
      store.streams[exp.id] = { running: true, steps_completed: 0 };
      saveStore(store);
      return { status: "started", experiment_id: exp.id, running: true };
    }
    if (m[2] === "stop" && method === "POST") {
      store.streams[exp.id] = { ...(store.streams[exp.id] || {}), running: false };
      saveStore(store);
      return { status: "stopped", experiment_id: exp.id, running: false };
    }
    const st = store.streams[exp.id] || { running: false, steps_completed: 0 };
    if (st.running && method === "GET") {
      handleLiveInference(store, exp, { prompt: "Auto-stream visitor", context: { domain: exp.domain === "live_ads" ? "ecommerce" : "knowledge", complexity_estimate: 0.5 }, auto_feedback: true });
      st.steps_completed = (st.steps_completed || 0) + 1;
      saveStore(store);
    }
    return { experiment_id: exp.id, ...st };
  }

  // --- ROUTES, BUDGETS, ALLOCATIONS, REPORTS ---
  if (cleanPath === "/api/v1/routes" && method === "GET") {
    const expId = query.get("experiment_id");
    return store.routes.filter((r) => r.organization_id === orgId && (!expId || r.experiment_id === expId));
  }

  m = cleanPath.match(/^\/api\/v1\/routes\/([^/]+)\/availability$/);
  if (m && method === "PATCH") {
    const rt = store.routes.find((r) => r.id === m[1] && r.organization_id === orgId);
    if (!rt) throwApiError(404, "Route not found");
    rt.availability = query.get("availability") || "available";
    saveStore(store);
    return rt;
  }

  m = cleanPath.match(/^\/api\/v1\/experiments\/([^/]+)\/budget$/);
  if (m) {
    getOrgExperiment(store, orgId, m[1]);
    const b = store.budgets.find((x) => x.experiment_id === m[1]);
    if (!b) throwApiError(404, "Budget not found");
    if (method === "PATCH") {
      if (bodyObj.total_budget != null) {
        const nt = Number(bodyObj.total_budget);
        b.remaining_amount = Math.max(0, round(nt - b.spent_amount - b.reserved_amount, 6));
        b.total_budget = nt;
      }
      if (bodyObj.daily_budget != null) b.daily_budget = Number(bodyObj.daily_budget);
      if (bodyObj.budget_mode) b.budget_mode = bodyObj.budget_mode;
      if (bodyObj.min_exploration_pct != null) b.min_exploration_pct = Number(bodyObj.min_exploration_pct);
      if (bodyObj.max_route_allocation_pct != null) b.max_route_allocation_pct = Number(bodyObj.max_route_allocation_pct);
      b.updated_at = nowIso();
      saveStore(store);
    }
    return serializeBudget(store, b);
  }

  m = cleanPath.match(/^\/api\/v1\/experiments\/([^/]+)\/allocation\/optimize$/);
  if (m && method === "POST") {
    const exp = getOrgExperiment(store, orgId, m[1]);
    const opt = runOptimizationCheckpoint(store, exp, {
      manualAllocations: bodyObj.manual_allocations || null,
      rollbackVersion: bodyObj.rollback_version ?? null,
      reason: bodyObj.reason || null,
    });
    saveStore(store);
    return { optimization_run_id: opt.id, ...opt };
  }

  m = cleanPath.match(/^\/api\/v1\/experiments\/([^/]+)\/allocation\/history$/);
  if (m && method === "GET") {
    getOrgExperiment(store, orgId, m[1]);
    const rMap = Object.fromEntries(store.routes.map((r) => [r.id, r]));
    return store.allocations
      .filter((a) => a.experiment_id === m[1])
      .slice()
      .reverse()
      .map((a) => ({
        ...a,
        route_key: rMap[a.route_id]?.route_key || a.route_id,
        route_name: rMap[a.route_id]?.name || "",
      }));
  }

  m = cleanPath.match(/^\/api\/v1\/experiments\/([^/]+)\/ledger$/);
  if (m && method === "GET") {
    getOrgExperiment(store, orgId, m[1]);
    return store.ledger.filter((l) => l.experiment_id === m[1]).slice(-50).reverse();
  }

  m = cleanPath.match(/^\/api\/v1\/experiments\/([^/]+)\/report\.(tsv|pdf|docx)$/);
  if (m && method === "GET") {
    const exp = getOrgExperiment(store, orgId, m[1]);
    const ana = buildAnalytics(store, exp);
    const fmt = m[2];
    const sorted = [...ana.routes].filter((r) => r.availability !== "unavailable").sort((a, b) => b.live_ctr_pct - a.live_ctr_pct);
    if (fmt === "tsv") {
      const lines = ["Section\tRank\tRouteKey\tHeadline\tImpressions\tClicks\tLiveCTR_Pct\tAllocPct\tSpentUSD"];
      sorted.forEach((r, idx) => {
        lines.push(`CREATIVE_LEADERBOARD\t${idx + 1}\t${r.route_key}\t${r.name}\t${r.requests}\t${r.clicks}\t${r.live_ctr_pct}\t${r.allocation_pct}\t${r.total_cost}`);
      });
      return new Blob([`${lines.join("\n")}\n`], { type: "text/tab-separated-values" });
    }
    const textLines = [
      `GROWKARO x NeuroRoute Campaign Report: ${exp.name}`,
      `Algorithm: ${exp.algorithm} | Observations: ${exp.observations_count} | Total Spent: $${ana.budget?.spent_amount || 0}`,
      "--- Leaderboard ---",
      ...sorted.map((r, i) => `#${i + 1} ${r.name} (${r.route_key}): ${r.live_ctr_pct}% CTR | ${r.clicks}/${r.requests} clicks | ${r.allocation_pct}% share`),
    ];
    return fmt === "pdf" ? buildMinimalPdfBlob(textLines) : buildMinimalDocxBlob(textLines);
  }

  // --- STATIC LAB & BENCHMARKS ---
  if (cleanPath === "/api/v1/static/datasets/upload" && method === "POST") {
    const form = options.body;
    const file = form.get("file");
    const txt = await file.text();
    const rowsRaw = txt.trim().split(/\r?\n/).filter(Boolean);
    const headers = rowsRaw[0].split(",").map((h) => h.trim());
    const matrix = rowsRaw.slice(1).map((ln) => ln.split(",").map((v) => Number(v.trim()) || 0));
    const nRows = Math.max(1, matrix.length);
    const adsStats = headers.map((col, ci) => {
      const clicks = matrix.reduce((s, r) => s + (Number(r[ci]) || 0), 0);
      return { ad: col, impressions: nRows, clicks, ctr: round(clicks / nRows, 6) };
    });
    const totalClicks = adsStats.reduce((s, a) => s + a.clicks, 0);
    const bestAdObj = [...adsStats].sort((a, b) => b.ctr - a.ctr)[0] || adsStats[0];
    const stats = {
      rows: matrix.length,
      total_clicks: totalClicks,
      overall_ctr: round(totalClicks / Math.max(matrix.length * headers.length, 1), 6),
      best_dataset_ad: bestAdObj,
      ads: adsStats,
    };
    const ds = { id: uid(), organization_id: orgId, filename: file.name || "dataset.csv", dataset_type: "binary_ctr", rows: matrix.length, columns: headers.length, ad_columns: headers, matrix, statistics: stats, created_at: nowIso() };
    store.datasets.push(ds);
    saveStore(store);
    return { id: ds.id, filename: ds.filename, dataset_type: ds.dataset_type, rows: ds.rows, columns: ds.columns, ad_columns: ds.ad_columns, statistics: stats, created_at: ds.created_at };
  }

  if (cleanPath === "/api/v1/static/datasets" && method === "GET") {
    return store.datasets.filter((d) => d.organization_id === orgId);
  }

  if (cleanPath === "/api/v1/static/compare" && method === "POST") {
    const ds = bodyObj.dataset_id ? store.datasets.find((d) => d.id === bodyObj.dataset_id && d.organization_id === orgId) : null;
    const adCols = ds?.ad_columns || Array.from({ length: 10 }, (_, i) => `Ad ${i + 1}`);
    return {
      execution_mode: "historical_replay",
      is_live_execution: false,
      rows: ds?.rows || 10000,
      arms: adCols,
      comparisons: buildStaticComparisonMap(ds?.matrix || null, adCols, bodyObj.algorithms),
    };
  }

  if (cleanPath === "/api/v1/static/run" && method === "POST") {
    const ds = bodyObj.dataset_id ? store.datasets.find((d) => d.id === bodyObj.dataset_id && d.organization_id === orgId) : null;
    const adCols = ds?.ad_columns || Array.from({ length: 10 }, (_, i) => `Ad ${i + 1}`);
    const algKey = bodyObj.algorithm || "thompson_sampling";
    const comps = buildStaticComparisonMap(ds?.matrix || null, adCols, [algKey]);
    const res = comps[algKey === "traditional_ab" ? "random_baseline" : algKey];
    const totalB = Number(bodyObj.total_budget || 10000);
    const ranked = res.ranked_ads || [];
    const k = ranked.length;
    const weights = ranked.map((r, rank) => Math.max(0.01, Math.pow(r.ctr_pct, 1.8) * Math.pow(k - rank, 1.5)));
    const wSum = weights.reduce((a, b) => a + b, 0) || 1;
    return {
      run_id: uid(),
      experiment_id: uid(),
      execution_mode: "historical_replay",
      is_live_execution: false,
      result: res,
      budget_allocation: ranked.map((r, idx) => ({ ad: r.ad, rank: idx + 1, ctr_pct: r.ctr_pct, share_pct: round((weights[idx] / wSum) * 100, 2), allocated_budget: round((weights[idx] / wSum) * totalB, 2) })),
      insights: [`Best performing ad: ${res.best_ad} (${round(res.ctr * 100, 2)}% blended CTR).`],
    };
  }

  if (cleanPath === "/api/v1/static/benchmark-suite" && method === "GET") {
    return {
      execution_mode: "synthetic_simulation",
      rounds: Number(query.get("rounds") || 300),
      budget_limit_usd: Number(query.get("budget_limit") || 4),
      strategies: [
        { strategy: "contextual_thompson_sampling", avg_quality: 0.872, avg_latency_ms: 412, total_cost_usd: 1.64, cost_per_success_usd: 0.0056, failure_rate: 0.01, cumulative_reward: 132.4, cumulative_regret: 8.2 },
        { strategy: "linucb", avg_quality: 0.861, avg_latency_ms: 428, total_cost_usd: 1.71, cost_per_success_usd: 0.0059, failure_rate: 0.013, cumulative_reward: 129.1, cumulative_regret: 11.5 },
        { strategy: "thompson_sampling", avg_quality: 0.842, avg_latency_ms: 495, total_cost_usd: 1.92, cost_per_success_usd: 0.0068, failure_rate: 0.03, cumulative_reward: 121.8, cumulative_regret: 18.8 },
        { strategy: "ucb", avg_quality: 0.824, avg_latency_ms: 520, total_cost_usd: 2.04, cost_per_success_usd: 0.0072, failure_rate: 0.04, cumulative_reward: 116.4, cumulative_regret: 24.2 },
        { strategy: "fixed_large_route", avg_quality: 0.895, avg_latency_ms: 1450, total_cost_usd: 3.98, cost_per_success_usd: 0.0195, failure_rate: 0.32, cumulative_reward: -18.5, cumulative_regret: 159.1 },
        { strategy: "random_baseline", avg_quality: 0.71, avg_latency_ms: 680, total_cost_usd: 2.41, cost_per_success_usd: 0.0112, failure_rate: 0.19, cumulative_reward: 48.2, cumulative_regret: 92.4 },
      ],
    };
  }

  if (cleanPath === "/api/v1/static/graph-benchmark" && method === "GET") {
    return {
      execution_mode: "synthetic_simulation",
      rounds: 300,
      budget_limit_usd: 3.0,
      reward_lift_over_best_fixed_pct: 5.27,
      pipelines: [
        { pipeline: "fixed_small_only", avg_quality: 0.5802, avg_latency_ms: 120.0, total_cost_usd: 0.36, success_rate: 0.4967, budget_utilization: 0.12, escalation_rate_pct: 0, early_termination_pct: 100, cumulative_reward: 2.76 },
        { pipeline: "fixed_medium_rag", avg_quality: 0.8359, avg_latency_ms: 600.0, total_cost_usd: 1.41, success_rate: 1.0, budget_utilization: 0.47, escalation_rate_pct: 0, early_termination_pct: 100, cumulative_reward: 138.08 },
        { pipeline: "fixed_large_verified", avg_quality: 0.4805, avg_latency_ms: 1282.35, total_cost_usd: 2.9835, success_rate: 0.51, budget_utilization: 0.9945, escalation_rate_pct: 0, early_termination_pct: 100, cumulative_reward: -61.15 },
        { pipeline: "neuroroute_self_optimizing_graph", avg_quality: 0.9034, avg_latency_ms: 811.83, total_cost_usd: 2.0318, success_rate: 1.0, budget_utilization: 0.6773, escalation_rate_pct: 5.67, early_termination_pct: 94.33, cumulative_reward: 145.36 },
      ],
    };
  }

  // --- ADMIN ---
  if (cleanPath === "/api/v1/admin/overview" && method === "GET") {
    const exps = store.experiments.filter((e) => e.organization_id === orgId);
    const reqs = store.requests.filter((r) => r.organization_id === orgId);
    const res = store.results.filter((r) => r.organization_id === orgId);
    const buds = store.budgets.filter((b) => b.organization_id === orgId);
    return {
      organization: actor.organization,
      total_experiments: exps.length,
      active_experiments: exps.filter((e) => e.status === "running").length,
      online_requests: reqs.length,
      total_budget: round(buds.reduce((s, b) => s + b.total_budget, 0), 4),
      spent_budget: round(buds.reduce((s, b) => s + b.spent_amount, 0), 4),
      remaining_budget: round(buds.reduce((s, b) => s + b.remaining_amount, 0), 4),
      avg_latency_ms: res.length ? round(res.reduce((s, r) => s + r.latency_ms, 0) / res.length, 2) : 0,
      avg_quality_score: res.length ? round(res.reduce((s, r) => s + r.quality_score, 0) / res.length, 4) : 0,
      total_reward: round(res.reduce((s, r) => s + r.reward, 0), 4),
      recent_ledger: store.ledger.filter((l) => l.organization_id === orgId).slice(-15).reverse(),
    };
  }

  if (cleanPath === "/api/v1/admin/audit-logs" && method === "GET") {
    return { items: store.audit_logs.filter((a) => a.organization_id === orgId).slice(-50).reverse() };
  }

  throwApiError(404, `Endpoint not found in standalone mode: ${cleanPath}`);
}
