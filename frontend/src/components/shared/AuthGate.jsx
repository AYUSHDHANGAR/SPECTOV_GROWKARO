"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { LockKeyhole, Sparkles, UserPlus } from "lucide-react";
import { clearSession, fetchMe, getSession, loginDemoJudge } from "@/lib/api";

export function AuthGate({
  children,
  title = "Login before viewing results.",
  description = "GrowKaro keeps every client analysis separate. Sign up or login first, or launch the instant sandbox demo to explore all AI routing, ad optimization, and reporting tools.",
}) {
  const pathname = usePathname();
  const [status, setStatus] = useState("checking");
  const [demoBusy, setDemoBusy] = useState(false);
  const [demoError, setDemoError] = useState("");

  async function handleInstantDemo() {
    setDemoBusy(true);
    setDemoError("");
    try {
      await loginDemoJudge();
      setStatus("authed");
    } catch (err) {
      setDemoError(err?.message || "Could not start demo session.");
    } finally {
      setDemoBusy(false);
    }
  }

  useEffect(() => {
    const sess = getSession();
    if (!sess?.access_token) {
      setStatus("unauthed");
      return;
    }
    fetchMe()
      .then(() => setStatus("authed"))
      .catch(() => {
        clearSession();
        setStatus("unauthed");
      });
  }, []);

  if (status === "checking") {
    return (
      <div className="glass-panel rounded-lg p-6">
        <p className="text-sm font-bold text-cyanEdge">Verifying workspace session...</p>
      </div>
    );
  }

  if (status !== "authed") {
    const nextHref = `/login?next=${encodeURIComponent(pathname || "/results")}`;
    return (
      <section className="glass-panel rounded-lg p-8">
        <div className="grid gap-6 lg:grid-cols-[1fr_360px] lg:items-center">
          <div>
            <div className="grid h-12 w-12 place-items-center rounded-lg border border-limeSignal/30 bg-limeSignal/10 text-limeSignal">
              <LockKeyhole className="h-6 w-6" />
            </div>
            <p className="mt-5 text-sm font-black uppercase text-cyanEdge">Protected analytics</p>
            <h2 className="mt-3 max-w-3xl text-4xl font-black tracking-tight md:text-5xl">
              {title}
            </h2>
            <p className="mt-4 max-w-2xl text-sm leading-6 text-white/60">{description}</p>
          </div>
          <div className="grid gap-3">
            <button
              type="button"
              onClick={handleInstantDemo}
              disabled={demoBusy}
              className="inline-flex items-center justify-center gap-2 rounded-lg bg-cyanEdge px-5 py-3 font-black text-midnight hover:bg-white disabled:opacity-60"
            >
              <Sparkles className="h-4 w-4" />
              {demoBusy ? "Starting Judge Demo..." : "1-Click Launch Judge Demo"}
            </button>
            <Link
              href="/signup"
              className="inline-flex items-center justify-center gap-2 rounded-lg bg-limeSignal px-5 py-3 font-black text-midnight hover:bg-white"
            >
              <UserPlus className="h-4 w-4" />
              Create account
            </Link>
            <Link
              href={nextHref}
              className="inline-flex items-center justify-center gap-2 rounded-lg border border-white/15 bg-white/[0.06] px-5 py-3 font-black text-white hover:bg-white/10"
            >
              <LockKeyhole className="h-4 w-4" />
              Login
            </Link>
            {demoError && (
              <p className="rounded-lg border border-roseEdge/40 bg-roseEdge/10 px-3 py-2 text-xs text-rose-200">
                {demoError}
              </p>
            )}
          </div>
        </div>
      </section>
    );
  }

  return children;
}
