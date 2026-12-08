"use client";

import { useEffect, useState } from "react";
import { ArrowRight, Cpu, GitBranch, Send, ShieldAlert, Sparkles } from "lucide-react";
import { AppShell } from "@/components/shared/AppShell";
import { AuthGate } from "@/components/shared/AuthGate";
import {
  apiRequest,
  listExperiments,
  listRoutes,
  runLiveInference,
  submitFeedback,
} from "@/lib/api";

const QUERY_PRESETS = [
  {
    id: "easy",
    label: "Easy (~120 ms)",
    prompt: "What is HTTP status code 200?",
    complexity: "0.18",
    domain: "general",
    latencyConstraint: "1200",
    requiresRetrieval: false,
    modalities: [],
    riskLevel: "low",
    confidenceThreshold: "0.70",
    maxEscalations: "1",
  },
  {
    id: "moderate",
    label: "Moderate RAG + Tool (~600 ms)",
    prompt: "According to policy guidelines, calculate (120 * 0.45) + 18 for SLA latency budget.",
    complexity: "0.55",
    domain: "knowledge",
    latencyConstraint: "2500",
    requiresRetrieval: true,
    modalities: [],
    riskLevel: "medium",
    confidenceThreshold: "0.75",
    maxEscalations: "1",
  },
  {
    id: "high_risk",
    label: "High-Risk Vision + Verifier (~2.5 s)",
    prompt: "According to policy guidelines, audit financial chart anomaly and verify safety for spend=100 revenue=300.",
    complexity: "0.88",
    domain: "analysis",
    latencyConstraint: "4000",
    requiresRetrieval: true,
    modalities: ["vision"],
    riskLevel: "high",
    confidenceThreshold: "0.82",
    maxEscalations: "1",
  },
  {
    id: "escalation",
    label: "Auto-Escalation Demo",
    prompt: "Verify anomalous multi-hop routing drift in production telemetry.",
    complexity: "0.22",
    domain: "general",
    latencyConstraint: "3500",
    requiresRetrieval: false,
    modalities: [],
    riskLevel: "low",
    confidenceThreshold: "0.96",
    maxEscalations: "2",
  },
];

