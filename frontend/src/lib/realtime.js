import { createClient } from "@supabase/supabase-js";

const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL || "";
const SUPABASE_ANON_KEY = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || "";

export const supabaseClient =
  SUPABASE_URL && SUPABASE_ANON_KEY && !SUPABASE_URL.includes("YOUR_PROJECT_REF")
    ? createClient(SUPABASE_URL, SUPABASE_ANON_KEY)
    : null;

/**
 * Subscribe to live experiment updates via Supabase Realtime when configured,
 * otherwise fall back cleanly to controlled interval polling without spamming.
 */
export function subscribeExperimentLiveUpdates(experimentId, onRefresh, pollMs = 3000) {
  let channel = null;
  if (supabaseClient && experimentId) {
    channel = supabaseClient
      .channel(`exp-${experimentId}`)
      .on(
        "postgres_changes",
        { event: "*", schema: "public", table: "inference_requests", filter: `experiment_id=eq.${experimentId}` },
        () => onRefresh()
      )
      .on(
        "postgres_changes",
        { event: "*", schema: "public", table: "optimization_runs", filter: `experiment_id=eq.${experimentId}` },
        () => onRefresh()
      )
      .on(
        "postgres_changes",
        { event: "*", schema: "public", table: "budgets", filter: `experiment_id=eq.${experimentId}` },
        () => onRefresh()
      )
      .on(
        "postgres_changes",
        { event: "*", schema: "public", table: "graph_execution_traces", filter: `experiment_id=eq.${experimentId}` },
        () => onRefresh()
      )
      .on(
        "postgres_changes",
        { event: "*", schema: "public", table: "live_ctr_automation_events", filter: `experiment_id=eq.${experimentId}` },
        () => onRefresh()
      )
      .subscribe();
  }

  const timer = setInterval(() => {
    onRefresh();
  }, pollMs);

  return () => {
    clearInterval(timer);
    if (channel && supabaseClient) {
      supabaseClient.removeChannel(channel);
    }
  };
}
