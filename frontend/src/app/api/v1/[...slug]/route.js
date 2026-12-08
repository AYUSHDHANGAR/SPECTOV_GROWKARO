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

async function proxyRequest(request, context) {
  const backendUrl = getConfiguredBackendUrl();
  if (!backendUrl) {
    return NextResponse.json(
      { detail: "No external FastAPI BACKEND_API_URL configured." },
      { status: 503 }
    );
  }

  const resolvedParams = await context.params;
  const slug = Array.isArray(resolvedParams?.slug) ? resolvedParams.slug.join("/") : "";
  const incomingUrl = new URL(request.url);
  const targetUrl = `${backendUrl}/api/v1/${slug}${incomingUrl.search}`;

  const headers = new Headers();
  const authHeader = request.headers.get("authorization");
  if (authHeader) headers.set("authorization", authHeader);
  const contentType = request.headers.get("content-type");
  if (contentType) headers.set("content-type", contentType);

  const method = request.method.toUpperCase();
  const body = method === "GET" || method === "HEAD" ? undefined : await request.arrayBuffer();

  try {
    const upstream = await fetch(targetUrl, {
      method,
      headers,
      body,
      cache: "no-store",
    });
    const outHeaders = new Headers();
    const resType = upstream.headers.get("content-type");
    if (resType) outHeaders.set("content-type", resType);
    const disp = upstream.headers.get("content-disposition");
    if (disp) outHeaders.set("content-disposition", disp);

    const buf = await upstream.arrayBuffer();
    return new NextResponse(buf, { status: upstream.status, headers: outHeaders });
  } catch (err) {
    return NextResponse.json(
      { detail: err?.message || "Upstream FastAPI proxy unreachable" },
      { status: 502 }
    );
  }
}

export async function GET(request, context) {
  return proxyRequest(request, context);
}

export async function POST(request, context) {
  return proxyRequest(request, context);
}

export async function PATCH(request, context) {
  return proxyRequest(request, context);
}

export async function PUT(request, context) {
  return proxyRequest(request, context);
}

export async function DELETE(request, context) {
  return proxyRequest(request, context);
}
