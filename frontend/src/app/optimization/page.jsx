"use client";

import { useState } from "react";
import { FlaskConical, Sparkles } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { DashboardShell } from "@/components/dashboard/DashboardShell";
import { MultiModelComparison } from "@/components/dashboard/MultiModelComparison";
import { Simulator } from "@/components/dashboard/Simulator";
import { AnalysisHistoryPanel } from "@/components/shared/AnalysisHistoryPanel";
import { AppShell } from "@/components/shared/AppShell";
import { AuthGate } from "@/components/shared/AuthGate";
import { bestValueChannels } from "@/lib/ad-platforms";
import { fetchBenchmarkSuite, fetchGraphBenchmark } from "@/lib/api";

function AdaptiveGraphAndRoutingBenchmarks() {
  const [routingBench, setRoutingBench] = useState(null);
  const [graphBench, setGraphBench] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function runRoutingBench() {
    setBusy(true);
    setError("");
    try {
      setRoutingBench(await fetchBenchmarkSuite(300, 4.0));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function runGraphBench() {
    setBusy(true);
    setError("");
    try {
      setGraphBench(await fetchGraphBenchmark(300, 3.0));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="glass-panel mt-6 rounded-3xl p-6">
      <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
        <div>
          <div className="inline-flex items-center gap-2 rounded-full border border-cyanEdge/30 bg-cyanEdge/10 px-3 py-1 text-xs font-black uppercase text-cyanEdge">
            <Sparkles className="h-3.5 w-3.5" />
            Adaptive AI Inference Benchmarks
          </div>
          <h2 className="mt-2 text-2xl font-black">
            Self-Optimizing Computational Graph &amp; Inference Routing Suite
          </h2>
          <p className="mt-1 text-sm text-white/60">
            Compare NeuroRoute&apos;s dynamic computational graph (`ComplexityEstimator` → Visual Processing
            + RAG + Safe AST Tools + Tiered Models + Verifier → `ConfidenceCheck` → Escalation)
            against fixed pipelines and 6 routing policies.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={runRoutingBench}
            className="inline-flex items-center gap-2 rounded-xl border border-violetEdge/40 bg-violetEdge/15 px-4 py-2.5 text-xs font-black text-violet-200 hover:bg-violetEdge/25 disabled:opacity-50"
          >
            <FlaskConical className="h-4 w-4" />
            Run 6-Strategy Inference Benchmark
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={runGraphBench}
            className="inline-flex items-center gap-2 rounded-xl border border-limeSignal/40 bg-limeSignal/15 px-4 py-2.5 text-xs font-black text-limeSignal hover:bg-limeSignal/25 disabled:opacity-50"
          >
            <FlaskConical className="h-4 w-4" />
            Run Self-Optimizing Graph vs. Fixed Benchmark
          </button>
        </div>
      </div>

      {error && (
        <div className="mt-4 rounded-lg border border-roseEdge/40 bg-roseEdge/10 px-4 py-2 text-xs font-bold text-rose-200">
          {error}
        </div>
      )}

      {graphBench && (
        <div className="mt-6 rounded-2xl border border-white/10 bg-white/[0.03] p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-base font-black">
              Self-Optimizing Graph vs. Fixed Pipelines ({graphBench.rounds} queries, $
              {graphBench.budget_limit_usd} cap)
            </h3>
            <div className="flex items-center gap-2">
              <span className="rounded bg-limeSignal/15 px-2.5 py-0.5 text-xs font-black text-limeSignal">
                Reward Lift vs. Best Fixed: {graphBench.reward_lift_over_best_fixed_pct >= 0 ? "+" : ""}
                {graphBench.reward_lift_over_best_fixed_pct}%
              </span>
              <span className="rounded bg-violetEdge/20 px-2.5 py-0.5 text-[10px] font-black uppercase text-violet-200">
                {graphBench.execution_mode}
              </span>
            </div>
          </div>

          <div className="mt-4 h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={(graphBench.pipelines || []).map((row) => ({
                  pipeline: row.pipeline,
                  qualityPct: Number((row.avg_quality * 100).toFixed(1)),
                  successPct: Number((row.success_rate * 100).toFixed(1)),
                }))}
              >
                <CartesianGrid stroke="rgba(255,255,255,0.08)" vertical={false} />
                <XAxis dataKey="pipeline" stroke="rgba(255,255,255,0.55)" tick={{ fontSize: 10 }} />
                <YAxis unit="%" domain={[0, 100]} stroke="rgba(255,255,255,0.55)" tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "#0b1020", border: "1px solid rgba(255,255,255,0.15)" }} />
                <Legend />
                <Bar dataKey="qualityPct" name="Avg Quality %" fill="#25d6ff" radius={[6, 6, 0, 0]} />
                <Bar dataKey="successPct" name="Success Rate %" fill="#74f7b6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[820px] text-left text-xs">
              <thead className="border-b border-white/10 uppercase text-white/50">
                <tr>
                  <th className="px-3 py-2">Pipeline</th>
                  <th className="px-3 py-2">Avg Quality</th>
                  <th className="px-3 py-2">Avg Latency</th>
                  <th className="px-3 py-2">Total Cost</th>
                  <th className="px-3 py-2">Cost / Success</th>
                  <th className="px-3 py-2">Success Rate</th>
                  <th className="px-3 py-2">Escalation %</th>
                  <th className="px-3 py-2">Early Stop %</th>
                  <th className="px-3 py-2">Cum. Reward</th>
                </tr>
              </thead>
              <tbody>
                {(graphBench.pipelines || []).map((row) => (
                  <tr
                    key={row.pipeline}
                    className={`border-b border-white/5 ${
                      row.pipeline === "neuroroute_self_optimizing_graph" ? "bg-limeSignal/5" : ""
                    }`}
                  >
                    <td className="px-3 py-2.5 font-black text-cyanEdge">{row.pipeline}</td>
                    <td className="px-3 py-2.5 text-limeSignal">{(row.avg_quality * 100).toFixed(1)}%</td>
                    <td className="px-3 py-2.5">{row.avg_latency_ms} ms</td>
                    <td className="px-3 py-2.5">${row.total_cost_usd.toFixed(4)}</td>
                    <td className="px-3 py-2.5">${row.cost_per_success_usd.toFixed(5)}</td>
                    <td className="px-3 py-2.5">{(row.success_rate * 100).toFixed(1)}%</td>
                    <td className="px-3 py-2.5 text-amberSignal">{row.escalation_rate_pct}%</td>
                    <td className="px-3 py-2.5">{row.early_termination_pct}%</td>
                    <td className="px-3 py-2.5 font-black">{row.cumulative_reward.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {routingBench && (
        <div className="mt-6 rounded-2xl border border-white/10 bg-white/[0.03] p-5">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-black">
              Synthetic Inference Routing Benchmark ({routingBench.rounds} queries, $
              {routingBench.budget_limit_usd} cap)
            </h3>
            <span className="rounded bg-violetEdge/20 px-2.5 py-0.5 text-[10px] font-black uppercase text-violet-200">
              {routingBench.execution_mode}
            </span>
          </div>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[760px] text-left text-xs">
              <thead className="border-b border-white/10 uppercase text-white/50">
                <tr>
                  <th className="px-3 py-2">Strategy</th>
                  <th className="px-3 py-2">Avg Quality</th>
                  <th className="px-3 py-2">Avg Latency</th>
                  <th className="px-3 py-2">Total Cost</th>
                  <th className="px-3 py-2">Cost / Success</th>
                  <th className="px-3 py-2">Failure Rate</th>
                  <th className="px-3 py-2">Cum. Reward</th>
                  <th className="px-3 py-2">Cum. Regret</th>
                </tr>
              </thead>
              <tbody>
                {routingBench.strategies.map((st) => (
                  <tr key={st.strategy} className="border-b border-white/5">
                    <td className="px-3 py-2.5 font-black text-cyanEdge">{st.strategy}</td>
                    <td className="px-3 py-2.5 text-limeSignal">{(st.avg_quality * 100).toFixed(1)}%</td>
                    <td className="px-3 py-2.5">{st.avg_latency_ms} ms</td>
                    <td className="px-3 py-2.5">${st.total_cost_usd.toFixed(4)}</td>
                    <td className="px-3 py-2.5">${st.cost_per_success_usd.toFixed(5)}</td>
                    <td className="px-3 py-2.5">{(st.failure_rate * 100).toFixed(1)}%</td>
                    <td className="px-3 py-2.5 font-black">{st.cumulative_reward.toFixed(2)}</td>
                    <td className="px-3 py-2.5 text-rose-300">{st.cumulative_regret.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}

export function OptimizationWorkspace() {
  const [customStats, setCustomStats] = useState(null);
  const [backendComparison, setBackendComparison] = useState(null);

  return (
    <div className="grid gap-6">
      <MultiModelComparison
        customStats={customStats}
        backendComparison={backendComparison}
      />

      <section className="grid gap-5 xl:grid-cols-[1fr_360px]">
        <div className="glass-panel rounded-lg p-5">
          <p className="text-sm font-black uppercase text-amberSignal">Best value channels</p>
          <div className="mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-4">
            {bestValueChannels.slice(0, 4).map((channel) => (
              <article
                key={channel.channel}
                className="rounded-lg border border-white/10 bg-white/[0.04] p-4"
              >
                <p className="text-lg font-black">{channel.channel}</p>
                <p className="mt-2 text-sm text-white/56">{channel.useCase}</p>
                <div className="mt-4 flex items-center justify-between gap-2 text-sm">
                  <span className="font-black text-limeSignal">
                    {channel.benchmarkCtr.toFixed(2)}% CTR
                  </span>
                  <span className="text-white/58">{channel.cpcLabel}</span>
                </div>
              </article>
            ))}
          </div>
        </div>
        <AnalysisHistoryPanel scope="user" limit={4} />
      </section>

      <DashboardShell
        embedded
        onStatsChange={setCustomStats}
        onBackendCompare={setBackendComparison}
      />

      <Simulator />

      <AdaptiveGraphAndRoutingBenchmarks />
    </div>
  );
}

export default function OptimizationPage() {
  return (
    <AppShell
      eyebrow="Reinforcement Learning Suite"
      title="Multi-Model Ad Optimization & RL Benchmark"
      description="Empirical comparison of Thompson Sampling, UCB1, Epsilon-Greedy, and Softmax against static A/B testing alongside NeuroRoute's Self-Optimizing Graph benchmarks."
    >
      <AuthGate
        title="Login required for optimization"
        description="Sign in before uploading ad data, viewing channel guidance, or running RL benchmarks."
      >
        <OptimizationWorkspace />
      </AuthGate>
    </AppShell>
  );
}
