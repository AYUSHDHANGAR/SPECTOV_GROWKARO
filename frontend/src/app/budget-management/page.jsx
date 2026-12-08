"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { CheckCircle2, IndianRupee, RotateCcw, Sliders, Wallet } from "lucide-react";
import { AppShell } from "@/components/shared/AppShell";
import { AuthGate } from "@/components/shared/AuthGate";
import { ALLOCATION_ALGORITHMS } from "@/components/shared/ResultSummary";
import { formatPercent, getBudgetAllocation } from "@/lib/analysis";
import {
  getAllocationHistory,
  getBudgetLedger,
  getExperimentAnalytics,
  getExperimentBudget,
  listExperiments,
  listRoutes,
  optimizeAllocation,
  updateExperimentBudget,
} from "@/lib/api";
import { getUserHistory } from "@/lib/history-store";

function formatMoney(amount, currency) {
  if (currency === "INR") {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: "INR",
      maximumFractionDigits: 0,
    }).format(amount);
  }
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amount);
}

function BudgetManagementContent() {
  const [experiments, setExperiments] = useState([]);
  const [experimentId, setExperimentId] = useState("");
  const [budget, setBudget] = useState(null);
  const [routes, setRoutes] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [history, setHistory] = useState([]);
  const [ledger, setLedger] = useState([]);
  const [manualSplits, setManualSplits] = useState({});
  const [totalInput, setTotalInput] = useState("");
  const [dailyInput, setDailyInput] = useState("");
  const [modeInput, setModeInput] = useState("automatic");
  const [minExplore, setMinExplore] = useState("0.05");
  const [maxCap, setMaxCap] = useState("0.75");
  const [plannerBudget, setPlannerBudget] = useState(10000);
  const [plannerCurrency, setPlannerCurrency] = useState("INR");
  const [selectedAlgo, setSelectedAlgo] = useState("ucb");
  const [plannerSource, setPlannerSource] = useState("live_routes");
  const [savedHistory, setSavedHistory] = useState([]);
  const [message, setMessage] = useState("");

  const loadAll = useCallback(async (id) => {
    if (!id) return;
    const [b, r, h, l, a] = await Promise.all([
      getExperimentBudget(id),
      listRoutes(id),
      getAllocationHistory(id),
      getBudgetLedger(id),
      getExperimentAnalytics(id),
    ]);
    setBudget(b);
    setRoutes(r);
    setHistory(h);
    setLedger(l);
    setAnalytics(a);
    setTotalInput(String(b.total_budget));
    setDailyInput(String(b.daily_budget));
    setModeInput(b.budget_mode);
    setMinExplore(String(b.min_exploration_pct));
    setMaxCap(String(b.max_route_allocation_pct));

    const latestVersion = h[0]?.allocation_version;
    const current = {};
    h.filter((item) => item.allocation_version === latestVersion).forEach((item) => {
      current[item.route_key] = String(item.allocation_percentage);
    });
    setManualSplits(current);
  }, []);

  useEffect(() => {
    setSavedHistory(getUserHistory());
    listExperiments()
      .then((res) => {
        const live = (res.items || []).filter((e) => e.mode === "live_online");
        setExperiments(live);
        if (live.length > 0) setExperimentId(live[0].id);
      })
      .catch((err) => setMessage(err.message));
  }, []);

  useEffect(() => {
    loadAll(experimentId).catch((err) => setMessage(err.message));
  }, [experimentId, loadAll]);

  const plannerStats = useMemo(() => {
    if (plannerSource === "saved_static" && savedHistory[0]?.stats) {
      return savedHistory[0].stats;
    }
    const routeMetrics = analytics?.routes || [];
    if (routeMetrics.length > 0) {
      const adDetails = routeMetrics.map((r) => {
        const obs = Math.max(r.bandit_observations || 10, 1);
        const ctr = Math.max((r.avg_quality || r.bandit_mean_estimate || 0.5) * 100, 0.5);
        return {
          ad: r.name || r.route_key,
          route_key: r.route_key,
          impressions: obs,
          clicks: Math.round((obs * ctr) / 100),
          ctr,
        };
      });
      return {
        filename: analytics?.experiment?.name || "Live Experiment Routes",
        rows: adDetails.reduce((s, a) => s + a.impressions, 0),
        columns: adDetails.length,
        totalClicks: adDetails.reduce((s, a) => s + a.clicks, 0),
        overallCtr:
          adDetails.reduce((s, a) => s + a.ctr, 0) / Math.max(adDetails.length, 1),
        bestAd: adDetails.slice().sort((a, b) => b.ctr - a.ctr)[0]?.ad || "Route A",
        adDetails,
      };
    }
    return {
      filename: "GrowKaro Sample Channels",
      rows: 1000,
      columns: 4,
      totalClicks: 215,
      overallCtr: 21.5,
      bestAd: "Route B",
      adDetails: [
        { ad: "Google Search / Route B", impressions: 250, clicks: 72, ctr: 28.8 },
        { ad: "Meta Reels / Route C", impressions: 250, clicks: 64, ctr: 25.6 },
        { ad: "Direct Small / Route A", impressions: 250, clicks: 49, ctr: 19.6 },
        { ad: "Display Fallback / Route D", impressions: 250, clicks: 30, ctr: 12.0 },
      ],
    };
  }, [analytics, plannerSource, savedHistory]);

  const growkaroBudgetPlan = useMemo(
    () => getBudgetAllocation(plannerStats, plannerBudget, selectedAlgo),
    [plannerStats, plannerBudget, selectedAlgo]
  );

  async function applyPlannerToLiveController() {
    if (!experimentId || plannerSource !== "live_routes") {
      setMessage("Select 'Live Experiment Routes' source to sync percentages into the backend controller.");
      return;
    }
    const allocMap = {};
    let allocatedPct = 0;
    const validRows = growkaroBudgetPlan.filter((item) => item.route_key);
    if (!validRows.length) return;
    validRows.forEach((item, idx) => {
      const pct =
        idx === validRows.length - 1
          ? Number(Math.max(0, 100 - allocatedPct).toFixed(4))
          : Number(item.share.toFixed(4));
      allocatedPct += pct;
      allocMap[item.route_key] = pct;
    });
    try {
      const res = await optimizeAllocation(experimentId, {
        manual_allocations: allocMap,
        reason: `Applied GrowKaro ${selectedAlgo} allocation split from Budget Console`,
      });
      setMessage(`Applied GrowKaro ${selectedAlgo} allocation (v${res.allocation_version}) to live experiment!`);
      await loadAll(experimentId);
    } catch (err) {
      setMessage(err.message);
    }
  }

  async function saveBudgetSettings(e) {
    e.preventDefault();
    try {
      await updateExperimentBudget(experimentId, {
        total_budget: Number(totalInput),
        daily_budget: Number(dailyInput),
        budget_mode: modeInput,
        min_exploration_pct: Number(minExplore),
        max_route_allocation_pct: Number(maxCap),
      });
      setMessage("Budget configuration updated atomically.");
      await loadAll(experimentId);
    } catch (err) {
      setMessage(err.message);
    }
  }

  async function triggerAutoOptimize() {
    try {
      const res = await optimizeAllocation(experimentId, {});
      setMessage(`Optimization checkpoint v${res.allocation_version}: ${res.rationale}`);
      await loadAll(experimentId);
    } catch (err) {
      setMessage(err.message);
    }
  }

  async function applyManualOverride() {
    try {
      const numeric = {};
      Object.entries(manualSplits).forEach(([k, v]) => {
        numeric[k] = Number(v);
      });
      const res = await optimizeAllocation(experimentId, {
        manual_allocations: numeric,
        reason: "Manual operator override via Budget Console",
      });
      setMessage(`Applied manual allocation v${res.allocation_version}.`);
      await loadAll(experimentId);
    } catch (err) {
      setMessage(err.message);
    }
  }

  async function rollbackToVersion(ver) {
    try {
      const res = await optimizeAllocation(experimentId, {
        rollback_version: ver,
        reason: `Rolled back to v${ver}`,
      });
      setMessage(`Rolled back successfully to v${ver} (new v${res.allocation_version}).`);
      await loadAll(experimentId);
    } catch (err) {
      setMessage(err.message);
    }
  }

  const uniqueVersions = [...new Set(history.map((h) => h.allocation_version))];

  return (
    <div className="grid gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <select
          value={experimentId}
          onChange={(e) => setExperimentId(e.target.value)}
          className="rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm font-bold"
        >
          {experiments.map((exp) => (
            <option key={exp.id} value={exp.id}>
              {exp.name}
            </option>
          ))}
        </select>

        <button
          type="button"
          onClick={triggerAutoOptimize}
          className="inline-flex items-center gap-2 rounded-lg bg-limeSignal px-4 py-2 text-xs font-black text-midnight hover:bg-white"
        >
          <Sliders className="h-4 w-4" />
          Run Optimization Checkpoint Now
        </button>
      </div>

      {message && (
        <div className="rounded-lg border border-cyanEdge/40 bg-cyanEdge/10 px-4 py-2.5 text-xs font-bold text-cyan-100">
          {message}
        </div>
      )}

      {/* Exact GrowKaro Interactive Rank & Algorithm Budget Allocation */}
      <section className="glass-panel rounded-lg p-6">
        <div className="grid gap-6 lg:grid-cols-[340px_1fr] lg:items-start">
          <div>
            <div className="flex items-center gap-2 text-sm font-black uppercase text-limeSignal">
              <IndianRupee className="h-4 w-4" />
              GrowKaro Budget Allocation
            </div>
            <h2 className="mt-2 text-2xl font-black">Enter total budget</h2>
            <p className="mt-2 text-sm leading-6 text-white/58">
              GrowKaro splits the budget across ranked ads or routes using Multi-Armed Bandit
              algorithms. Higher rank and higher CTR/reward receive a larger share.
            </p>

            <div className="mt-4 grid gap-3">
              <div className="flex gap-2">
                <label className="grid flex-1 gap-1.5 text-xs font-bold uppercase text-white/60">
                  Total promotion budget
                  <input
                    type="number"
                    min={0}
                    value={plannerBudget}
                    onChange={(event) => setPlannerBudget(Number(event.target.value))}
                    className="rounded-lg border border-white/10 bg-midnight/70 px-3 py-2.5 text-base font-black text-white outline-none focus:border-cyanEdge"
                  />
                </label>
                <label className="grid w-24 gap-1.5 text-xs font-bold uppercase text-white/60">
                  Currency
                  <select
                    value={plannerCurrency}
                    onChange={(e) => setPlannerCurrency(e.target.value)}
                    className="rounded-lg border border-white/10 bg-midnight/70 px-2.5 py-2.5 text-sm font-black text-white outline-none"
                  >
                    <option value="INR">₹ INR</option>
                    <option value="USD">$ USD</option>
                  </select>
                </label>
              </div>

              <div>
                <p className="text-xs font-bold uppercase text-white/55">Data Source</p>
                <div className="mt-1.5 grid grid-cols-2 gap-1.5 rounded-lg border border-white/10 bg-white/[0.04] p-1 text-xs">
                  <button
                    type="button"
                    onClick={() => setPlannerSource("live_routes")}
                    className={`rounded-md px-2 py-1.5 font-bold transition ${
                      plannerSource === "live_routes"
                        ? "bg-cyanEdge text-midnight"
                        : "text-white/65 hover:text-white"
                    }`}
                  >
                    Live Routes
                  </button>
                  <button
                    type="button"
                    onClick={() => setPlannerSource("saved_static")}
                    disabled={!savedHistory.length}
                    className={`rounded-md px-2 py-1.5 font-bold transition disabled:opacity-40 ${
                      plannerSource === "saved_static"
                        ? "bg-cyanEdge text-midnight"
                        : "text-white/65 hover:text-white"
                    }`}
                  >
                    Static Result ({savedHistory.length})
                  </button>
                </div>
              </div>
            </div>

            <div className="mt-5">
              <p className="text-xs font-black uppercase text-cyanEdge">Allocation Algorithm</p>
              <div className="mt-2 grid grid-cols-2 gap-1.5 rounded-xl border border-white/15 bg-white/5 p-1 text-xs sm:grid-cols-3">
                {ALLOCATION_ALGORITHMS.map((algo) => (
                  <button
                    key={algo.id}
                    type="button"
                    onClick={() => setSelectedAlgo(algo.id)}
                    className={`rounded-lg px-2.5 py-2 text-center font-bold transition ${
                      selectedAlgo === algo.id
                        ? "bg-limeSignal text-midnight shadow"
                        : "text-white/60 hover:text-white"
                    }`}
                  >
                    {algo.label}
                  </button>
                ))}
              </div>
              <p className="mt-2 text-xs leading-5 text-white/50">
                {selectedAlgo === "thompson_sampling" &&
                  "Thompson: Bayesian posterior weights strongly prioritize the top winner while testing contenders."}
                {selectedAlgo === "ucb" &&
                  "UCB1: Upper Confidence Bound deterministic exploration-exploitation trade-off."}
                {selectedAlgo === "epsilon_greedy" &&
                  "ε-Greedy: Allocates 90% direct to best performer, 10% across contender arms."}
                {selectedAlgo === "softmax" &&
                  "Softmax: Probability-proportional Boltzmann temperature distribution."}
                {selectedAlgo === "traditional_ab" &&
                  "Traditional A/B: Static equal 1/K split to all arms (underperformers consume equal budget)."}
              </p>
            </div>

            {plannerSource === "live_routes" && (
              <button
                type="button"
                onClick={applyPlannerToLiveController}
                className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-lg border border-limeSignal/40 bg-limeSignal/15 px-4 py-2.5 text-xs font-black text-limeSignal hover:bg-limeSignal/25"
              >
                <CheckCircle2 className="h-4 w-4" />
                Apply {selectedAlgo} Split to Live Budget Controller
              </button>
            )}
          </div>

          <div className="grid gap-3">
            {growkaroBudgetPlan.map((ad, index) => (
              <article key={ad.ad} className="rounded-lg border border-white/10 bg-white/[0.04] p-4">
                <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                  <div>
                    <p className="text-xs font-black uppercase text-white/42">
                      Rank {ad.rank} · CTR / Quality {formatPercent(ad.ctr)}
                    </p>
                    <h4 className="text-xl font-black">{ad.ad}</h4>
                  </div>
                  <div className="text-left sm:text-right">
                    <p className="text-2xl font-black text-limeSignal">
                      {formatMoney(ad.budget, plannerCurrency)}
                    </p>
                    <p className="text-xs font-bold text-white/45">
                      {formatPercent(ad.share)} of budget
                    </p>
                  </div>
                </div>
                <div className="mt-3 h-3 overflow-hidden rounded-full bg-white/10">
                  <div
                    className="h-full rounded-full bg-limeSignal transition-all"
                    style={{ width: `${Math.min(100, ad.share)}%` }}
                  />
                </div>
                <p className="mt-3 text-sm leading-6 text-white/60">
                  {index === 0
                    ? "Highest priority. Give this ad/route the biggest share."
                    : "Supporting arm. Keep allocation scaled to observed empirical performance."}
                </p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Live Atomic Budget Guardrails & Manual Controller */}
      {budget && (
        <div className="grid gap-5 lg:grid-cols-2">
          <form onSubmit={saveBudgetSettings} className="glass-panel grid gap-4 rounded-xl p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="flex items-center gap-2 text-base font-black">
                <Wallet className="h-4 w-4 text-limeSignal" />
                Atomic Live Guardrails ({budget.currency})
              </h2>
              <span className="text-xs font-bold text-cyanEdge">
                Spent: ${budget.spent_amount.toFixed(4)} · Reserved: $
                {budget.reserved_amount.toFixed(4)} · Rem: ${budget.remaining_amount.toFixed(4)}
              </span>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="text-xs font-bold text-white/60">Total Budget</label>
                <input
                  type="number"
                  step="0.01"
                  value={totalInput}
                  onChange={(e) => setTotalInput(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="text-xs font-bold text-white/60">Daily Budget</label>
                <input
                  type="number"
                  step="0.01"
                  value={dailyInput}
                  onChange={(e) => setDailyInput(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="text-xs font-bold text-white/60">Controller Mode</label>
                <select
                  value={modeInput}
                  onChange={(e) => setModeInput(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
                >
                  <option value="automatic">Automatic Optimization</option>
                  <option value="manual">Manual Control</option>
                  <option value="paused">Paused (Block Spend)</option>
                </select>
              </div>
              <div>
                <label className="text-xs font-bold text-white/60">
                  Min Exploration Floor (0–0.4)
                </label>
                <input
                  type="number"
                  step="0.01"
                  value={minExplore}
                  onChange={(e) => setMinExplore(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="text-xs font-bold text-white/60">Max Route Cap (0.1–1.0)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0.1"
                  max="1"
                  value={maxCap}
                  onChange={(e) => setMaxCap(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
                />
              </div>
            </div>

            <button
              type="submit"
              className="rounded-lg bg-cyanEdge px-4 py-2.5 text-xs font-black text-midnight hover:bg-white"
            >
              Save Budget Guardrails
            </button>
          </form>

          <section className="glass-panel rounded-xl p-5">
            <h2 className="text-base font-black">Manual Allocation Override (Sum = 100%)</h2>
            <div className="mt-3 grid gap-2.5">
              {routes.map((r) => (
                <div key={r.id} className="flex items-center justify-between gap-3">
                  <span className="text-xs font-bold text-white/80">{r.name}</span>
                  <input
                    type="number"
                    step="0.1"
                    value={manualSplits[r.route_key] ?? "0"}
                    onChange={(e) =>
                      setManualSplits((prev) => ({ ...prev, [r.route_key]: e.target.value }))
                    }
                    className="w-28 rounded-lg border border-white/15 bg-midnight px-2.5 py-1.5 text-right text-xs font-bold"
                  />
                </div>
              ))}
            </div>
            <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
              <button
                type="button"
                onClick={applyManualOverride}
                className="rounded-lg border border-amberSignal/40 bg-amberSignal/15 px-3.5 py-2 text-xs font-black text-amberSignal"
              >
                Apply Manual Split
              </button>
              <div className="flex flex-wrap gap-1.5">
                {uniqueVersions.slice(0, 4).map((ver) => (
                  <button
                    key={ver}
                    type="button"
                    onClick={() => rollbackToVersion(ver)}
                    className="inline-flex items-center gap-1 rounded border border-white/15 bg-white/[0.05] px-2.5 py-1 text-[11px] font-bold hover:bg-white/10"
                  >
                    <RotateCcw className="h-3 w-3" />
                    v{ver}
                  </button>
                ))}
              </div>
            </div>
          </section>
        </div>
      )}

      <section className="glass-panel rounded-xl p-5">
        <h2 className="text-base font-black">Atomic Spending Ledger (Recent Transactions)</h2>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[680px] text-left text-xs">
            <thead className="border-b border-white/10 uppercase text-white/50">
              <tr>
                <th className="px-3 py-2">Type</th>
                <th className="px-3 py-2">Amount</th>
                <th className="px-3 py-2">Balance After</th>
                <th className="px-3 py-2">Request ID</th>
                <th className="px-3 py-2">Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {ledger.map((row) => (
                <tr key={row.id} className="border-b border-white/5">
                  <td className="px-3 py-2 font-black uppercase text-cyanEdge">
                    {row.transaction_type}
                  </td>
                  <td className="px-3 py-2 font-mono">${row.amount.toFixed(6)}</td>
                  <td className="px-3 py-2 font-mono text-limeSignal">
                    ${row.balance_after.toFixed(6)}
                  </td>
                  <td className="px-3 py-2 font-mono text-white/50">
                    {row.request_id?.slice(0, 8) || "-"}
                  </td>
                  <td className="px-3 py-2 text-white/55">
                    {new Date(row.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

export default function BudgetManagementPage() {
  return (
    <AppShell
      eyebrow="Budget Allocation Controller"
      title="GrowKaro Budget Allocation & Atomic Ledger"
      description="Allocate campaign & route budgets via Thompson Sampling, UCB1, ε-Greedy, Softmax, or Static A/B, and enforce atomic live spend guardrails."
    >
      <AuthGate>
        <BudgetManagementContent />
      </AuthGate>
    </AppShell>
  );
}
