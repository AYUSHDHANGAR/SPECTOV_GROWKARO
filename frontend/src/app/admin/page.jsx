"use client";

import { useCallback, useEffect, useState } from "react";
import { Pause, Play, ShieldCheck, Square } from "lucide-react";
import { AppShell } from "@/components/shared/AppShell";
import { AuthGate } from "@/components/shared/AuthGate";
import { MetricCard } from "@/components/shared/MetricCard";
import {
  controlExperiment,
  fetchAdminOverview,
  fetchAuditLogs,
  listExperiments,
} from "@/lib/api";

function AdminContent() {
  const [overview, setOverview] = useState(null);
  const [experiments, setExperiments] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try {
      const [ov, exps, logs] = await Promise.all([
        fetchAdminOverview(),
        listExperiments(),
        fetchAuditLogs(),
      ]);
      setOverview(ov);
      setExperiments(exps.items || []);
      setAuditLogs(logs.items || []);
      setError("");
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  async function handleAction(id, action) {
    try {
      await controlExperiment(id, action);
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <>
        {error && (
          <div className="mb-4 rounded-lg border border-roseEdge/40 bg-roseEdge/10 px-4 py-2 text-xs font-bold text-rose-200">
            {error}
          </div>
        )}

        {overview && (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <MetricCard
              label="Active Experiments"
              value={`${overview.active_experiments} / ${overview.total_experiments}`}
              helper={overview.organization?.name}
              icon={ShieldCheck}
              tone="cyan"
            />
            <MetricCard
              label="Total Online Requests"
              value={overview.online_requests}
              helper={`Avg latency ${overview.avg_latency_ms} ms`}
              tone="violet"
            />
            <MetricCard
              label="Org Remaining Budget"
              value={`$${overview.remaining_budget.toFixed(2)}`}
              helper={`Spent $${overview.spent_budget.toFixed(4)} / $${overview.total_budget.toFixed(2)}`}
              tone="lime"
            />
            <MetricCard
              label="Avg Quality Score"
              value={`${(overview.avg_quality_score * 100).toFixed(1)}%`}
              helper={`Net reward ${overview.total_reward.toFixed(2)}`}
              tone="amber"
            />
          </div>
        )}

        <section className="glass-panel mt-6 rounded-xl p-5">
          <h2 className="text-base font-black">Experiment Lifecycle Controls</h2>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-[740px] text-left text-xs">
              <thead className="border-b border-white/10 uppercase text-white/50">
                <tr>
                  <th className="px-3 py-2">Experiment</th>
                  <th className="px-3 py-2">Domain / Mode</th>
                  <th className="px-3 py-2">Algorithm</th>
                  <th className="px-3 py-2">Status</th>
                  <th className="px-3 py-2">Obs</th>
                  <th className="px-3 py-2">Controls</th>
                </tr>
              </thead>
              <tbody>
                {experiments.map((exp) => (
                  <tr key={exp.id} className="border-b border-white/5">
                    <td className="px-3 py-2.5 font-bold">{exp.name}</td>
                    <td className="px-3 py-2.5">
                      {exp.domain} · {exp.mode}
                    </td>
                    <td className="px-3 py-2.5 font-mono text-cyan-200">{exp.algorithm}</td>
                    <td className="px-3 py-2.5 font-black uppercase text-limeSignal">{exp.status}</td>
                    <td className="px-3 py-2.5">{exp.observations_count}</td>
                    <td className="px-3 py-2.5 flex gap-1.5">
                      <button
                        type="button"
                        onClick={() => handleAction(exp.id, "resume")}
                        className="inline-flex items-center gap-1 rounded bg-limeSignal/20 px-2 py-1 text-[11px] font-bold text-limeSignal"
                      >
                        <Play className="h-3 w-3" />
                        Resume
                      </button>
                      <button
                        type="button"
                        onClick={() => handleAction(exp.id, "pause")}
                        className="inline-flex items-center gap-1 rounded bg-amberSignal/20 px-2 py-1 text-[11px] font-bold text-amberSignal"
                      >
                        <Pause className="h-3 w-3" />
                        Pause
                      </button>
                      <button
                        type="button"
                        onClick={() => handleAction(exp.id, "stop")}
                        className="inline-flex items-center gap-1 rounded bg-roseEdge/20 px-2 py-1 text-[11px] font-bold text-rose-200"
                      >
                        <Square className="h-3 w-3" />
                        Stop
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="glass-panel mt-6 rounded-xl p-5">
          <h2 className="text-base font-black">Security &amp; Operations Audit Log</h2>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-[680px] text-left text-xs">
              <thead className="border-b border-white/10 uppercase text-white/50">
                <tr>
                  <th className="px-3 py-2">Timestamp</th>
                  <th className="px-3 py-2">Actor</th>
                  <th className="px-3 py-2">Action</th>
                  <th className="px-3 py-2">Resource</th>
                </tr>
              </thead>
              <tbody>
                {auditLogs.map((log) => (
                  <tr key={log.id} className="border-b border-white/5">
                    <td className="px-3 py-2 text-white/55">{new Date(log.timestamp).toLocaleString()}</td>
                    <td className="px-3 py-2 font-bold">{log.actor_email || log.actor_id || "system"}</td>
                    <td className="px-3 py-2 font-mono text-cyanEdge">{log.action}</td>
                    <td className="px-3 py-2 font-mono text-white/70">{log.resource}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
    </>
  );
}

export default function AdminPage() {
  return (
    <AppShell
      eyebrow="Organization Governance & Audit"
      title="Admin Control Plane"
      description="Organization-isolated overview, experiment lifecycle controls, and immutable security audit logs."
    >
      <AuthGate>
        <AdminContent />
      </AuthGate>
    </AppShell>
  );
}
