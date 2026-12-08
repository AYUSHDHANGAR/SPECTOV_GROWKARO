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

export async function GET(request, context) {
  const backendUrl = getConfiguredBackendUrl();
  if (!backendUrl) {
    return NextResponse.json({ detail: "Asset proxy inactive" }, { status: 404 });
  }
  const resolvedParams = await context.params;
  const slug = Array.isArray(resolvedParams?.slug) ? resolvedParams.slug.join("/") : "";
  try {
    const upstream = await fetch(`${backendUrl}/uploads/${slug}`, { cache: "no-store" });
    const headers = new Headers();
    const ct = upstream.headers.get("content-type");
    if (ct) headers.set("content-type", ct);
    const buf = await upstream.arrayBuffer();
    return new NextResponse(buf, { status: upstream.status, headers });
  } catch {
    return NextResponse.json({ detail: "Asset unreachable" }, { status: 502 });
  }
}
