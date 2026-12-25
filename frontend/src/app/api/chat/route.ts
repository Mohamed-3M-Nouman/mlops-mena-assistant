import { NextRequest, NextResponse } from "next/server";

const BACKEND_API_URL = (
  process.env.BACKEND_API_URL || "http://127.0.0.1:7860"
).replace(/\/+$/, "");

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  let body: { message?: unknown; history?: unknown };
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

  const safeHistory: Array<{ role: "user" | "assistant"; content: string }> = [];
  if (Array.isArray(body?.history)) {
    for (const item of body.history.slice(-6)) {
      if (!item || typeof item !== "object") continue;
      const role = (item as { role?: unknown }).role;
      const content = (item as { content?: unknown }).content;
      if (
        (role === "user" || role === "assistant") &&
        typeof content === "string" &&
        content.trim()
      ) {
        safeHistory.push({ role, content: content.trim().slice(0, 1200) });
      }
    }
  }

  try {
    const upstream = await fetch(`${BACKEND_API_URL}/api/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify({ message: rawMessage, history: safeHistory }),
      cache: "no-store",
      signal: AbortSignal.timeout(45_000),
    });

    const text = await upstream.text();
    let parsed: Record<string, unknown>;
    try {
      parsed = JSON.parse(text);
    } catch {
      parsed = {
        detail: "Unexpected response from RAG backend. Please try again in a moment.",
      };
    }

    return NextResponse.json(parsed, { status: upstream.status });
  } catch {
    return NextResponse.json(
      {
        detail:
          "Could not reach the MLOps MENA RAG backend right now (it may be waking up). Please try again shortly.",
      },
      { status: 503 }
    );
  }
}
