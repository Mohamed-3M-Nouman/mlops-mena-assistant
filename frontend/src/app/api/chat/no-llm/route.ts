import { NextRequest, NextResponse } from "next/server";

const NO_LLM_BACKEND_API_URL = (
  process.env.NO_LLM_BACKEND_API_URL || "http://127.0.0.1:7861"
).replace(/\/+$/, "");

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  let body: { message?: unknown };
  try {
    body = await request.json();
  } catch {
    return NextResponse.json(
      { detail: "Invalid JSON payload." },
      { status: 400 }
    );
  }

  const rawMessage = typeof body?.message === "string" ? body.message.trim() : "";
  if (!rawMessage || rawMessage.length > 1200) {
    return NextResponse.json(
      { detail: "Message must be between 1 and 1200 characters." },
      { status: 422 }
    );
  }

  try {
    const upstream = await fetch(`${NO_LLM_BACKEND_API_URL}/api/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify({ message: rawMessage }),
      cache: "no-store",
      signal: AbortSignal.timeout(25_000),
    });

    const text = await upstream.text();
    let parsed: Record<string, unknown>;
    try {
      parsed = JSON.parse(text);
    } catch {
      parsed = {
        detail: "Unexpected response from No-LLM backend. Please try again in a moment.",
      };
    }

    return NextResponse.json(parsed, { status: upstream.status });
  } catch {
    return NextResponse.json(
      {
        detail:
          "Could not reach the MLOps MENA No-LLM backend right now (it may be waking up). Please try again shortly.",
      },
      { status: 503 }
    );
  }
}
