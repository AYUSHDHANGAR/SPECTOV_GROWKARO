"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  Award,
  BarChart3,
  CheckCircle2,
  Crown,
  Download,
  Eye,
  FileSpreadsheet,
  FileText,
  ImagePlus,
  MousePointerClick,
  Play,
  RefreshCw,
  Rocket,
  SkipForward,
  Sparkles,
  Square,
  Trash2,
  TrendingUp,
  Upload,
  Zap,
} from "lucide-react";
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
import { AppShell } from "@/components/shared/AppShell";
import { AuthGate } from "@/components/shared/AuthGate";
import {
  createSampleAdShowcase,
  downloadExperimentDocx,
  downloadExperimentPdf,
  downloadExperimentTsv,
  getAutoStreamStatus,
  getExperimentAnalytics,
  listExperiments,
  optimizeAllocation,
  resolveAssetUrl,
  runCtrSweep,
  runLiveInference,
  simulateLiveVisitors,
  startAutoStream,
  stopAutoStream,
  submitFeedback,
  updateExperimentConfig,
  uploadAdShowcaseCreatives,
} from "@/lib/api";
import { subscribeExperimentLiveUpdates } from "@/lib/realtime";

const VISITOR_SEGMENTS = [
  { label: "High-Intent Shopper", domain: "ecommerce", intent: 0.85 },
  { label: "Mobile Social Scroller", domain: "social_feed", intent: 0.55 },
  { label: "Comparison Reader", domain: "research", intent: 0.65 },
  { label: "Repeat Site Visitor", domain: "retargeting", intent: 0.78 },
];

const DEFAULT_CTAS = [
  "Claim 50% Off",
  "Shop Now",
  "Start Free Trial",
  "Explore Offer",
  "Book Instant Demo",
  "Unlock Pro",
];

