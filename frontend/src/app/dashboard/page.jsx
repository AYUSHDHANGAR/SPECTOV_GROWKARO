"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  Cpu,
  DollarSign,
  Gauge,
  Play,
  Plus,
  RefreshCw,
  Square,
  Timer,
  Wallet,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppShell } from "@/components/shared/AppShell";
import { AuthGate } from "@/components/shared/AuthGate";
import { MetricCard } from "@/components/shared/MetricCard";
import {
  createExperiment,
  getAutoStreamStatus,
  getExperimentAnalytics,
  listExperiments,
  runCtrSweep,
  startAutoStream,
  stopAutoStream,
  submitFeedback,
} from "@/lib/api";
import { subscribeExperimentLiveUpdates } from "@/lib/realtime";

function DashboardContent() {
  const [experiments, setExperiments] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [analytics, setAnalytics] = useState(null);
  const [streamStatus, setStreamStatus] = useState({ running: false });
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName] = useState("Live Ad Campaign Optimization");
  const [newDomain, setNewDomain] = useState("live_ads");
  const [newAlgo, setNewAlgo] = useState("contextual_thompson_sampling");
  const [newBudget, setNewBudget] = useState("250");
  const [newDaily, setNewDaily] = useState("50");
  const [newCheckpoint, setNewCheckpoint] = useState("20");
  const [notice, setNotice] = useState("");

  const loadExperiments = useCallback(async () => {
    const res = await listExperiments();
    const items = res.items || [];
    setExperiments(items);
    if (!selectedId && items.length > 0) {
      const liveFirst = items.find((e) => e.mode === "live_online") || items[0];
      setSelectedId(liveFirst.id);
    }
  }, [selectedId]);

  const refreshSelected = useCallback(async () => {
    if (!selectedId) return;
    try {
      const [data, st] = await Promise.all([
        getExperimentAnalytics(selectedId),
        getAutoStreamStatus(selectedId),
      ]);
      setAnalytics(data);
      setStreamStatus(st);
    } catch (err) {
      setNotice(err.message);
    }
  }, [selectedId]);

  useEffect(() => {
    loadExperiments().catch((err) => setNotice(err.message));
  }, [loadExperiments]);

  useEffect(() => {
    if (!selectedId) return undefined;
    refreshSelected();
    return subscribeExperimentLiveUpdates(selectedId, refreshSelected, 3000);
  }, [selectedId, refreshSelected]);

  async function handleCreateExperiment(e) {
    e.preventDefault();
    try {
      const created = await createExperiment({
        name: newName,
        domain: newDomain,
        mode: "live_online",
        algorithm: newAlgo,
        total_budget: Number(newBudget),
        daily_budget: Number(newDaily),
        checkpoint_interval: Number(newCheckpoint),
      });
      setShowCreate(false);
      await loadExperiments();
      setSelectedId(created.id);
      setNotice(`Created live experiment '${created.name}' with ${created.routes_seeded} routes.`);
    } catch (err) {
      setNotice(err.message);
    }
  }

  async function toggleAutoStream() {
    if (!selectedId) return;
    try {
      if (streamStatus.running) {
        await stopAutoStream(selectedId);
        setNotice("Auto-pilot stream stopped.");
      } else {
        await startAutoStream(selectedId, 1.2, 100);
        setNotice("Live Auto-Pilot started — executing requests, collecting rewards, and optimizing budget checkpoints.");
      }
      await refreshSelected();
    } catch (err) {
      setNotice(err.message);
    }
  }

  async function handleRunCtrSweep() {
    if (!selectedId) return;
    try {
      const res = await runCtrSweep(selectedId);
      setNotice(
        `Live CTR sweep: '${res.winning_route_key}' won at ${res.winning_ctr_pct}% (+${res.ctr_lift_pct}% lift). Allocations updated to v${res.allocation_version}.`
      );
      await refreshSelected();
    } catch (err) {
      setNotice(err.message);
    }
  }

  async function sendManualFeedback(reqId, positive) {
    try {
      await submitFeedback(reqId, {
        event_type: analytics?.experiment?.domain === "live_ads" ? "ad_click" : "user_rating",
        quality_score: positive ? 0.96 : 0.22,
        clicked: positive,
        source: "user_feedback",
        idempotency_key: `dash-${reqId}-${positive ? "pos" : "neg"}`,
      });
      setNotice(`Feedback recorded for ${reqId.slice(0, 8)}...`);
      await refreshSelected();
    } catch (err) {
      setNotice(err.message);
    }
  }

  const summary = analytics?.summary;
  const budget = analytics?.budget;
  const exp = analytics?.experiment;

  return (
    <>
      {exp && (
        <div className="mb-3">
          <span className="rounded-full border border-limeSignal/40 bg-limeSignal/15 px-3 py-1 text-[11px] font-black uppercase text-limeSignal">
            {exp.mode === "live_online" ? "LIVE ONLINE MODE" : exp.mode.toUpperCase()} · {exp.domain}
          </span>
        </div>
      )}
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/10 bg-white/[0.03] p-4">
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
              className="rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm font-bold text-white outline-none focus:border-cyanEdge"
            >
              {experiments.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name} ({item.domain} · {item.mode})
                </option>
              ))}
            </select>

            <button
              type="button"
              onClick={refreshSelected}
              className="inline-flex items-center gap-1.5 rounded-lg border border-white/15 bg-white/[0.06] px-3 py-2 text-xs font-bold hover:bg-white/10"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Refresh
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {exp?.mode === "live_online" && (
              <>
                <button
                  type="button"
                  onClick={toggleAutoStream}
                  className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-black transition ${
                    streamStatus.running
                      ? "border border-roseEdge/50 bg-roseEdge/20 text-rose-100"
                      : "bg-limeSignal text-midnight hover:bg-white"
                  }`}
                >
                  {streamStatus.running ? <Square className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
                  {streamStatus.running ? `Stop Live Auto-Pilot (${streamStatus.steps_completed || 0})` : "Start Live Auto-Pilot"}
                </button>
                <button
                  type="button"
                  onClick={handleRunCtrSweep}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-amberSignal/40 bg-amberSignal/15 px-3.5 py-2 text-xs font-black text-amberSignal hover:bg-amberSignal/25"
                >
                  Run Live CTR Sweep Now
                </button>
              </>
            )}
            <button
              type="button"
              onClick={() => setShowCreate((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-cyanEdge/40 bg-cyanEdge/15 px-3.5 py-2 text-xs font-black text-cyanEdge hover:bg-cyanEdge/25"
            >
              <Plus className="h-3.5 w-3.5" />
              New Live Experiment
            </button>
          </div>
        </div>

        {notice && (
          <div className="mb-4 rounded-lg border border-cyanEdge/35 bg-cyanEdge/10 px-4 py-2.5 text-xs font-bold text-cyan-100">
            {notice}
          </div>
        )}

        {showCreate && (
          <form onSubmit={handleCreateExperiment} className="glass-panel mb-6 grid gap-4 rounded-xl p-5 md:grid-cols-3">
            <div>
              <label className="text-xs font-bold text-white/60">Experiment Name</label>
              <input
                required
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="text-xs font-bold text-white/60">Domain</label>
              <select
                value={newDomain}
                onChange={(e) => setNewDomain(e.target.value)}
                className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
              >
                <option value="ai_inference">AI Inference Routing (Routes A–D)</option>
                <option value="live_ads">Live Advertisement Campaign Optimization</option>
              </select>
            </div>
            <div>
              <label className="text-xs font-bold text-white/60">Online Policy</label>
              <select
                value={newAlgo}
                onChange={(e) => setNewAlgo(e.target.value)}
                className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
              >
                <option value="contextual_thompson_sampling">Contextual Thompson Sampling</option>
                <option value="linucb">LinUCB (Contextual)</option>
                <option value="thompson_sampling">Thompson Sampling (Continuous)</option>
                <option value="ucb">UCB1</option>
              </select>
            </div>
            <div>
              <label className="text-xs font-bold text-white/60">Total Budget (USD)</label>
              <input
                type="number"
                step="0.01"
                value={newBudget}
                onChange={(e) => setNewBudget(e.target.value)}
                className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="text-xs font-bold text-white/60">Daily Budget (USD)</label>
              <input
                type="number"
                step="0.01"
                value={newDaily}
                onChange={(e) => setNewDaily(e.target.value)}
                className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="text-xs font-bold text-white/60">Checkpoint Interval (Obs)</label>
              <input
                type="number"
                min="1"
                value={newCheckpoint}
                onChange={(e) => setNewCheckpoint(e.target.value)}
                className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
              />
            </div>
            <div className="md:col-span-3 flex justify-end">
              <button
                type="submit"
                className="rounded-lg bg-limeSignal px-4 py-2 text-xs font-black text-midnight"
              >
                Create &amp; Seed Routes
              </button>
            </div>
          </form>
        )}

        {analytics && (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
              <MetricCard
                label="Online Requests"
                value={summary.total_requests}
                helper={`Policy v${exp.policy_version} · Alloc v${exp.allocation_version}`}
                icon={Activity}
                tone="cyan"
              />
              <MetricCard
                label="Avg Quality"
                value={`${(summary.avg_quality * 100).toFixed(1)}%`}
                helper={`Failure rate: ${(summary.failure_rate * 100).toFixed(1)}%`}
                icon={Gauge}
                tone="lime"
              />
              <MetricCard
                label="Avg Latency"
                value={`${summary.avg_latency_ms.toFixed(0)} ms`}
                helper="Measured execution time"
                icon={Timer}
                tone="violet"
              />
              <MetricCard
                label="Total Spend"
                value={`$${summary.total_cost.toFixed(4)}`}
                helper={`Reserved: $${budget?.reserved_amount?.toFixed(4) ?? "0.0000"}`}
                icon={DollarSign}
                tone="amber"
              />
              <MetricCard
                label="Remaining Budget"
                value={`$${budget?.remaining_amount?.toFixed(2) ?? "0.00"}`}
                helper={`of $${budget?.total_budget?.toFixed(2) ?? "0.00"} (${budget?.budget_mode ?? "n/a"})`}
                icon={Wallet}
                tone="lime"
              />
              <MetricCard
                label="Cumulative Reward"
                value={summary.cumulative_reward.toFixed(2)}
                helper={`Regret: ${summary.cumulative_regret.toFixed(2)}`}
                icon={Cpu}
                tone="cyan"
              />
            </div>

            <div className="mt-6 grid gap-5 lg:grid-cols-2">
              <section className="glass-panel rounded-xl p-5">
                <h2 className="text-base font-black">Route Allocation % vs Observed Traffic %</h2>
                <p className="mt-1 text-xs text-white/55">
                  Controller target shares alongside actual request volume per route.
                </p>
                <div className="mt-4 h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={analytics.routes}>
                      <CartesianGrid stroke="rgba(255,255,255,0.08)" vertical={false} />
                      <XAxis dataKey="route_key" stroke="rgba(255,255,255,0.55)" tick={{ fontSize: 11 }} />
                      <YAxis unit="%" stroke="rgba(255,255,255,0.55)" tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={{ background: "#0b1020", border: "1px solid rgba(255,255,255,0.15)" }} />
                      <Legend />
                      <Bar dataKey="allocation_pct" name="Target Allocation %" fill="#74f7b6" radius={[6, 6, 0, 0]} />
                      <Bar dataKey="traffic_share_pct" name="Observed Traffic %" fill="#25d6ff" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </section>

              <section className="glass-panel rounded-xl p-5">
                <h2 className="text-base font-black">Cumulative Reward &amp; Regret Trajectory</h2>
                <p className="mt-1 text-xs text-white/55">
                  Persisted per-request multi-objective reward and cumulative regret over time.
                </p>
                <div className="mt-4 h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={analytics.history_series}>
                      <CartesianGrid stroke="rgba(255,255,255,0.08)" vertical={false} />
                      <XAxis dataKey="step" stroke="rgba(255,255,255,0.55)" tick={{ fontSize: 11 }} />
                      <YAxis stroke="rgba(255,255,255,0.55)" tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={{ background: "#0b1020", border: "1px solid rgba(255,255,255,0.15)" }} />
                      <Legend />
                      <Line type="monotone" dataKey="cumulative_reward" name="Cumulative Reward" stroke="#74f7b6" strokeWidth={2.5} dot={false} />
                      <Line type="monotone" dataKey="cumulative_regret" name="Cumulative Regret" stroke="#ff4ecd" strokeWidth={2} dot={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </section>
            </div>

            <section className="glass-panel mt-6 rounded-xl p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-base font-black">Recent Live Routing Decisions</h2>
                <span className="text-xs text-white/50">
                  Exploration: {(summary.exploration_ratio * 100).toFixed(1)}% · Exploitation: {(summary.exploitation_ratio * 100).toFixed(1)}%
                </span>
              </div>
              <div className="mt-4 overflow-x-auto">
                <table className="w-full min-w-[760px] text-left text-xs">
                  <thead className="border-b border-white/10 text-white/50 uppercase">
                    <tr>
                      <th className="px-3 py-2">Request</th>
                      <th className="px-3 py-2">Route</th>
                      <th className="px-3 py-2">Exec Mode</th>
                      <th className="px-3 py-2">Quality</th>
                      <th className="px-3 py-2">Latency</th>
                      <th className="px-3 py-2">Cost</th>
                      <th className="px-3 py-2">Reward</th>
                      <th className="px-3 py-2">Feedback</th>
                    </tr>
                  </thead>
                  <tbody>
                    {analytics.recent_decisions.length === 0 ? (
                      <tr>
                        <td colSpan={8} className="px-3 py-6 text-center text-white/50">
                          No live requests recorded yet. Click &quot;Start Live Auto-Pilot&quot; or dispatch a query on Live Routing.
                        </td>
                      </tr>
                    ) : (
                      analytics.recent_decisions.map((item) => (
                        <tr key={item.request_id} className="border-b border-white/5 hover:bg-white/[0.03]">
                          <td className="px-3 py-2.5 font-mono text-cyan-200">{item.request_id.slice(0, 8)}</td>
                          <td className="px-3 py-2.5 font-bold">{item.route_key}</td>
                          <td className="px-3 py-2.5">
                            <span className="rounded bg-white/10 px-2 py-0.5 text-[10px] font-bold">
                              {item.execution_mode}
                            </span>
                          </td>
                          <td className="px-3 py-2.5 text-limeSignal">{(item.quality_score * 100).toFixed(1)}%</td>
                          <td className="px-3 py-2.5">{item.latency_ms.toFixed(0)} ms</td>
                          <td className="px-3 py-2.5">${item.actual_cost.toFixed(5)}</td>
                          <td className="px-3 py-2.5 font-black">{item.reward.toFixed(3)}</td>
                          <td className="px-3 py-2.5 flex gap-1.5">
                            <button
                              type="button"
                              onClick={() => sendManualFeedback(item.request_id, true)}
                              className="rounded border border-limeSignal/40 bg-limeSignal/15 px-2 py-0.5 text-[10px] font-bold text-limeSignal"
                            >
                              +1 Good
                            </button>
                            <button
                              type="button"
                              onClick={() => sendManualFeedback(item.request_id, false)}
                              className="rounded border border-roseEdge/40 bg-roseEdge/15 px-2 py-0.5 text-[10px] font-bold text-rose-200"
                            >
                              -1 Poor
                            </button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </section>

            <div className="mt-6 grid gap-5 lg:grid-cols-2">
              <section className="glass-panel rounded-xl p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-base font-black">Live Automation &amp; CTR Optimization Feed</h2>
                  <span className="rounded bg-limeSignal/15 px-2 py-0.5 text-[10px] font-black text-limeSignal">
                    {(analytics.ctr_automation_events || []).length} sweeps persisted
                  </span>
                </div>
                <p className="mt-1 text-xs text-white/55">
                  Auto-Pilot evaluates live channel CTR / win-rate, logs winning lift %, and shifts
                  route allocations automatically.
                </p>
                <div className="mt-3 grid gap-2">
                  {(analytics.routes || []).length > 0 && (
                    <div className="grid gap-2 sm:grid-cols-2">
                      {analytics.routes.map((r) => (
                        <div key={r.route_id} className="rounded-lg border border-white/10 bg-white/[0.03] p-2.5 text-xs">
                          <div className="flex items-center justify-between">
                            <span className="font-black text-cyanEdge">{r.route_key}</span>
                            <span className="font-black text-limeSignal">{r.live_ctr_pct ?? 0}% CTR/Pass</span>
                          </div>
                          <p className="mt-1 text-[11px] text-white/55">
                            Target: {r.allocation_pct.toFixed(1)}% · Reqs: {r.requests}
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                  {(analytics.ctr_automation_events || []).length === 0 ? (
                    <p className="mt-2 text-xs text-white/45">
                      No CTR automation sweeps yet. Start Live Auto-Pilot or click &ldquo;Run Live CTR Sweep Now&rdquo;.
                    </p>
                  ) : (
                    analytics.ctr_automation_events.slice(0, 5).map((ev) => (
                      <div key={ev.id} className="rounded-lg border border-white/10 bg-midnight/60 p-3 text-xs">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-black text-limeSignal">
                            Winner: {ev.winning_route_key} ({ev.winning_ctr_or_quality.toFixed(1)}%)
                          </span>
                          <span className="rounded bg-amberSignal/15 px-2 py-0.5 text-[10px] font-black text-amberSignal">
                            +{ev.ctr_lift_pct.toFixed(1)}% lift
                          </span>
                        </div>
                        <p className="mt-1 text-[11px] text-white/70">{ev.action_taken}</p>
                      </div>
                    ))
                  )}
                </div>
              </section>

              <section className="glass-panel rounded-xl p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-base font-black">Persisted Self-Optimizing Graph Traces</h2>
                  <span className="rounded bg-cyanEdge/15 px-2 py-0.5 text-[10px] font-black text-cyanEdge">
                    {summary.graph_traces_count ?? 0} traces · {summary.graph_escalations_count ?? 0} escalations
                  </span>
                </div>
                <p className="mt-1 text-xs text-white/55">
                  Complexity tier, confidence threshold check, escalation count, and node hops saved in DB / Supabase.
                </p>
                <div className="mt-3 grid gap-2">
                  {(analytics.graph_traces || []).length === 0 ? (
                    <p className="text-xs text-white/45">
                      No dynamic graph traces recorded yet for this experiment. Dispatch a query on Live Routing or run Auto-Pilot.
                    </p>
                  ) : (
                    analytics.graph_traces.slice(0, 5).map((gt) => (
                      <div key={gt.id} className="rounded-lg border border-white/10 bg-midnight/60 p-3 text-xs">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-black text-cyanEdge uppercase">
                            Tier: {gt.tier} ({gt.primary_model_tier})
                          </span>
                          <span className="text-[11px] font-bold text-limeSignal">
                            Conf: {(gt.confidence_score * 100).toFixed(1)}% / {(gt.confidence_threshold * 100).toFixed(0)}% · Esc: {gt.escalations_count}
                          </span>
                        </div>
                        <p className="mt-1 text-[11px] text-white/70">
                          {gt.termination_reason} · {gt.total_latency_ms.toFixed(0)} ms · ${gt.total_cost.toFixed(5)} · {(gt.execution_trace || []).length} hops
                        </p>
                      </div>
                    ))
                  )}
                </div>
              </section>
            </div>
          </>
        )}
    </>
  );
}

export default function DashboardPage() {
  return (
    <AppShell
      eyebrow="Live Control Plane"
      title="Adaptive Routing & Budget Dashboard"
      description="Real-time persisted telemetry across active AI inference routes and live advertisement campaigns."
    >
      <AuthGate>
        <DashboardContent />
      </AuthGate>
    </AppShell>
  );
}