function LiveRoutingContent() {
  const [experiments, setExperiments] = useState([]);
  const [experimentId, setExperimentId] = useState("");
  const [routes, setRoutes] = useState([]);
  const [prompt, setPrompt] = useState(
    "According to policy guidelines, calculate (120 * 0.45) + 18 for SLA latency budget."
  );
  const [complexity, setComplexity] = useState("0.55");
  const [requiresRetrieval, setRequiresRetrieval] = useState(true);
  const [domain, setDomain] = useState("knowledge");
  const [latencyConstraint, setLatencyConstraint] = useState("2500");
  const [modalities, setModalities] = useState([]);
  const [riskLevel, setRiskLevel] = useState("medium");
  const [confidenceThreshold, setConfidenceThreshold] = useState("0.75");
  const [maxEscalations, setMaxEscalations] = useState("1");
  const [enableDynamicGraph, setEnableDynamicGraph] = useState(true);
  const [response, setResponse] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    listExperiments()
      .then((res) => {
        const liveExps = (res.items || []).filter((e) => e.mode === "live_online");
        setExperiments(liveExps);
        if (liveExps.length > 0) {
          const aiFirst = liveExps.find((e) => e.domain === "ai_inference") || liveExps[0];
          setExperimentId(aiFirst.id);
        }
      })
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    if (!experimentId) return;
    listRoutes(experimentId)
      .then(setRoutes)
      .catch((err) => setError(err.message));
  }, [experimentId]);

  function applyPreset(preset) {
    const aiExp = experiments.find((e) => e.domain === "ai_inference");
    if (aiExp && aiExp.id !== experimentId) {
      setExperimentId(aiExp.id);
    }
    setPrompt(preset.prompt);
    setComplexity(preset.complexity);
    setDomain(preset.domain);
    setLatencyConstraint(preset.latencyConstraint);
    setRequiresRetrieval(preset.requiresRetrieval);
    setModalities(preset.modalities);
    setRiskLevel(preset.riskLevel);
    setConfidenceThreshold(preset.confidenceThreshold);
    setMaxEscalations(preset.maxEscalations);
  }

  function toggleModality(mod) {
    setModalities((prev) =>
      prev.includes(mod) ? prev.filter((item) => item !== mod) : [...prev, mod]
    );
  }

  async function handleDispatch(e) {
    e.preventDefault();
    if (!experimentId) return;
    setBusy(true);
    setError("");
    try {
      const res = await runLiveInference({
        experiment_id: experimentId,
        prompt,
        context: {
          complexity_estimate: Number(complexity),
          reasoning_difficulty: Number(complexity),
          requires_retrieval: requiresRetrieval,
          domain,
          latency_constraint_ms: Number(latencyConstraint),
        },
        modalities,
        risk_level: riskLevel,
        confidence_threshold: Number(confidenceThreshold),
        max_escalations: Number(maxEscalations),
        enable_dynamic_graph: enableDynamicGraph,
        auto_feedback: true,
      });
      setResponse(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function toggleRouteAvailability(route) {
    const next = route.availability === "available" ? "unavailable" : "available";
    try {
      await apiRequest(`/api/v1/routes/${route.id}/availability?availability=${next}`, {
        method: "PATCH",
      });
      setRoutes(await listRoutes(experimentId));
    } catch (err) {
      setError(err.message);
    }
  }

  async function rateLastResponse(score) {
    if (!response?.request_id) return;
    try {
      const fb = await submitFeedback(response.request_id, {
        event_type: "user_rating",
        quality_score: score,
        source: "user_feedback",
        idempotency_key: `manual-rate-${response.request_id}-${score}`,
      });
      setResponse((prev) => ({
        ...prev,
        online_learning: fb.online_learning,
        feedback_status: `Recorded quality=${score}`,
      }));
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

        <div className="grid gap-6 lg:grid-cols-[1.2fr_0.8fr]">
          <form onSubmit={handleDispatch} className="glass-panel grid gap-4 rounded-xl p-5">
            <div>
              <label className="text-xs font-bold uppercase text-white/60">Active Live Experiment</label>
              <select
                value={experimentId}
                onChange={(e) => setExperimentId(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2.5 text-sm font-bold"
              >
                {experiments.map((exp) => (
                  <option key={exp.id} value={exp.id}>
                    {exp.name} ({exp.algorithm})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <label className="text-xs font-bold uppercase text-white/60">
                  Query Prompt or Ad Campaign Context
                </label>
                <div className="flex flex-wrap gap-1.5">
                  {QUERY_PRESETS.map((preset) => (
                    <button
                      key={preset.id}
                      type="button"
                      onClick={() => applyPreset(preset)}
                      className="inline-flex items-center gap-1 rounded-md border border-cyanEdge/35 bg-cyanEdge/10 px-2 py-1 text-[10px] font-bold text-cyan-100 hover:bg-cyanEdge/20"
                    >
                      <Sparkles className="h-3 w-3 text-cyanEdge" />
                      {preset.label}
                    </button>
                  ))}
                </div>
              </div>
              <textarea
                rows={4}
                required
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-white/15 bg-midnight px-3.5 py-2.5 text-sm outline-none focus:border-cyanEdge"
              />
            </div>

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <label className="text-xs font-bold text-white/60">Complexity (0–1)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  max="1"
                  value={complexity}
                  onChange={(e) => setComplexity(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="text-xs font-bold text-white/60">Domain</label>
                <select
                  value={domain}
                  onChange={(e) => setDomain(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
                >
                  <option value="general">general</option>
                  <option value="knowledge">knowledge</option>
                  <option value="coding">coding</option>
                  <option value="math">math</option>
                  <option value="analysis">analysis</option>
                  <option value="advertising">advertising</option>
                  <option value="ecommerce">ecommerce</option>
                </select>
              </div>
              <div>
                <label className="text-xs font-bold text-white/60">Latency SLA (ms)</label>
                <input
                  type="number"
                  value={latencyConstraint}
                  onChange={(e) => setLatencyConstraint(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
                />
              </div>
              <div className="flex items-end pb-2">
                <label className="flex items-center gap-2 text-xs font-bold text-white/80">
                  <input
                    type="checkbox"
                    checked={requiresRetrieval}
                    onChange={(e) => setRequiresRetrieval(e.target.checked)}
                    className="h-4 w-4 accent-cyanEdge"
                  />
                  Requires RAG
                </label>
              </div>
            </div>

            <div className="grid gap-3 rounded-lg border border-white/10 bg-white/[0.03] p-3 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <label className="text-xs font-bold text-white/60">Risk Level</label>
                <select
                  value={riskLevel}
                  onChange={(e) => setRiskLevel(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
                >
                  <option value="low">low</option>
                  <option value="medium">medium</option>
                  <option value="high">high</option>
                </select>
              </div>
              <div>
                <label className="text-xs font-bold text-white/60">Confidence Threshold</label>
                <input
                  type="number"
                  step="0.01"
                  min="0.1"
                  max="0.99"
                  value={confidenceThreshold}
                  onChange={(e) => setConfidenceThreshold(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="text-xs font-bold text-white/60">Max Escalations</label>
                <input
                  type="number"
                  min="0"
                  max="2"
                  value={maxEscalations}
                  onChange={(e) => setMaxEscalations(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm"
                />
              </div>
              <div className="flex flex-col justify-between gap-2 pt-1">
                <span className="text-xs font-bold text-white/60">Modalities &amp; Graph</span>
                <div className="flex flex-wrap items-center gap-3 text-xs font-bold text-white/80">
                  <label className="flex items-center gap-1.5">
                    <input
                      type="checkbox"
                      checked={modalities.includes("vision")}
                      onChange={() => toggleModality("vision")}
                      className="h-3.5 w-3.5 accent-cyanEdge"
                    />
                    Vision
                  </label>
                  <label className="flex items-center gap-1.5">
                    <input
                      type="checkbox"
                      checked={enableDynamicGraph}
                      onChange={(e) => setEnableDynamicGraph(e.target.checked)}
                      className="h-3.5 w-3.5 accent-limeSignal"
                    />
                    Dynamic Graph
                  </label>
                </div>
              </div>
            </div>

            <button
              type="submit"
              disabled={busy || !experimentId}
              className="inline-flex items-center justify-center gap-2 rounded-lg bg-limeSignal px-4 py-3 text-sm font-black text-midnight hover:bg-white disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              {busy ? "Routing & Executing..." : "Route & Execute Request"}
            </button>
          </form>

          <section className="glass-panel rounded-xl p-5">
            <div className="flex items-center gap-2">
              <Cpu className="h-5 w-5 text-cyanEdge" />
              <h2 className="text-base font-black">Configured Route Registry</h2>
            </div>
            <p className="mt-1 text-xs text-white/55">
              Toggle route availability to test circuit-breaker &amp; budget fallback behavior live.
            </p>
            <div className="mt-4 grid gap-3">
              {routes.map((r) => (
                <div
                  key={r.id}
                  className="flex items-center justify-between gap-3 rounded-lg border border-white/10 bg-white/[0.04] p-3"
                >
                  <div>
                    <p className="text-sm font-black">{r.name}</p>
                    <p className="text-[11px] text-white/55">
                      {r.route_key} · {r.provider}/{r.model} · est $
                      {Number(r.cost_parameters?.estimated_cost ?? 0).toFixed(4)}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => toggleRouteAvailability(r)}
                    className={`rounded-lg px-2.5 py-1 text-[11px] font-black uppercase ${
                      r.availability === "available"
                        ? "border border-limeSignal/40 bg-limeSignal/15 text-limeSignal"
                        : "border border-roseEdge/40 bg-roseEdge/15 text-rose-200"
                    }`}
                  >
                    {r.availability}
                  </button>
                </div>
              ))}
            </div>
          </section>
        </div>

        {response && (
          <section className="glass-panel mt-6 rounded-xl p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="rounded bg-cyanEdge/15 px-2.5 py-0.5 text-xs font-black text-cyanEdge">
                  Selected: {response.selected_route?.name} ({response.selected_route?.route_key})
                </span>
                <span className="ml-2 rounded bg-white/10 px-2.5 py-0.5 text-xs font-bold">
                  {response.execution_mode}
                </span>
              </div>
              <span className="text-xs font-mono text-white/60">
                Req {response.request_id} · Policy v{response.policy_version} · Alloc v{response.allocation_version}
              </span>
            </div>

            <div className="mt-4 rounded-lg border border-white/10 bg-midnight/80 p-4 text-sm leading-6 text-white/90">
              {response.response_text}
            </div>

            <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
              <div className="rounded-lg border border-white/10 bg-white/[0.03] p-3">
                <p className="text-[11px] text-white/50 uppercase">Quality Score</p>
                <p className="mt-1 text-lg font-black text-limeSignal">
                  {(response.telemetry.quality_score * 100).toFixed(1)}%
                </p>
                <p className="text-[10px] text-white/45">{response.telemetry.quality_source}</p>
              </div>
              <div className="rounded-lg border border-white/10 bg-white/[0.03] p-3">
                <p className="text-[11px] text-white/50 uppercase">Latency &amp; Tokens</p>
                <p className="mt-1 text-lg font-black">{response.telemetry.latency_ms.toFixed(0)} ms</p>
                <p className="text-[10px] text-white/45">
                  {response.telemetry.token_usage?.total_tokens ?? 0} tokens
                </p>
              </div>
              <div className="rounded-lg border border-white/10 bg-white/[0.03] p-3">
                <p className="text-[11px] text-white/50 uppercase">Actual Cost</p>
                <p className="mt-1 text-lg font-black text-amberSignal">
                  ${response.telemetry.actual_cost.toFixed(5)}
                </p>
                <p className="text-[10px] text-white/45">
                  Remaining: ${response.remaining_budget?.toFixed(4)}
                </p>
              </div>
              <div className="rounded-lg border border-white/10 bg-white/[0.03] p-3">
                <p className="text-[11px] text-white/50 uppercase">Net Reward</p>
                <p className="mt-1 text-lg font-black text-cyanEdge">
                  {response.reward.total_reward.toFixed(4)}
                </p>
                <p className="text-[10px] text-white/45">
                  Gate: {response.reward.quality_gate_passed ? "PASSED" : "BLOCKED"}
                </p>
              </div>
              <div className="rounded-lg border border-white/10 bg-white/[0.03] p-3">
                <p className="text-[11px] text-white/50 uppercase">Override User Feedback</p>
                <div className="mt-2 flex gap-2">
                  <button
                    type="button"
                    onClick={() => rateLastResponse(0.95)}
                    className="rounded bg-limeSignal/20 px-2.5 py-1 text-xs font-bold text-limeSignal"
                  >
                    Approve (0.95)
                  </button>
                  <button
                    type="button"
                    onClick={() => rateLastResponse(0.2)}
                    className="rounded bg-roseEdge/20 px-2.5 py-1 text-xs font-bold text-rose-200"
                  >
                    Reject (0.20)
                  </button>
                </div>
                {response.feedback_status && (
                  <p className="mt-1 text-[10px] text-cyanEdge">{response.feedback_status}</p>
                )}
              </div>
            </div>

            {response.selection_reason?.fallback_used && (
              <div className="mt-3 flex items-center gap-2 rounded-lg border border-amberSignal/40 bg-amberSignal/10 px-3 py-2 text-xs font-bold text-amberSignal">
                <ShieldAlert className="h-4 w-4" />
                Budget/Availability fallback activated: {response.selection_reason.budget_reason}
              </div>
            )}

            {response.graph_execution && (
              <div className="mt-5 rounded-xl border border-cyanEdge/25 bg-cyanEdge/[0.04] p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <GitBranch className="h-4 w-4 text-cyanEdge" />
                    <h3 className="text-sm font-black">
                      Self-Optimizing Computational Graph &amp; Confidence Check
                    </h3>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 text-[11px] font-black">
                    <span className="rounded bg-cyanEdge/20 px-2 py-0.5 uppercase text-cyanEdge">
                      Tier: {response.graph_execution.assessment?.tier}
                    </span>
                    <span className="rounded bg-limeSignal/15 px-2 py-0.5 text-limeSignal">
                      Confidence: {(response.graph_execution.confidence_score * 100).toFixed(1)}% /{" "}
                      {(response.graph_execution.confidence_threshold * 100).toFixed(0)}%
                    </span>
                    <span className="rounded bg-amberSignal/15 px-2 py-0.5 text-amberSignal">
                      Escalations: {response.graph_execution.escalations_count}
                    </span>
                    <span className="rounded bg-white/10 px-2 py-0.5 text-white/80">
                      {response.graph_execution.termination_reason}
                    </span>
                  </div>
                </div>

                <div className="mt-3 flex flex-wrap items-center gap-1.5 text-xs">
                  {(response.graph_execution.plan?.nodes || []).map((node, idx, arr) => (
                    <div key={node.node_id} className="flex items-center gap-1.5">
                      <span className="rounded-md border border-white/15 bg-midnight px-2.5 py-1 font-bold text-white/90">
                        {node.label}
                      </span>
                      {idx < arr.length - 1 && <ArrowRight className="h-3.5 w-3.5 text-cyanEdge" />}
                    </div>
                  ))}
                </div>

                {response.graph_execution.assessment?.reasons?.length > 0 && (
                  <p className="mt-2 text-[11px] text-white/60">
                    Planner signals: {response.graph_execution.assessment.reasons.join(" · ")} | Budget cap: $
                    {response.graph_execution.assessment.allocated_budget_usd?.toFixed(4)}
                  </p>
                )}

                <div className="mt-3 grid gap-2 sm:grid-cols-4 lg:grid-cols-7">
                  {[
                    { key: "complexity_estimator", label: "1. Complexity Est.", active: true },
                    { key: "vision_audio", label: "2. Visual Processing", active: Boolean(response.graph_execution.assessment?.needs_vision) },
                    { key: "rag_retriever", label: "3. TF-IDF RAG", active: Boolean(response.graph_execution.assessment?.needs_retrieval) },
                    { key: "external_tool", label: "4. AST / ROI Tool", active: Boolean(response.graph_execution.assessment?.needs_tool) },
                    { key: "model", label: `5. Model (${response.graph_execution.plan?.primary_model_tier || "small"})`, active: true },
                    { key: "verifier", label: "6. Verifier", active: Boolean(response.graph_execution.assessment?.needs_verification || (response.graph_execution.execution_trace || []).some((t) => String(t.component).includes("Verifier"))) },
                    { key: "escalation", label: response.graph_execution.escalations_count > 0 ? `7. Escalated (${response.graph_execution.escalations_count}×)` : "7. Early Stop", active: true, escalated: response.graph_execution.escalations_count > 0 },
                  ].map((stage) => (
                    <div
                      key={stage.key}
                      className={`rounded-lg border px-2.5 py-2 text-[11px] ${
                        stage.escalated
                          ? "border-amberSignal/50 bg-amberSignal/15 text-amberSignal"
                          : stage.active
                            ? "border-limeSignal/40 bg-limeSignal/10 text-white"
                            : "border-white/10 bg-white/[0.02] text-white/35"
                      }`}
                    >
                      <p className="font-black">{stage.label}</p>
                      <p className="mt-0.5 text-[10px] font-bold uppercase">
                        {stage.escalated ? "ESCALATED" : stage.active ? "ACTIVE" : "BYPASSED"}
                      </p>
                    </div>
                  ))}
                </div>

                <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                  {(response.graph_execution.execution_trace || []).map((step, i) => (
                    <div
                      key={`${step.node_id}-${step.hop}-${i}`}
                      className="rounded-lg border border-white/10 bg-midnight/75 p-2.5 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-black text-cyanEdge">
                          Hop {step.hop}: {step.component}
                        </span>
                        <span
                          className={`rounded px-1.5 py-0.5 text-[10px] font-black uppercase ${
                            step.status === "escalated" || step.status === "flagged"
                              ? "bg-amberSignal/20 text-amberSignal"
                              : step.status === "terminated_early" || step.status === "verified_and_stopped" || step.status === "completed"
                                ? "bg-limeSignal/15 text-limeSignal"
                                : "bg-white/10 text-white/70"
                          }`}
                        >
                          {step.status}
                        </span>
                      </div>
                      <p className="mt-1 text-[11px] text-white/80">{step.output}</p>
                      <p className="mt-1 font-mono text-[10px] text-white/50">
                        {step.latency_ms} ms · ${Number(step.cost_usd || 0).toFixed(5)}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </section>
        )}
    </>
  );
}

export default function LiveRoutingPage() {
  return (
    <AppShell
      eyebrow="Live Online Inference & Ad Router"
      title="Dispatch Request & Inspect Bandit Policy"
      description="Route requests dynamically across Routes A–D or Live Ad Creatives, inspect multi-objective reward breakdowns, and manage route availability."
    >
      <AuthGate>
        <LiveRoutingContent />
      </AuthGate>
    </AppShell>
  );
}