function LiveAdFeedContent() {
  const fileInputRef = useRef(null);
  const [experiments, setExperiments] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [analytics, setAnalytics] = useState(null);
  const [streamStatus, setStreamStatus] = useState({ running: false });
  const [servedAd, setServedAd] = useState(null);
  const [feedbackDoneForReq, setFeedbackDoneForReq] = useState({});
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [busyAction, setBusyAction] = useState("");

  // Multi-image uploader state (5-10 user images)
  const [campaignName, setCampaignName] = useState("GrowKaro Live Ad Image Showcase");
  const [algorithm, setAlgorithm] = useState("thompson_sampling");
  const [totalBudget, setTotalBudget] = useState("500");
  const [draftImages, setDraftImages] = useState([]);
  const [showUploader, setShowUploader] = useState(true);
  const [burstProgress, setBurstProgress] = useState(null);

  const loadExperiments = useCallback(async (preferId = "") => {
    const res = await listExperiments();
    const items = (res.items || []).filter((e) => e.domain === "live_ads");
    setExperiments(items);
    if (preferId) {
      setSelectedId(preferId);
      return;
    }
    if (items.length > 0 && !items.some((e) => e.id === selectedId)) {
      const showcase = items.find((e) => e.configuration?.showcase) || items[0];
      setSelectedId(showcase.id);
    }
  }, [selectedId]);

  const refreshAnalytics = useCallback(async () => {
    if (!selectedId) return;
    try {
      const [data, st] = await Promise.all([
        getExperimentAnalytics(selectedId),
        getAutoStreamStatus(selectedId),
      ]);
      setAnalytics(data);
      setStreamStatus(st);
    } catch (err) {
      setError(err.message);
    }
  }, [selectedId]);

  useEffect(() => {
    loadExperiments().catch((err) => setError(err.message));
  }, [loadExperiments]);

  useEffect(() => {
    if (!selectedId) return undefined;
    refreshAnalytics();
    return subscribeExperimentLiveUpdates(selectedId, refreshAnalytics, 2500);
  }, [selectedId, refreshAnalytics]);

  // Clean up object URLs only when drafts reset or unmount
  const clearDrafts = () => {
    draftImages.forEach((d) => {
      if (d.previewUrl) URL.revokeObjectURL(d.previewUrl);
    });
    setDraftImages([]);
  };

  function handleFilesSelected(fileList) {
    const picked = Array.from(fileList || []).filter((f) => f.type.startsWith("image/") || /\.(png|jpe?g|webp|gif|svg)$/i.test(f.name));
    if (!picked.length) return;
    const merged = [
      ...draftImages,
      ...picked.map((file, idx) => {
        const num = draftImages.length + idx + 1;
        const cleanName = file.name.replace(/\.[^/.]+$/, "").replace(/[_-]+/g, " ").trim();
        return {
          id: `${Date.now()}-${num}-${Math.random().toString(36).slice(2, 7)}`,
          file,
          previewUrl: URL.createObjectURL(file),
          headline: cleanName || `Ad Creative #${num}`,
          cta: DEFAULT_CTAS[(num - 1) % DEFAULT_CTAS.length],
          channel: `GrowKaro Slot #${num}`,
          cpc_usd: "0.015",
          expected_ctr: (0.04 + ((num % 4) * 0.015)).toFixed(3),
        };
      }),
    ].slice(0, 12);
    setDraftImages(merged);
    setError("");
  }

  function updateDraftField(id, field, value) {
    setDraftImages((prev) =>
      prev.map((item) => (item.id === id ? { ...item, [field]: value } : item))
    );
  }

  function removeDraft(id) {
    setDraftImages((prev) => {
      const removed = prev.find((i) => i.id === id);
      if (removed?.previewUrl) URL.revokeObjectURL(removed.previewUrl);
      return prev.filter((i) => i.id !== id);
    });
  }

  async function serveNextImpression(expId = selectedId, quiet = false) {
    if (!expId) return null;
    const seg = VISITOR_SEGMENTS[Math.floor(Math.random() * VISITOR_SEGMENTS.length)];
    const res = await runLiveInference({
      experiment_id: expId,
      prompt: `Serve optimal creative on GrowKaro feed for ${seg.label}`,
      context: {
        domain: seg.domain,
        complexity_estimate: seg.intent,
        audience_segment: seg.label,
      },
      auto_feedback: false,
      enable_dynamic_graph: false,
    });
    if (!quiet) {
      setServedAd(res);
    }
    return res;
  }

  async function handleUploadAndLaunch(e) {
    e.preventDefault();
    if (draftImages.length === 0) {
      setError("Select 5–10 ad images first, or click 'Load 6 Ready-Made Ad Banners'.");
      return;
    }
    setError("");
    setNotice("");
    setBusyAction("upload");
    try {
      const result = await uploadAdShowcaseCreatives({
        files: draftImages.map((d) => d.file),
        metadata: draftImages.map((d) => ({
          headline: d.headline,
          cta: d.cta,
          channel: d.channel,
          cpc_usd: Number(d.cpc_usd) || 0.015,
          expected_ctr: Number(d.expected_ctr) || 0.05,
        })),
        campaignName,
        algorithm,
        totalBudget: Number(totalBudget) || 500,
        replaceExisting: true,
      });
      const newExpId = result.experiment.id;
      clearDrafts();
      setShowUploader(false);
      await loadExperiments(newExpId);
      const firstServed = await serveNextImpression(newExpId);
      setServedAd(firstServed);
      setNotice(
        `Posted ${result.uploaded_count} ad images to GrowKaro Live Site (${result.experiment.name}). Bandit initialized with uniform budget share — click Serve Next Visitor or Click Ad to optimize live CTR!`
      );
      await refreshAnalytics();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyAction("");
    }
  }

  async function handleLoadSampleCreatives() {
    setError("");
    setNotice("");
    setBusyAction("sample");
    try {
      const result = await createSampleAdShowcase({
        campaignName,
        algorithm,
        totalBudget: Number(totalBudget) || 500,
        count: 6,
      });
      const newExpId = result.experiment.id;
      setShowUploader(false);
      await loadExperiments(newExpId);
      const firstServed = await serveNextImpression(newExpId);
      setServedAd(firstServed);
      setNotice(
        `Loaded ${result.uploaded_count} sample banner creatives into GrowKaro Live Ad Feed. Click ads manually or run the 25-visitor simulator to watch top-CTR creatives win budget automatically.`
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyAction("");
    }
  }

  async function handleVisitorFeedback(clicked) {
    if (!servedAd?.request_id || feedbackDoneForReq[servedAd.request_id]) return;
    setError("");
    setBusyAction(clicked ? "click" : "skip");
    try {
      await submitFeedback(servedAd.request_id, {
        clicked,
        converted: clicked,
        event_type: clicked ? "ad_click" : "user_rating",
        source: "growkaro_live_site_visitor",
        idempotency_key: `site-${servedAd.request_id}`,
        quality_score: clicked ? 0.96 : 0.16,
        metadata: {
          clicked,
          converted: clicked,
          route_key: servedAd.selected_route?.route_key,
        },
      });
      setFeedbackDoneForReq((prev) => ({ ...prev, [servedAd.request_id]: clicked ? "clicked" : "skipped" }));
      setNotice(
        clicked
          ? `Recorded CLICK + Conversion on "${servedAd.selected_route?.name}". Posterior alpha updated & Live CTR recalculated!`
          : `Recorded impression skip on "${servedAd.selected_route?.name}". Posterior beta updated cleanly.`
      );
      await refreshAnalytics();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyAction("");
    }
  }

  async function handleServeClick() {
    if (!selectedId) return;
    setError("");
    setBusyAction("serve");
    try {
      const nextAd = await serveNextImpression(selectedId);
      setServedAd(nextAd);
      await refreshAnalytics();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyAction("");
    }
  }

  async function handleRunVisitorBurst(visitors = 25) {
    if (!selectedId) return;
    setError("");
    setNotice("");
    setBusyAction("burst");
    setBurstProgress({ done: visitors, total: visitors, clicks: 0 });
    try {
      const sim = await simulateLiveVisitors(selectedId, visitors);
      if (sim.last_served) {
        setServedAd(sim.last_served);
      }
      await refreshAnalytics();
      const sweep = sim.sweep;
      setNotice(
        sweep
          ? `Simulated ${sim.simulated_visitors} live visitors (${sim.clicks} clicks, ${sim.simulated_ctr_pct}% batch CTR). Leader '${sweep.winning_route_key}' at ${sweep.winning_ctr_pct}% CTR (+${sweep.ctr_lift_pct}% vs baseline).`
          : `Simulated ${sim.simulated_visitors} live visitors (${sim.clicks} clicks).`
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyAction("");
      setBurstProgress(null);
    }
  }

  async function handleSwitchLiveAlgorithm(nextAlgo) {
    if (!selectedId) return;
    setError("");
    setBusyAction("algo");
    try {
      await updateExperimentConfig(selectedId, { algorithm: nextAlgo });
      setAlgorithm(nextAlgo);
      await loadExperiments(selectedId);
      await refreshAnalytics();
      setNotice(`Live optimization engine switched to ${nextAlgo}. Budget controller & bandit posteriors synced cleanly.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyAction("");
    }
  }

  async function handlePromoteTop3() {
    if (!selectedId || activeCreatives.length < 3) return;
    setError("");
    setBusyAction("promote3");
    try {
      const ranked = [...activeCreatives].sort(
        (a, b) =>
          (Number(b.live_ctr_pct || 0) - Number(a.live_ctr_pct || 0)) ||
          (Number(b.clicks || 0) - Number(a.clicks || 0))
      );
      const top3 = ranked.slice(0, 3);
      const rest = ranked.slice(3);
      const restShareEach = rest.length > 0 ? Number((15 / rest.length).toFixed(2)) : 0;
      const topShares = rest.length > 0 ? [40, 27, 18] : [45, 32, 23];

      const allocMap = {};
      top3.forEach((c, idx) => {
        allocMap[c.route_key] = topShares[idx];
      });
      let sum = topShares.reduce((a, b) => a + b, 0);
      rest.forEach((c, idx) => {
        const val = idx === rest.length - 1 ? Number((100 - sum).toFixed(2)) : restShareEach;
        allocMap[c.route_key] = val;
        sum += val;
      });

      const res = await optimizeAllocation(selectedId, {
        manual_allocations: allocMap,
        reason: `Promoted Top 3 Ads (${top3.map((x) => x.route_key).join(", ")}) with 85% focused budget.`,
      });
      await refreshAnalytics();
      setNotice(`Promoted Top 3 winning creatives (Alloc v${res.allocation_version}): 85% budget focused across top performers.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyAction("");
    }
  }

  async function handleExport(fmt) {
    if (!selectedId) return;
    setError("");
    try {
      if (fmt === "pdf") await downloadExperimentPdf(selectedId);
      else if (fmt === "docx") await downloadExperimentDocx(selectedId);
      else await downloadExperimentTsv(selectedId);
      setNotice(`Exported ${fmt.toUpperCase()} live performance report (${totalImpressions} impressions).`);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleToggleStream() {
    if (!selectedId) return;
    setError("");
    try {
      if (streamStatus.running) {
        await stopAutoStream(selectedId);
        setNotice("Live continuous traffic stream stopped.");
      } else {
        await startAutoStream(selectedId, 1.2, 60);
        setNotice("Started autonomous Auto-Stream traffic + periodic CTR budget sweep (every 5 steps).");
      }
      await refreshAnalytics();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleSweepNow() {
    if (!selectedId) return;
    setError("");
    setBusyAction("sweep");
    try {
      const sweep = await runCtrSweep(selectedId);
      await refreshAnalytics();
      setNotice(
        `Reallocated campaign budget to v${sweep.allocation_version}: leader '${sweep.winning_route_key}' (${sweep.winning_ctr_pct}% CTR).`
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyAction("");
    }
  }

  const activeCreatives = (analytics?.routes || [])
    .filter((r) => r.availability !== "unavailable")
    .sort(
      (a, b) =>
        (Number(b.live_ctr_pct || 0) - Number(a.live_ctr_pct || 0)) ||
        (Number(b.allocation_pct || 0) - Number(a.allocation_pct || 0))
    );

  const budgetTotal = Number(analytics?.budget?.total_budget || Number(totalBudget) || 500);
  const budgetSpentTotal = Number(analytics?.budget?.spent_amount || 0);
  const budgetUtilPct = Number(analytics?.budget?.utilization_pct || 0);
  const routeSpendMap = analytics?.budget?.route_spend || {};
  const totalImpressions = Number(analytics?.summary?.total_requests || 0);
  const totalClicks = activeCreatives.reduce((acc, r) => acc + Number(r.clicks || 0), 0);
  const overallCtrPct = totalImpressions ? ((totalClicks / totalImpressions) * 100).toFixed(2) : "0.00";
  const topCreative = activeCreatives[0] || null;
  const top3Creatives = activeCreatives.slice(0, 3);
  const warmupTarget = Number(analytics?.experiment?.configuration?.warmup_ab_rounds || 15);
  const currentObs = Number(analytics?.experiment?.observations_count || totalImpressions);
  const inAbWarmup = warmupTarget > 0 && currentObs < warmupTarget;
  const activeAlgo = analytics?.experiment?.algorithm || algorithm;
  const chartData = activeCreatives.map((r, i) => ({
    name: (r.configuration?.headline || r.name || `Ad ${i + 1}`).slice(0, 16),
    "Live CTR (%)": Number(r.live_ctr_pct || 0),
    "Budget Share (%)": Number(r.allocation_pct || 0),
  }));

  const servedCfg = servedAd?.selected_route?.configuration || {};
  const servedImageUrl = resolveAssetUrl(servedCfg.image_url);
  const alreadyVoted = servedAd?.request_id ? feedbackDoneForReq[servedAd.request_id] : null;

  return (
    <AppShell
      eyebrow="Live Website Ad Demonstration · Multi-Image Bandit Engine"
      title="GrowKaro Live Ad Showcase & CTR Optimizer"
      description="Upload 5–10 ad images, publish them into a live GrowKaro publisher ad slot, click or simulate real visitors, and watch Thompson Sampling / UCB shift campaign budget to winners in real time."
      badge={
        <span className="inline-flex items-center gap-1.5 rounded-full border border-limeSignal/40 bg-limeSignal/10 px-3 py-1 text-xs font-black text-limeSignal">
          <Sparkles className="h-3.5 w-3.5" />
          Live Multi-Arm Creative Routing
        </span>
      }
    >
      {/* Top Toolbar */}
      <div className="glass-panel mb-6 flex flex-wrap items-center justify-between gap-4 rounded-xl p-4">
        <div className="flex flex-wrap items-center gap-3">
          <select
            value={selectedId}
            onChange={(e) => {
              setSelectedId(e.target.value);
              setServedAd(null);
            }}
            className="rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm font-bold text-white"
          >
            {experiments.map((exp) => (
              <option key={exp.id} value={exp.id}>
                {exp.name} ({exp.algorithm})
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={() => setShowUploader((v) => !v)}
            className="inline-flex items-center gap-2 rounded-lg border border-cyanEdge/40 bg-cyanEdge/10 px-3.5 py-2 text-xs font-black text-cyanEdge hover:bg-cyanEdge/20"
          >
            <ImagePlus className="h-4 w-4" />
            {showUploader ? "Hide 5–10 Image Uploader" : "Upload 5–10 New Ad Images"}
          </button>

          <button
            type="button"
            onClick={handleLoadSampleCreatives}
            disabled={busyAction === "sample"}
            className="inline-flex items-center gap-2 rounded-lg bg-limeSignal px-3.5 py-2 text-xs font-black text-midnight hover:bg-white disabled:opacity-50"
          >
            <Rocket className="h-4 w-4" />
            {busyAction === "sample" ? "Generating 6 Banners..." : "Load 6 Ready-Made Ad Banners"}
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Live Optimization Model"
            value={activeAlgo}
            disabled={!selectedId || busyAction === "algo"}
            onChange={(e) => handleSwitchLiveAlgorithm(e.target.value)}
            className="rounded-lg border border-cyanEdge/35 bg-midnight px-3 py-2 text-xs font-black text-cyanEdge"
          >
            <option value="thompson_sampling">Engine: Thompson Sampling (RL)</option>
            <option value="ucb">Engine: UCB1 (RL)</option>
            <option value="contextual_thompson_sampling">Engine: Contextual Thompson</option>
            <option value="linucb">Engine: LinUCB</option>
            <option value="epsilon_greedy">Engine: Epsilon-Greedy (RL)</option>
            <option value="softmax">Engine: Softmax (RL)</option>
          </select>

          <button
            type="button"
            onClick={() => handleRunVisitorBurst(25)}
            disabled={!selectedId || Boolean(busyAction)}
            className="inline-flex items-center gap-2 rounded-lg border border-amber-400/40 bg-amber-400/15 px-3 py-2 text-xs font-black text-amber-200 hover:bg-amber-400/25 disabled:opacity-50"
          >
            <Zap className="h-4 w-4" />
            {burstProgress
              ? `Simulating ${burstProgress.done}/${burstProgress.total} (${burstProgress.clicks} clicks)`
              : "Simulate 25 Visitors"}
          </button>

          <button
            type="button"
            onClick={() => handleRunVisitorBurst(100)}
            disabled={!selectedId || Boolean(busyAction)}
            className="inline-flex items-center gap-2 rounded-lg border border-limeSignal/45 bg-limeSignal/15 px-3 py-2 text-xs font-black text-limeSignal hover:bg-limeSignal/25 disabled:opacity-50"
          >
            <TrendingUp className="h-4 w-4" />
            Simulate 100 Visitors
          </button>

          <button
            type="button"
            onClick={handleToggleStream}
            disabled={!selectedId}
            className={`inline-flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-black ${
              streamStatus.running
                ? "border border-roseEdge/50 bg-roseEdge/20 text-rose-100"
                : "border border-white/15 bg-white/[0.06] text-white hover:border-limeSignal/50"
            }`}
          >
            {streamStatus.running ? <Square className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
            {streamStatus.running ? "Stop Stream" : "Auto-Stream"}
          </button>

          <button
            type="button"
            onClick={handleSweepNow}
            disabled={!selectedId || busyAction === "sweep"}
            className="inline-flex items-center gap-2 rounded-lg border border-white/15 bg-white/[0.06] px-3 py-2 text-xs font-black text-white hover:border-cyanEdge/50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${busyAction === "sweep" ? "animate-spin" : ""}`} />
            Rebalance
          </button>

          <div className="flex items-center gap-1 rounded-lg border border-white/15 bg-white/[0.04] px-2 py-1">
            <span className="px-1 text-[10px] font-black uppercase text-white/50">Export:</span>
            <button
              type="button"
              onClick={() => handleExport("pdf")}
              disabled={!selectedId}
              className="inline-flex items-center gap-1 rounded px-2 py-1 text-[11px] font-black text-cyanEdge hover:bg-white/10"
            >
              <Download className="h-3 w-3" /> PDF
            </button>
            <button
              type="button"
              onClick={() => handleExport("docx")}
              disabled={!selectedId}
              className="inline-flex items-center gap-1 rounded px-2 py-1 text-[11px] font-black text-limeSignal hover:bg-white/10"
            >
              <FileText className="h-3 w-3" /> Word
            </button>
            <button
              type="button"
              onClick={() => handleExport("tsv")}
              disabled={!selectedId}
              className="inline-flex items-center gap-1 rounded px-2 py-1 text-[11px] font-black text-amber-200 hover:bg-white/10"
            >
              <FileSpreadsheet className="h-3 w-3" /> TSV
            </button>
          </div>
        </div>
      </div>

      {/* Phase Lifecycle Progress Banner: Initial A/B Testing -> Selected RL Optimization -> 100+ */}
      {selectedId && (
        <div className="glass-panel mb-5 rounded-xl border border-white/10 p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2.5">
              <span
                className={`rounded-full px-3 py-1 text-xs font-black ${
                  inAbWarmup
                    ? "border border-amber-400/40 bg-amber-400/15 text-amber-200"
                    : "border border-limeSignal/40 bg-limeSignal/15 text-limeSignal"
                }`}
              >
                {inAbWarmup
                  ? `Phase 1: Initial A/B Testing (Equal Split · ${currentObs}/${warmupTarget})`
                  : `Phase 2: Live RL Optimization (${activeAlgo} active)`}
              </span>
              <span className="text-xs text-white/65">
                {inAbWarmup
                  ? `All ${activeCreatives.length} posted creatives receive equal A/B exploration before ${activeAlgo} concentrates budget.`
                  : `${currentObs} total feedback observations recorded · Budget dynamically concentrated around top performers (${budgetUtilPct.toFixed(2)}% utilized).`}
              </span>
            </div>
            <span className="font-mono text-xs font-bold text-cyanEdge">
              Impressions {totalImpressions} / 100+ goal · Spent ${budgetSpentTotal.toFixed(4)} / ${budgetTotal.toFixed(2)}
            </span>
          </div>
          <div className="mt-2.5 h-2 w-full overflow-hidden rounded-full bg-white/10">
            <div
              className="h-full rounded-full bg-gradient-to-r from-amber-400 via-cyanEdge to-limeSignal transition-all duration-500"
              style={{ width: `${Math.min(100, Math.max(3, totalImpressions))}%` }}
            />
          </div>
        </div>
      )}

      {error && (
        <div className="mb-5 rounded-xl border border-roseEdge/50 bg-roseEdge/15 p-3 text-sm font-semibold text-rose-100">
          {error}
        </div>
      )}
      {notice && (
        <div className="mb-5 flex items-center gap-2 rounded-xl border border-limeSignal/40 bg-limeSignal/10 p-3 text-sm font-semibold text-limeSignal">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* KPI Strip */}
      <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="glass-panel rounded-xl p-4">
          <p className="text-[11px] font-black uppercase text-white/50">Active Ad Images</p>
          <p className="mt-1 text-3xl font-black text-white">{activeCreatives.length}</p>
          <p className="mt-1 text-xs text-cyanEdge">
            Policy v{analytics?.experiment?.policy_version || 1} · Alloc v{analytics?.experiment?.allocation_version || 1}
          </p>
        </div>
        <div className="glass-panel rounded-xl p-4">
          <p className="text-[11px] font-black uppercase text-white/50">Live Impressions / Clicks</p>
          <p className="mt-1 text-3xl font-black text-limeSignal">
            {totalImpressions} <span className="text-lg text-white/60">/ {totalClicks}</span>
          </p>
          <p className="mt-1 text-xs text-white/55">Overall Campaign CTR: {overallCtrPct}%</p>
        </div>
        <div className="glass-panel rounded-xl p-4">
          <p className="text-[11px] font-black uppercase text-white/50">Current Leading Banner</p>
          <p className="mt-1 truncate text-lg font-black text-white">
            {topCreative?.configuration?.headline || topCreative?.name || "Awaiting traffic"}
          </p>
          <p className="mt-1 text-xs text-limeSignal">
            {topCreative ? `${topCreative.allocation_pct?.toFixed(1)}% budget · ${topCreative.live_ctr_pct?.toFixed(1)}% CTR` : "Serve or simulate visitors"}
          </p>
        </div>
        <div className="glass-panel rounded-xl p-4">
          <p className="text-[11px] font-black uppercase text-white/50">Campaign Remaining Budget</p>
          <p className="mt-1 text-3xl font-black text-cyanEdge">
            ${Number(analytics?.budget?.remaining_amount ?? budgetTotal).toFixed(2)}
          </p>
          <p className="mt-1 text-xs text-white/55">Total Cap: ${budgetTotal.toFixed(2)}</p>
        </div>
      </div>

      {/* Step 1 Panel: Upload 5-10 Ad Images */}
      {showUploader && (
        <section className="glass-panel mb-6 rounded-2xl border border-cyanEdge/30 p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs font-black uppercase text-cyanEdge">
                Step 1 · Upload 5–10 Ad Creative Images
              </p>
              <h2 className="mt-1 text-xl font-black text-white">
                Post Your Product Banners to GrowKaro Live Feed
              </h2>
            </div>
            <span
              className={`rounded-full px-3 py-1 text-xs font-black ${
                draftImages.length >= 5 && draftImages.length <= 10
                  ? "border border-limeSignal/40 bg-limeSignal/15 text-limeSignal"
                  : "border border-white/15 bg-white/10 text-white/75"
              }`}
            >
              {draftImages.length} / 5–10 images selected
            </span>
          </div>

          <form onSubmit={handleUploadAndLaunch} className="mt-4 grid gap-4">
            <div className="grid gap-3 md:grid-cols-4">
              <div className="md:col-span-2">
                <label className="text-[11px] font-bold uppercase text-white/55">Campaign Name</label>
                <input
                  value={campaignName}
                  onChange={(e) => setCampaignName(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm text-white"
                  required
                />
              </div>
              <div>
                <label className="text-[11px] font-bold uppercase text-white/55">Bandit Engine</label>
                <select
                  value={algorithm}
                  onChange={(e) => setAlgorithm(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm text-white"
                >
                  <option value="thompson_sampling">Thompson Sampling (RL)</option>
                  <option value="contextual_thompson_sampling">Contextual Thompson (RL)</option>
                  <option value="ucb">UCB1 (Upper Confidence)</option>
                  <option value="linucb">LinUCB</option>
                  <option value="epsilon_greedy">Epsilon-Greedy</option>
                  <option value="softmax">Softmax</option>
                </select>
              </div>
              <div>
                <label className="text-[11px] font-bold uppercase text-white/55">Total Budget ($)</label>
                <input
                  type="number"
                  min="10"
                  step="10"
                  value={totalBudget}
                  onChange={(e) => setTotalBudget(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-midnight px-3 py-2 text-sm text-white"
                />
              </div>
            </div>

            {/* Dropzone */}
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                handleFilesSelected(e.dataTransfer.files);
              }}
              onClick={() => fileInputRef.current?.click()}
              className="cursor-pointer rounded-xl border-2 border-dashed border-cyanEdge/40 bg-midnight/60 p-6 text-center transition hover:border-limeSignal/70 hover:bg-white/[0.04]"
            >
              <Upload className="mx-auto h-8 w-8 text-cyanEdge" />
              <p className="mt-2 text-sm font-black text-white">
                Click or Drag &amp; Drop 5–10 Ad Images Here (.png, .jpg, .webp, .svg)
              </p>
              <p className="mt-1 text-xs text-white/55">
                Each uploaded banner becomes a live arm in Thompson Sampling / UCB with dynamic budget share tracking.
              </p>
              <input
                ref={fileInputRef}
                type="file"
                multiple
                accept="image/*"
                onChange={(e) => handleFilesSelected(e.target.files)}
                className="hidden"
              />
            </div>

            {draftImages.length > 0 && (
              <>
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {draftImages.map((item, idx) => (
                    <div
                      key={item.id}
                      className="rounded-xl border border-white/12 bg-white/[0.04] p-3"
                    >
                      <div className="relative mb-3 aspect-[16/9] overflow-hidden rounded-lg border border-white/10 bg-midnight">
                        <img
                          src={item.previewUrl}
                          alt={item.headline}
                          className="h-full w-full object-cover"
                        />
                        <span className="absolute left-2 top-2 rounded bg-midnight/85 px-2 py-0.5 text-[10px] font-black text-cyanEdge">
                          Ad #{idx + 1}
                        </span>
                        <button
                          type="button"
                          onClick={() => removeDraft(item.id)}
                          aria-label="Remove image"
                          className="absolute right-2 top-2 rounded bg-roseEdge/85 p-1 text-white hover:bg-roseEdge"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                      <input
                        value={item.headline}
                        onChange={(e) => updateDraftField(item.id, "headline", e.target.value)}
                        placeholder="Banner Headline"
                        className="mb-2 w-full rounded border border-white/12 bg-midnight px-2.5 py-1.5 text-xs font-bold text-white"
                      />
                      <div className="grid grid-cols-2 gap-2">
                        <input
                          value={item.cta}
                          onChange={(e) => updateDraftField(item.id, "cta", e.target.value)}
                          placeholder="CTA Text"
                          className="rounded border border-white/12 bg-midnight px-2 py-1 text-[11px] text-white"
                        />
                        <input
                          type="number"
                          step="any"
                          min="0.001"
                          value={item.cpc_usd}
                          onChange={(e) => updateDraftField(item.id, "cpc_usd", e.target.value)}
                          title="Estimated Cost per Impression ($)"
                          className="rounded border border-white/12 bg-midnight px-2 py-1 text-[11px] text-white"
                        />
                      </div>
                    </div>
                  ))}
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3">
                  <button
                    type="button"
                    onClick={clearDrafts}
                    className="rounded-lg border border-white/15 px-3 py-2 text-xs font-bold text-white/70 hover:text-white"
                  >
                    Clear Selection
                  </button>
                  <button
                    type="submit"
                    disabled={busyAction === "upload"}
                    className="inline-flex items-center gap-2 rounded-lg bg-limeSignal px-5 py-2.5 text-sm font-black text-midnight hover:bg-white disabled:opacity-50"
                  >
                    <Rocket className="h-4 w-4" />
                    {busyAction === "upload"
                      ? "Uploading & Initializing Bandits..."
                      : `Post ${draftImages.length} Ad Images to GrowKaro Live Feed`}
                  </button>
                </div>
              </>
            )}
          </form>
        </section>
      )}

      {/* Step 2 & 3 Split: Live Site Feed Ad Slot + Real-Time Image CTR Leaderboard */}
      <div className="grid gap-6 lg:grid-cols-[1.05fr_1fr]">
        {/* Left: Realistic GrowKaro Website Feed with Adaptive Ad Placement */}
        <section className="glass-panel flex flex-col justify-between rounded-2xl p-5">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/10 pb-3">
              <div>
                <p className="text-[11px] font-black uppercase text-limeSignal">
                  Step 2 · Live GrowKaro Website Slot
                </p>
                <h2 className="text-lg font-black text-white">
                  Simulated GrowKaro Discovery Page
                </h2>
              </div>
              <button
                type="button"
                onClick={handleServeClick}
                disabled={!selectedId || busyAction === "serve"}
                className="inline-flex items-center gap-2 rounded-lg bg-cyanEdge px-3.5 py-2 text-xs font-black text-midnight hover:bg-white disabled:opacity-50"
              >
                <Eye className="h-4 w-4" />
                {busyAction === "serve" ? "Selecting Banner..." : "Serve Next Live Visitor"}
              </button>
            </div>

            {/* Mock Website Article Context */}
            <div className="mt-4 rounded-xl border border-white/10 bg-midnight/75 p-4">
              <div className="flex items-center justify-between text-[11px] text-white/45">
                <span>growkaro.live/feed · Personalized Publisher Slot #1</span>
                <span>Live Visitor Session</span>
              </div>
              <p className="mt-2 text-sm font-bold text-white/85">
                How High-Growth Brands Cut Wasted Ad Spend by 38% Using Adaptive Bandits
              </p>
              <p className="mt-1 text-xs leading-5 text-white/50">
                Below is the live adaptive banner container selected dynamically for the current page load:
              </p>

              {/* Sponsored Ad Slot */}
              {servedAd ? (
                <div className="mt-4 overflow-hidden rounded-xl border-2 border-limeSignal/60 bg-gradient-to-br from-white/[0.08] to-midnight shadow-[0_0_24px_rgba(116,247,182,0.12)]">
                  <div className="flex items-center justify-between bg-limeSignal/15 px-3 py-1.5 text-[11px] font-black text-limeSignal">
                    <span>
                      SPONSORED AD · Selected via{" "}
                      {typeof servedAd.selection_reason === "object"
                        ? `${servedAd.selection_reason?.algorithm || analytics?.experiment?.algorithm || "bandit"} (score ${(Number(servedAd.selection_reason?.policy_score || 0) * 100).toFixed(1)}% · share ${Number(servedAd.selection_reason?.allocation_pct || 0).toFixed(1)}%)`
                        : String(servedAd.selection_reason || analytics?.experiment?.algorithm || "bandit")}
                    </span>
                    <span className="font-mono">
                      Req #{String(servedAd.request_id).slice(0, 8)}
                    </span>
                  </div>

                  {servedImageUrl ? (
                    <div className="relative aspect-[16/9] w-full bg-midnight">
                      <img
                        src={servedImageUrl}
                        alt={servedAd.selected_route?.name || "Served Ad Creative"}
                        className="h-full w-full object-cover"
                      />
                    </div>
                  ) : (
                    <div className="flex aspect-[16/9] w-full flex-col items-center justify-center bg-gradient-to-br from-cyanEdge/20 via-midnight to-violetEdge/20 p-6 text-center">
                      <span className="rounded bg-white/10 px-2.5 py-1 text-xs font-black text-cyanEdge">
                        {servedCfg.channel || servedAd.selected_route?.route_key}
                      </span>
                      <h3 className="mt-3 text-2xl font-black text-white">
                        {servedCfg.headline || servedAd.selected_route?.name}
                      </h3>
                      <p className="mt-2 text-xs text-white/60">
                        Upload custom banner images above or click &quot;Load 6 Ready-Made Ad Banners&quot; to display your visuals here.
                      </p>
                    </div>
                  )}

                  <div className="flex flex-wrap items-center justify-between gap-3 p-4">
                    <div>
                      <p className="text-[11px] font-bold uppercase text-cyanEdge">
                        {servedCfg.channel || servedAd.selected_route?.route_key}
                      </p>
                      <h3 className="text-base font-black text-white">
                        {servedCfg.headline || servedAd.selected_route?.name}
                      </h3>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleVisitorFeedback(true)}
                      disabled={Boolean(alreadyVoted) || Boolean(busyAction)}
                      className="rounded-lg bg-limeSignal px-4 py-2 text-xs font-black text-midnight hover:bg-white disabled:opacity-50"
                    >
                      {servedCfg.cta || "Explore Offer"}
                    </button>
                  </div>
                </div>
              ) : (
                <div className="mt-4 rounded-xl border border-dashed border-white/15 bg-white/[0.02] p-8 text-center">
                  <Eye className="mx-auto h-7 w-7 text-cyanEdge/80" />
                  <p className="mt-2 text-sm font-black text-white">
                    Ready to Serve Ad Impressions
                  </p>
                  <p className="mt-1 text-xs text-white/55">
                    Click &quot;Serve Next Live Visitor&quot; above (or &quot;Load 6 Ready-Made Ad Banners&quot;) to render the winning creative in this live ad slot.
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* Visitor Click / Skip Feedback Bar */}
          {servedAd && (
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/12 bg-white/[0.04] p-3">
              <div className="text-xs text-white/70">
                {alreadyVoted ? (
                  <span className="font-black text-limeSignal">
                    Feedback recorded ({alreadyVoted === "clicked" ? "CLICKED +1 Conversion" : "SKIPPED"}). Click &quot;Serve Next Live Visitor&quot;!
                  </span>
                ) : (
                  <span>Act as the live website visitor for this impression:</span>
                )}
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => handleVisitorFeedback(true)}
                  disabled={Boolean(alreadyVoted) || Boolean(busyAction)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-limeSignal px-3.5 py-2 text-xs font-black text-midnight hover:bg-white disabled:opacity-40"
                >
                  <MousePointerClick className="h-3.5 w-3.5" />
                  Click Ad (+1 Conversion)
                </button>
                <button
                  type="button"
                  onClick={() => handleVisitorFeedback(false)}
                  disabled={Boolean(alreadyVoted) || Boolean(busyAction)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-white/20 bg-white/[0.06] px-3.5 py-2 text-xs font-bold text-white hover:bg-white/15 disabled:opacity-40"
                >
                  <SkipForward className="h-3.5 w-3.5" />
                  Skip / Ignore
                </button>
              </div>
            </div>
          )}
        </section>

        {/* Right: Real-Time Uploaded Image Leaderboard & Budget Allocation */}
        <section className="glass-panel rounded-2xl p-5">
          <div className="flex items-center justify-between border-b border-white/10 pb-3">
            <div>
              <p className="text-[11px] font-black uppercase text-cyanEdge">
                Step 3 · Real-Time Bandit Optimization
              </p>
              <h2 className="text-lg font-black text-white">
                Creative Leaderboard &amp; Budget Allocation
              </h2>
            </div>
            <span className="text-xs font-bold text-white/55">
              Guardrail: max 75% / min 5%
            </span>
          </div>

          <div className="mt-4 grid gap-3">
            {activeCreatives.map((creative, idx) => {
              const cfg = creative.configuration || {};
              const imgUrl = resolveAssetUrl(cfg.image_url);
              const allocPct = Number(creative.allocation_pct || 0);
              const allocDollars = (budgetTotal * allocPct) / 100;
              const isServedNow = servedAd?.selected_route?.id === creative.route_id;

              return (
                <div
                  key={creative.route_id}
                  className={`flex items-center gap-3 rounded-xl border p-3 transition ${
                    isServedNow
                      ? "border-limeSignal/70 bg-limeSignal/10"
                      : "border-white/10 bg-white/[0.03]"
                  }`}
                >
                  <div className="relative h-14 w-24 shrink-0 overflow-hidden rounded-lg border border-white/15 bg-midnight">
                    {imgUrl ? (
                      <img
                        src={imgUrl}
                        alt={creative.name}
                        className="h-full w-full object-cover"
                      />
                    ) : (
                      <div className="grid h-full w-full place-items-center bg-white/[0.05] text-[10px] font-black text-cyanEdge">
                        #{idx + 1}
                      </div>
                    )}
                    <span className="absolute left-1 top-1 rounded bg-midnight/85 px-1.5 py-0.5 text-[9px] font-black text-white">
                      #{idx + 1}
                    </span>
                  </div>

                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <p className="truncate text-sm font-black text-white">
                        {cfg.headline || creative.name}
                      </p>
                      <span className="shrink-0 font-mono text-xs font-black text-limeSignal">
                        {Number(creative.live_ctr_pct || 0).toFixed(1)}% CTR
                      </span>
                    </div>
                    <p className="mt-0.5 text-[11px] text-white/55">
                      {creative.requests || 0} views · {creative.clicks || 0} clicks · Posterior mean{" "}
                      {(Number(creative.bandit_mean_estimate || 0) * 100).toFixed(1)}%
                    </p>
                    <div className="mt-2 flex items-center gap-2">
                      <div className="h-2 flex-1 overflow-hidden rounded-full bg-white/10">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-cyanEdge to-limeSignal transition-all duration-500"
                          style={{ width: `${Math.min(100, Math.max(2, allocPct))}%` }}
                        />
                      </div>
                      <span className="w-24 text-right font-mono text-[11px] font-black text-cyanEdge">
                        {allocPct.toFixed(1)}% (${allocDollars.toFixed(0)})
                      </span>
                    </div>
                  </div>
                </div>
              );
            })}

            {activeCreatives.length === 0 && (
              <p className="rounded-xl border border-white/10 bg-white/[0.02] p-6 text-center text-xs text-white/55">
                Upload 5–10 images or load the 6 sample banners to populate the live optimization leaderboard.
              </p>
            )}
          </div>
        </section>
      </div>

      {/* Live Winner Ad Spotlight (Thompson Showcase) & Top-3 Promotion Board */}
      {topCreative && (
        <div className="mt-6 grid gap-6 lg:grid-cols-[0.95fr_1.25fr]">
          {/* Panel A: Live Winner Spotlight & Budget Utilization */}
          <section className="glass-panel rounded-2xl border border-limeSignal/40 p-5">
            <div className="flex items-center justify-between gap-2 border-b border-white/10 pb-3">
              <div className="flex items-center gap-2">
                <Crown className="h-5 w-5 text-limeSignal" />
                <div>
                  <p className="text-[10px] font-black uppercase text-limeSignal">
                    Live Thompson Model Spotlight
                  </p>
                  <h3 className="text-base font-black text-white">
                    #1 Winning Ad &amp; Utilized Budget
                  </h3>
                </div>
              </div>
              <span className="rounded-full bg-limeSignal/15 px-2.5 py-1 text-[11px] font-black text-limeSignal">
                {activeAlgo}
              </span>
            </div>

            {(() => {
              const wCfg = topCreative.configuration || {};
              const wImg = resolveAssetUrl(wCfg.image_url);
              const wAllocPct = Number(topCreative.allocation_pct || 0);
              const wAllocUsd = (budgetTotal * wAllocPct) / 100;
              const wSpent = Number(routeSpendMap[topCreative.route_id] ?? topCreative.total_cost ?? 0);
              const wUtilPct = wAllocUsd > 0 ? Math.min(100, (wSpent / wAllocUsd) * 100) : 0;
              const bs = topCreative.bandit_state_summary || {};
              return (
                <div className="mt-4 grid gap-4">
                  {wImg && (
                    <div className="relative aspect-[16/9] overflow-hidden rounded-xl border border-limeSignal/50 bg-midnight">
                      <img src={wImg} alt={topCreative.name} className="h-full w-full object-cover" />
                      <span className="absolute left-3 top-3 rounded-full bg-limeSignal px-3 py-1 text-[11px] font-black text-midnight">
                        #1 LIVE WINNER · {Number(topCreative.live_ctr_pct || 0).toFixed(1)}% CTR
                      </span>
                    </div>
                  )}
                  <div className="grid grid-cols-3 gap-2 text-center">
                    <div className="rounded-lg border border-white/10 bg-white/[0.04] p-2.5">
                      <p className="text-[10px] uppercase text-white/50">Views / Clicks</p>
                      <p className="mt-0.5 text-sm font-black text-white">
                        {topCreative.requests} / {topCreative.clicks || 0}
                      </p>
                    </div>
                    <div className="rounded-lg border border-white/10 bg-white/[0.04] p-2.5">
                      <p className="text-[10px] uppercase text-white/50">Allocated Share</p>
                      <p className="mt-0.5 text-sm font-black text-cyanEdge">
                        {wAllocPct.toFixed(1)}% (${wAllocUsd.toFixed(0)})
                      </p>
                    </div>
                    <div className="rounded-lg border border-white/10 bg-white/[0.04] p-2.5">
                      <p className="text-[10px] uppercase text-white/50">Posterior</p>
                      <p className="mt-0.5 text-sm font-black text-limeSignal">
                        {bs.alpha ? `α=${Number(bs.alpha).toFixed(1)} β=${Number(bs.beta).toFixed(1)}` : `${(Number(topCreative.bandit_mean_estimate || 0) * 100).toFixed(1)}%`}
                      </p>
                    </div>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-midnight/70 p-3">
                    <div className="flex justify-between text-xs font-bold">
                      <span className="text-white/75">Utilized Spend on Winner:</span>
                      <span className="font-mono text-limeSignal">
                        ${wSpent.toFixed(4)} / ${wAllocUsd.toFixed(2)} ({wUtilPct.toFixed(2)}% used)
                      </span>
                    </div>
                    <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-white/10">
                      <div
                        className="h-full rounded-full bg-limeSignal"
                        style={{ width: `${Math.min(100, Math.max(4, wUtilPct))}%` }}
                      />
                    </div>
                  </div>
                </div>
              );
            })()}
          </section>

          {/* Panel B: Top-3 Out of 5/10 Ads Promotion Board */}
          <section className="glass-panel rounded-2xl border border-cyanEdge/35 p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 pb-3">
              <div className="flex items-center gap-2">
                <Award className="h-5 w-5 text-cyanEdge" />
                <div>
                  <p className="text-[10px] font-black uppercase text-cyanEdge">
                    Scale Winners · Best 3 out of {activeCreatives.length} Ads
                  </p>
                  <h3 className="text-base font-black text-white">
                    Top-3 Promotion Board &amp; Budget Allocation
                  </h3>
                </div>
              </div>
              <button
                type="button"
                onClick={handlePromoteTop3}
                disabled={activeCreatives.length < 3 || busyAction === "promote3"}
                className="inline-flex items-center gap-1.5 rounded-lg bg-cyanEdge px-3.5 py-2 text-xs font-black text-midnight hover:bg-white disabled:opacity-50"
              >
                <Rocket className="h-3.5 w-3.5" />
                {busyAction === "promote3" ? "Promoting..." : "Auto-Promote Top 3 (85% Budget)"}
              </button>
            </div>

            <div className="mt-4 grid gap-3">
              {top3Creatives.map((ad, rankIdx) => {
                const cfg = ad.configuration || {};
                const img = resolveAssetUrl(cfg.image_url);
                const allocPct = Number(ad.allocation_pct || 0);
                const allocUsd = (budgetTotal * allocPct) / 100;
                const spentUsd = Number(routeSpendMap[ad.route_id] ?? ad.total_cost ?? 0);
                const promos = [
                  { role: "Rank #1 · Hero Scale Slot", badge: "Search + Homepage Hero", color: "text-limeSignal border-limeSignal/40 bg-limeSignal/10" },
                  { role: "Rank #2 · Growth Runner-Up", badge: "Instagram Feed + Reels", color: "text-cyanEdge border-cyanEdge/40 bg-cyanEdge/10" },
                  { role: "Rank #3 · Targeted Retargeting", badge: "Repeat Visitor Slot", color: "text-amber-200 border-amber-400/40 bg-amber-400/10" },
                ][rankIdx];

                return (
                  <div
                    key={ad.route_id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/12 bg-white/[0.04] p-3"
                  >
                    <div className="flex min-w-0 items-center gap-3">
                      <div className="relative h-14 w-24 shrink-0 overflow-hidden rounded-lg border border-white/15 bg-midnight">
                        {img ? (
                          <img src={img} alt={ad.name} className="h-full w-full object-cover" />
                        ) : (
                          <div className="grid h-full w-full place-items-center text-xs font-black text-cyanEdge">
                            #{rankIdx + 1}
                          </div>
                        )}
                        <span className="absolute left-1 top-1 rounded bg-midnight/90 px-1.5 py-0.5 text-[9px] font-black text-limeSignal">
                          TOP {rankIdx + 1}
                        </span>
                      </div>
                      <div className="min-w-0">
                        <p className="text-[10px] font-black uppercase text-white/55">{promos.role}</p>
                        <p className="truncate text-sm font-black text-white">
                          {cfg.headline || ad.name}
                        </p>
                        <p className="text-[11px] text-white/60">
                          {ad.clicks || 0} clicks / {ad.requests} views · Spent ${spentUsd.toFixed(4)}
                        </p>
                      </div>
                    </div>

                    <div className="flex flex-col items-end gap-1">
                      <span className={`rounded-full border px-2.5 py-0.5 text-[10px] font-black ${promos.color}`}>
                        Promote on: {promos.badge}
                      </span>
                      <span className="font-mono text-xs font-black text-white">
                        {Number(ad.live_ctr_pct || 0).toFixed(1)}% CTR · {allocPct.toFixed(1)}% (${allocUsd.toFixed(0)})
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </section>
        </div>
      )}

      {/* Bottom Charts & Automation Audit Trail */}
      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <section className="glass-panel rounded-2xl p-5">
          <div className="mb-3 flex items-center gap-2">
            <BarChart3 className="h-5 w-5 text-cyanEdge" />
            <h3 className="text-base font-black text-white">
              Live CTR (%) vs Dynamic Budget Allocation (%)
            </h3>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid stroke="rgba(255,255,255,0.08)" strokeDasharray="3 3" />
                <XAxis dataKey="name" stroke="#9ca3af" fontSize={11} />
                <YAxis stroke="#9ca3af" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0a0f1e",
                    borderColor: "rgba(255,255,255,0.15)",
                    color: "#fff",
                  }}
                />
                <Legend />
                <Bar dataKey="Live CTR (%)" fill="#74f7b6" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Budget Share (%)" fill="#38bdf8" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="glass-panel rounded-2xl p-5">
          <div className="mb-3 flex items-center gap-2">
            <Activity className="h-5 w-5 text-limeSignal" />
            <h3 className="text-base font-black text-white">
              Recent Autonomous CTR Sweeps &amp; Budget Shifts
            </h3>
          </div>
          <div className="grid max-h-64 gap-2 overflow-y-auto pr-1">
            {(analytics?.ctr_automation_events || []).map((ev) => (
              <div
                key={ev.id}
                className="rounded-xl border border-white/10 bg-white/[0.03] p-3 text-xs"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-black text-limeSignal">
                    Winner: {ev.winning_route_key} ({Number(ev.winning_ctr_or_quality).toFixed(1)}% CTR)
                  </span>
                  <span className="rounded bg-cyanEdge/15 px-2 py-0.5 text-[10px] font-black text-cyanEdge">
                    {ev.trigger_type}
                  </span>
                </div>
                <p className="mt-1 text-white/65">{ev.action_taken}</p>
              </div>
            ))}
            {(analytics?.ctr_automation_events || []).length === 0 && (
              <p className="rounded-xl border border-white/10 bg-white/[0.02] p-6 text-center text-xs text-white/50">
                No automatic sweeps recorded yet. Run &quot;Simulate 25 Live Visitors&quot; or click &quot;Rebalance Now&quot; to log live CTR shifts.
              </p>
            )}
          </div>
        </section>
      </div>
    </AppShell>
  );
}

export default function LiveAdFeedPage() {
  return (
    <AuthGate>
      <LiveAdFeedContent />
    </AuthGate>
  );
}
