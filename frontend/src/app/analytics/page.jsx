"use client";

import { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { AppShell } from "@/components/shared/AppShell";
import { AuthGate } from "@/components/shared/AuthGate";
import {
  downloadExperimentPdf,
  getExperimentAnalytics,
  listExperiments,
} from "@/lib/api";

function AnalyticsContent() {
  const [experiments, setExperiments] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [analytics, setAnalytics] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    listExperiments()
      .then((res) => {
        const items = res.items || [];
        setExperiments(items);
        if (items.length > 0) setSelectedId(items[0].id);
      })
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    getExperimentAnalytics(selectedId)
      .then(setAnalytics)
      .catch((err) => setError(err.message));
  }, [selectedId]);

  return (
    <>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm font-bold"
          >
            {experiments.map((exp) => (
              <option key={exp.id} value={exp.id}>
                {exp.name} ({exp.algorithm})
              </option>
            ))}
          </select>

          {selectedId && (
            <button
              type="button"
              onClick={() => downloadExperimentPdf(selectedId)}
              className="inline-flex items-center gap-2 rounded-lg bg-limeSignal px-4 py-2 text-xs font-black text-midnight hover:bg-white"
            >
              <Download className="h-4 w-4" />
              Export Experiment PDF
            </button>
          )}
        </div>

        {error && (
          <div className="mb-4 rounded-lg border border-roseEdge/40 bg-roseEdge/10 px-4 py-2 text-xs font-bold text-rose-200">
            {error}
          </div>
        )}

        {analytics && (
          <>
            <section className="glass-panel rounded-xl p-5">
              <h2 className="text-base font-black">Persisted Bandit State per Route</h2>
              <div className="mt-4 overflow-x-auto">
                <table className="w-full min-w-[760px] text-left text-xs">
                  <thead className="border-b border-white/10 uppercase text-white/50">
                    <tr>
                      <th className="px-3 py-2">Route</th>
                      <th className="px-3 py-2">Type</th>
                      <th className="px-3 py-2">Allocation %</th>
                      <th className="px-3 py-2">Observations</th>
                      <th className="px-3 py-2">Mean Estimate</th>
                      <th className="px-3 py-2">Avg Quality</th>
                      <th className="px-3 py-2">Avg Cost</th>
                      <th className="px-3 py-2">Posterior Details</th>
                    </tr>
                  </thead>
                  <tbody>
                    {analytics.routes.map((r) => (
                      <tr key={r.route_id} className="border-b border-white/5">
                        <td className="px-3 py-2.5 font-black text-cyanEdge">{r.route_key}</td>
                        <td className="px-3 py-2.5">{r.route_type}</td>
                        <td className="px-3 py-2.5 font-bold text-limeSignal">{r.allocation_pct.toFixed(2)}%</td>
                        <td className="px-3 py-2.5">{r.bandit_observations}</td>
                        <td className="px-3 py-2.5 font-mono">{r.bandit_mean_estimate.toFixed(4)}</td>
                        <td className="px-3 py-2.5">{(r.avg_quality * 100).toFixed(1)}%</td>
                        <td className="px-3 py-2.5">${r.avg_cost.toFixed(5)}</td>
                        <td className="px-3 py-2.5 font-mono text-[11px] text-white/65">
                          {JSON.stringify(r.bandit_state_summary)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            <section className="glass-panel mt-6 rounded-xl p-5">
              <h2 className="text-base font-black">Optimization Checkpoint History</h2>
              <div className="mt-4 grid gap-3">
                {analytics.optimization_runs.length === 0 ? (
                  <p className="text-xs text-white/55">
                    No optimization checkpoints executed yet. Checkpoints trigger automatically every{" "}
                    {analytics.experiment.checkpoint_interval} observations or manually from Budgets.
                  </p>
                ) : (
                  analytics.optimization_runs.map((run) => (
                    <article
                      key={run.id}
                      className="rounded-lg border border-white/10 bg-white/[0.03] p-4"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-xs font-black uppercase text-limeSignal">
                          v{run.allocation_version} · {run.trigger_type} (obs={run.observations_processed})
                        </span>
                        <span className="text-[11px] text-white/50">
                          {new Date(run.created_at).toLocaleString()}
                        </span>
                      </div>
                      <p className="mt-2 text-xs leading-5 text-white/80">{run.rationale}</p>
                      <p className="mt-2 font-mono text-[11px] text-cyan-200">
                        New Split: {JSON.stringify(run.new_allocation)}
                      </p>
                    </article>
                  ))
                )}
              </div>
            </section>
          </>
        )}
    </>
  );
}

export default function AnalyticsPage() {
  return (
    <AppShell
      eyebrow="Online Learning Posteriors & Checkpoints"
      title="Bandit State & Optimization Rationale"
      description="Inspect persisted Thompson Sampling posteriors, UCB/LinUCB estimates, exploration ratios, and checkpoint rationales."
    >
      <AuthGate>
        <AnalyticsContent />
      </AuthGate>
    </AppShell>
  );
}
