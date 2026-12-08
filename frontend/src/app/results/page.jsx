"use client";

import { useRef, useState } from "react";
import { Database, FileUp, Plus, Save, Trash2 } from "lucide-react";
import { MultiModelComparison } from "@/components/dashboard/MultiModelComparison";
import { AnalysisHistoryPanel } from "@/components/shared/AnalysisHistoryPanel";
import { AppShell } from "@/components/shared/AppShell";
import { AuthGate } from "@/components/shared/AuthGate";
import { ResultSummary } from "@/components/shared/ResultSummary";
import {
  buildAnalysisRecord,
  buildStatsFromManualRows,
  convertBackendDatasetToStats,
  formatPercent,
} from "@/lib/analysis";
import { compareStaticModels, getSession, uploadDataset } from "@/lib/api";
import { parseCsvPreview } from "@/lib/csv";
import { saveAnalysis } from "@/lib/history-store";
import { openPdfReport } from "@/lib/report";

const emptyRows = [
  { ad: "Ad 1", impressions: 1000, clicks: 48, ctr: 0 },
  { ad: "Ad 2", impressions: 1000, clicks: 72, ctr: 0 },
  { ad: "Ad 3", impressions: 1000, clicks: 31, ctr: 0 },
];

function ResultsWorkspaceContent() {
  const inputRef = useRef(null);
  const [manualRows, setManualRows] = useState(emptyRows);
  const [showManualEntry, setShowManualEntry] = useState(false);
  const [record, setRecord] = useState(null);
  const [backendComparison, setBackendComparison] = useState(null);
  const [message, setMessage] = useState(
    "Upload a CSV/XLSX, replay GrowKaro's 10,000 × 10 dataset, or enter ad numbers manually."
  );
  const [historyVersion, setHistoryVersion] = useState(0);
  const [busy, setBusy] = useState(false);

  function saveRecord(nextRecord) {
    saveAnalysis(nextRecord);
    setRecord(nextRecord);
    setHistoryVersion((value) => value + 1);
    setMessage("Result calculated and saved to this organization's history.");
  }

  async function handleFile(file) {
    const session = getSession();
    setBusy(true);
    setMessage("Reading ad performance...");

    let csvMatrixStats = null;
    if (file.name.toLowerCase().endsWith(".csv")) {
      try {
        csvMatrixStats = parseCsvPreview(file.name, await file.text());
      } catch {
        csvMatrixStats = null;
      }
    }

    try {
      const apiPayload = await uploadDataset(file, false);
      const stats = convertBackendDatasetToStats(apiPayload);
      if (csvMatrixStats) {
        stats.matrix = csvMatrixStats.matrix;
        stats.adNames = csvMatrixStats.adNames;
      }
      if (apiPayload?.id) {
        try {
          const comp = await compareStaticModels({
            dataset_id: apiPayload.id,
            algorithm: "thompson_sampling",
            total_budget: 10000,
          });
          setBackendComparison(comp);
        } catch {
          setBackendComparison(null);
        }
      }
      saveRecord(buildAnalysisRecord(stats, session, "upload"));
    } catch (err) {
      if (csvMatrixStats) {
        setBackendComparison(null);
        saveRecord(buildAnalysisRecord(csvMatrixStats, session, "upload"));
      } else {
        setMessage(err instanceof Error ? err.message : "Could not read this file.");
      }
    } finally {
      setBusy(false);
    }
  }

  async function handleReplayBuiltin() {
    const session = getSession();
    setBusy(true);
    setMessage("Running 10,000 × 10 GrowKaro historical dataset benchmark...");
    try {
      const comp = await compareStaticModels({
        use_builtin_dataset: true,
        algorithm: "thompson_sampling",
        total_budget: 10000,
      });
      setBackendComparison(comp);
      const bestAlgo = comp?.comparisons?.thompson_sampling || comp?.comparisons?.ucb;
      const labels = comp?.arms || bestAlgo?.ad_labels || [];
      const selections = bestAlgo?.selections || [];
      const rewards = bestAlgo?.rewards_by_ad || [];
      const totalClicks = rewards.reduce((a, b) => a + b, 0);
      const totalSelected = selections.reduce((a, b) => a + b, 0) || comp?.rows || 10000;
      const stats = {
        filename: "advertisement_ctr_binary.csv (10,000 × 10)",
        rows: comp?.rows || 10000,
        columns: labels.length || 10,
        totalClicks: Math.round(totalClicks),
        overallCtr: (totalClicks / Math.max(totalSelected, 1)) * 100,
        bestAd: bestAlgo?.best_ad || "Ad 10",
        adDetails: labels.map((ad, idx) => {
          const imp = selections[idx] || 1;
          const clk = Math.round(rewards[idx] || 0);
          return {
            ad,
            impressions: imp,
            clicks: clk,
            ctr: (clk / Math.max(imp, 1)) * 100,
          };
        }),
      };
      saveRecord(buildAnalysisRecord(stats, session, "historical_replay"));
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Failed to run historical replay.");
    } finally {
      setBusy(false);
    }
  }

  function updateManualRow(index, key, value) {
    setManualRows((rows) =>
      rows.map((row, rowIndex) =>
        rowIndex === index
          ? {
              ...row,
              [key]: key === "ad" ? value : Number(value),
            }
          : row
      )
    );
  }

  function analyzeManualRows() {
    const session = getSession();
    try {
      const stats = buildStatsFromManualRows(manualRows, "manual-client-result");
      setBackendComparison(null);
      saveRecord(buildAnalysisRecord(stats, session, "manual"));
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Manual analysis failed.");
    }
  }

  function handleUploadChange(event) {
    const file = event.target.files?.item(0);
    if (file) void handleFile(file);
  }

  return (
    <section className="grid gap-5 xl:grid-cols-[1fr_360px]">
      <div className="grid gap-5">
        <section className="glass-panel rounded-lg p-5">
          <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
            <div>
              <p className="text-sm font-black uppercase text-cyanEdge">Input</p>
              <h2 className="mt-1 text-2xl font-black">
                Upload result sheet or enter campaign numbers
              </h2>
              <p className="mt-2 text-sm text-white/56">{message}</p>
            </div>
            <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap">
              <button
                type="button"
                disabled={busy}
                onClick={handleReplayBuiltin}
                className="inline-flex items-center justify-center gap-2 rounded-lg border border-amberSignal/40 bg-amberSignal/15 px-4 py-3 text-sm font-black text-amberSignal hover:bg-amberSignal/25 disabled:opacity-50"
              >
                <Database className="h-4 w-4" />
                Replay 10k Dataset
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => inputRef.current?.click()}
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-cyanEdge px-4 py-3 font-black text-midnight hover:bg-white disabled:opacity-50"
              >
                <FileUp className="h-4 w-4" />
                Upload file
              </button>
              <button
                type="button"
                onClick={() => setShowManualEntry((value) => !value)}
                className="inline-flex items-center justify-center gap-2 rounded-lg border border-limeSignal/30 bg-limeSignal/10 px-4 py-3 font-black text-limeSignal"
              >
                <Plus className="h-4 w-4" />
                {showManualEntry ? "Hide manual entry" : "Enter manual result"}
              </button>
            </div>
            <input
              ref={inputRef}
              type="file"
              accept=".csv,.xlsx"
              className="sr-only"
              onChange={handleUploadChange}
            />
          </div>
        </section>

        {showManualEntry && (
          <section className="glass-panel rounded-lg p-5">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="text-sm font-black uppercase text-limeSignal">Manual result</p>
                <h2 className="mt-1 text-2xl font-black">Quick analysis for a campaign</h2>
              </div>
              <button
                type="button"
                onClick={() =>
                  setManualRows((rows) => [
                    ...rows,
                    { ad: `Ad ${rows.length + 1}`, impressions: 0, clicks: 0, ctr: 0 },
                  ])
                }
                className="grid h-10 w-10 place-items-center rounded-lg border border-white/10 bg-white/[0.05] text-white"
                aria-label="Add ad row"
                title="Add ad row"
              >
                <Plus className="h-5 w-5" />
              </button>
            </div>

            <div className="mt-4 overflow-x-auto">
              <table className="w-full min-w-[620px] border-separate border-spacing-y-2 text-left text-sm">
                <thead className="text-xs uppercase text-white/40">
                  <tr>
                    <th className="px-3 py-2">Ad name</th>
                    <th className="px-3 py-2">Impressions</th>
                    <th className="px-3 py-2">Clicks</th>
                    <th className="px-3 py-2">CTR preview</th>
                    <th className="px-3 py-2">Remove</th>
                  </tr>
                </thead>
                <tbody>
                  {manualRows.map((row, index) => {
                    const previewCtr =
                      row.impressions > 0 ? (row.clicks / row.impressions) * 100 : 0;
                    return (
                      <tr key={index} className="bg-white/[0.04]">
                        <td className="rounded-l-lg px-3 py-2">
                          <input
                            value={row.ad}
                            onChange={(e) => updateManualRow(index, "ad", e.target.value)}
                            className="w-full rounded border border-white/15 bg-midnight px-2.5 py-1.5 font-bold text-white"
                          />
                        </td>
                        <td className="px-3 py-2">
                          <input
                            type="number"
                            min={0}
                            value={row.impressions}
                            onChange={(e) => updateManualRow(index, "impressions", e.target.value)}
                            className="w-28 rounded border border-white/15 bg-midnight px-2.5 py-1.5 text-white"
                          />
                        </td>
                        <td className="px-3 py-2">
                          <input
                            type="number"
                            min={0}
                            value={row.clicks}
                            onChange={(e) => updateManualRow(index, "clicks", e.target.value)}
                            className="w-24 rounded border border-white/15 bg-midnight px-2.5 py-1.5 text-white"
                          />
                        </td>
                        <td className="px-3 py-2 font-black text-limeSignal">
                          {formatPercent(previewCtr)}
                        </td>
                        <td className="rounded-r-lg px-3 py-2">
                          <button
                            type="button"
                            onClick={() =>
                              setManualRows((rows) => rows.filter((_, i) => i !== index))
                            }
                            className="grid h-8 w-8 place-items-center rounded border border-roseEdge/30 bg-roseEdge/10 text-rose-200"
                            aria-label="Remove row"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <button
              type="button"
              onClick={analyzeManualRows}
              className="mt-3 inline-flex items-center gap-2 rounded-lg bg-limeSignal px-4 py-2.5 text-sm font-black text-midnight hover:bg-white"
            >
              <Save className="h-4 w-4" />
              Calculate GrowScore &amp; Budget Allocation
            </button>
          </section>
        )}

        {record ? (
          <ResultSummary
            record={record}
            onExportPdf={(budget, algo) => openPdfReport(record, budget, algo)}
          />
        ) : (
          <div className="glass-panel rounded-lg p-8 text-center">
            <p className="text-lg font-black text-white">
              Upload a CSV/XLSX, replay the 10k dataset, or click &ldquo;Enter manual result&rdquo;
            </p>
            <p className="mt-2 text-sm text-white/56">
              Your GrowScore summary, ranked ads, and Thompson/UCB/Softmax/Static A/B budget split
              will appear here immediately.
            </p>
          </div>
        )}

        <MultiModelComparison
          customStats={record?.stats}
          backendComparison={backendComparison}
        />
      </div>

      <div className="grid content-start gap-5">
        <AnalysisHistoryPanel scope="user" limit={8} refreshKey={historyVersion} />
      </div>
    </section>
  );
}

export default function ResultsPage() {
  return (
    <AppShell
      eyebrow="Client result page"
      title="Detailed ad performance result"
      description="Upload or enter campaign numbers, compute GrowScore, allocate budget with RL algorithms, and save report history."
    >
      <AuthGate
        title="Login required"
        description="Sign in before generating a GrowKaro result, viewing ranked budget allocation, or exporting PDF reports."
      >
        <ResultsWorkspaceContent />
      </AuthGate>
    </AppShell>
  );
}
