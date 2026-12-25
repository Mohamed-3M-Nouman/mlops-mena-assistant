import { NextResponse } from "next/server";

const NO_LLM_BACKEND_API_URL = (
  process.env.NO_LLM_BACKEND_API_URL || "http://127.0.0.1:7861"
).replace(/\/+$/, "");

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    const upstream = await fetch(`${NO_LLM_BACKEND_API_URL}/health`, {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal: AbortSignal.timeout(12_000),
    });

    if (!upstream.ok) {
      return NextResponse.json(
        { status: "degraded", error: `Upstream health returned ${upstream.status}` },
        { status: upstream.status }
      );
    }

    const data = await upstream.json();
    return NextResponse.json(data, { status: 200 });
  } catch {
    return NextResponse.json(
      { status: "offline", error: "Unable to reach MLOps MENA No-LLM backend." },
      { status: 503 }
    );
  }
}
