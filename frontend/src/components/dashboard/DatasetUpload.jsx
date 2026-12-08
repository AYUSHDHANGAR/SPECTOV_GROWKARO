"use client";

import { useRef, useState } from "react";
import { Database, UploadCloud } from "lucide-react";
import { convertBackendDatasetToStats } from "@/lib/analysis";
import { compareStaticModels, getSession, uploadDataset } from "@/lib/api";
import { parseCsvPreview } from "@/lib/csv";

export function DatasetUpload({ onStats, onBackendCompare }) {
  const inputRef = useRef(null);
  const [message, setMessage] = useState("Drop your ad result sheet");
  const [isLoading, setIsLoading] = useState(false);

  async function handleFile(file) {
    if (!getSession()?.access_token) {
      setMessage("Login is required before getting ad results.");
      return;
    }
    setIsLoading(true);
    setMessage("Validating dataset...");

    let csvMatrixStats = null;
    if (file.name.toLowerCase().endsWith(".csv")) {
      try {
        csvMatrixStats = parseCsvPreview(file.name, await file.text());
      } catch {
        csvMatrixStats = null;
      }
    }

    try {
      const backendPayload = await uploadDataset(file, false);
      const stats = convertBackendDatasetToStats(backendPayload);
      if (csvMatrixStats) {
        stats.matrix = csvMatrixStats.matrix;
        stats.adNames = csvMatrixStats.adNames;
      }
      onStats(stats);
      if (onBackendCompare && backendPayload?.id) {
        try {
          const comp = await compareStaticModels({
            dataset_id: backendPayload.id,
            algorithm: "thompson_sampling",
            total_budget: 10000,
          });
          onBackendCompare(comp);
        } catch {
          // non-blocking
        }
      }
      setMessage("Dataset validated and saved by backend API");
    } catch (error) {
      if (csvMatrixStats) {
        onStats(csvMatrixStats);
        setMessage("Dataset preview validated locally");
      } else {
        setMessage(error instanceof Error ? error.message : "Dataset validation failed");
      }
    } finally {
      setIsLoading(false);
    }
  }

  async function handleLoadBuiltinDataset() {
    if (!getSession()?.access_token) {
      setMessage("Login is required before loading the benchmark dataset.");
      return;
    }
    setIsLoading(true);
    setMessage("Replaying GrowKaro 10,000 × 10 benchmark dataset...");
    try {
      const comp = await compareStaticModels({
        use_builtin_dataset: true,
        algorithm: "thompson_sampling",
        total_budget: 10000,
      });
      if (onBackendCompare) onBackendCompare(comp);

      const bestAlgo = comp?.comparisons?.thompson_sampling || comp?.comparisons?.ucb;
      const labels = comp?.arms || bestAlgo?.ad_labels || [];
      const selections = bestAlgo?.selections || [];
      const rewards = bestAlgo?.rewards_by_ad || [];
      const totalClicks = rewards.reduce((a, b) => a + b, 0);
      const totalSelected = selections.reduce((a, b) => a + b, 0) || comp?.rows || 10000;
      const adDetails = labels.map((ad, idx) => {
        const imp = selections[idx] || 1;
        const clk = Math.round(rewards[idx] || 0);
        return {
          ad,
          impressions: imp,
          clicks: clk,
          ctr: (clk / Math.max(imp, 1)) * 100,
        };
      });
      onStats({
        filename: "advertisement_ctr_binary.csv (10,000 × 10)",
        rows: comp?.rows || 10000,
        columns: labels.length || 10,
        totalClicks: Math.round(totalClicks),
        overallCtr: (totalClicks / Math.max(totalSelected, 1)) * 100,
        bestAd: bestAlgo?.best_ad || "Ad 10",
        adDetails,
      });
      setMessage("Loaded built-in GrowKaro 10,000 × 10 binary CTR replay");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Failed to run built-in dataset");
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <section id="upload" className="glass-panel rounded-3xl p-6">
      <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <p className="text-sm font-black uppercase text-cyanEdge">Dataset upload</p>
          <h3 className="mt-2 text-2xl font-black">Validate ad results for Growkaro scoring</h3>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-white/56">
            Columns are ads. Rows are customer impressions. Use 1 when a customer clicked and 0
            when they did not.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            disabled={isLoading}
            onClick={handleLoadBuiltinDataset}
            className="inline-flex items-center justify-center gap-2 rounded-2xl border border-limeSignal/40 bg-limeSignal/15 px-4 py-3 text-sm font-black text-limeSignal transition hover:bg-limeSignal/25 disabled:opacity-50"
          >
            <Database className="h-4 w-4" />
            Replay 10,000 × 10 Dataset
          </button>
          <button
            type="button"
            disabled={isLoading}
            onClick={() => inputRef.current?.click()}
            className="inline-flex items-center justify-center gap-2 rounded-2xl bg-cyanEdge px-5 py-3 font-black text-midnight transition hover:bg-white disabled:opacity-50"
          >
            <UploadCloud className="h-5 w-5" />
            Upload dataset
          </button>
        </div>
      </div>

      <label
        onDragOver={(event) => event.preventDefault()}
        onDrop={(event) => {
          event.preventDefault();
          const file = event.dataTransfer.files.item(0);
          if (file) void handleFile(file);
        }}
        className="mt-6 grid min-h-44 cursor-pointer place-items-center rounded-3xl border border-dashed border-white/20 bg-white/[0.04] p-8 text-center transition hover:border-cyanEdge/60"
      >
        <input
          ref={inputRef}
          type="file"
          accept=".csv,.xlsx"
          className="sr-only"
          onChange={(event) => {
            const file = event.target.files?.item(0);
            if (file) void handleFile(file);
          }}
        />
        <div>
          <UploadCloud className="mx-auto h-10 w-10 text-cyanEdge" />
          <p className="mt-4 text-lg font-black">{isLoading ? "Processing dataset..." : message}</p>
          <p className="mt-2 text-sm text-white/45">
            CSV and XLSX validation run directly against the FastAPI + PostgreSQL backend.
          </p>
        </div>
      </label>
    </section>
  );
}
