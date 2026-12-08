import { NextResponse } from "next/server";

function getConfiguredBackendUrl() {
  const raw =
    process.env.BACKEND_API_URL ||
    process.env.NEXT_PUBLIC_API_BASE_URL ||
    "";
  const trimmed = raw.trim().replace(/\/+$/, "");
  if (!trimmed || trimmed.includes("localhost") || trimmed.includes("127.0.0.1")) {
    return "";
  }
  return trimmed;
}

export async function GET() {
  const backendUrl = getConfiguredBackendUrl();
  if (!backendUrl) {
    return NextResponse.json({
      status: "healthy",
      proxy_active: false,
      mode: "standalone_browser",
    });
  }

  try {
    const upstream = await fetch(`${backendUrl}/health`, {
      cache: "no-store",
    });
    if (upstream.ok) {
      return NextResponse.json({
        status: "healthy",
        proxy_active: true,
        mode: "proxied_fastapi",
      });
    }
  } catch {
    // Fall back cleanly to standalone mode if upstream is temporarily unreachable
  }

  return NextResponse.json({
    status: "healthy",
    proxy_active: false,
    mode: "standalone_browser",
  });
}
