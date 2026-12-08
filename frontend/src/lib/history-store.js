import { getTopResultAds } from "@/lib/analysis";
import { getSession } from "@/lib/api";

const HISTORY_PREFIX = "growkaro.neuroroute.history.";

function getOwnerKey(emailOverride) {
  const sess = getSession();
  const email = (emailOverride || sess?.user?.email || "guest@growkaro.ai").trim().toLowerCase();
  return `${HISTORY_PREFIX}${encodeURIComponent(email)}`;
}

export function saveAnalysis(record) {
  if (typeof window === "undefined") return;
  try {
    const key = getOwnerKey(record?.ownerEmail);
    const existing = JSON.parse(window.localStorage.getItem(key) || "[]");
    const next = [record, ...existing.filter((item) => item?.id !== record?.id)].slice(0, 100);
    window.localStorage.setItem(key, JSON.stringify(next));
  } catch {
    // ignore storage quota errors
  }
}

export function getUserHistory() {
  if (typeof window === "undefined") return [];
  try {
    const key = getOwnerKey();
    const raw = JSON.parse(window.localStorage.getItem(key) || "[]");
    return Array.isArray(raw) ? raw : [];
  } catch {
    return [];
  }
}

export function getAllHistory() {
  if (typeof window === "undefined") return [];
  const merged = [];
  const seen = new Set();
  for (let i = 0; i < window.localStorage.length; i++) {
    const key = window.localStorage.key(i);
    if (!key || !key.startsWith(HISTORY_PREFIX)) continue;
    try {
      const items = JSON.parse(window.localStorage.getItem(key) || "[]");
      if (Array.isArray(items)) {
        for (const item of items) {
          if (item?.id && !seen.has(item.id)) {
            seen.add(item.id);
            merged.push(item);
          }
        }
      }
    } catch {
      // skip invalid bucket
    }
  }
  return merged.sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt));
}

export function deleteAnalysis(id) {
  if (typeof window === "undefined") return;
  for (let i = 0; i < window.localStorage.length; i++) {
    const key = window.localStorage.key(i);
    if (!key || !key.startsWith(HISTORY_PREFIX)) continue;
    try {
      const items = JSON.parse(window.localStorage.getItem(key) || "[]");
      if (Array.isArray(items) && items.some((x) => x?.id === id)) {
        window.localStorage.setItem(
          key,
          JSON.stringify(items.filter((x) => x?.id !== id))
        );
      }
    } catch {
      // skip
    }
  }
}

export function exportHistoryCsv(records) {
  if (!records?.length || typeof window === "undefined") return;
  const header = ["id", "owner", "filename", "growScore", "overallCtr", "bestAd", "createdAt"];
  const lines = [
    header.join(","),
    ...records.map((rec) => {
      const top = getTopResultAds(rec.stats)[0]?.ad || rec.stats?.bestAd || "";
      return [
        rec.id,
        rec.ownerEmail,
        rec.stats?.filename || "",
        rec.growScore,
        Number(rec.stats?.overallCtr || 0).toFixed(2),
        top,
        rec.createdAt,
      ]
        .map((v) => `"${String(v ?? "").replace(/"/g, '""')}"`)
        .join(",");
    }),
  ];
  const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "growkaro-analysis-history.csv";
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
