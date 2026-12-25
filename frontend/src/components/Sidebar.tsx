"use client";

import React from "react";
import { Plus, Send } from "lucide-react";
import { COMMUNITY_LINKS, UI_COPY } from "@/lib/constants";
import type { HealthApiResponse, UiLanguage } from "@/lib/types";
import { LogoMark } from "./LogoMark";

interface SidebarProps {
  mode?: "ai" | "no-llm";
  lang: UiLanguage;
  health: HealthApiResponse | null;
  healthState: "checking" | "online" | "offline";
  onNewChat: () => void;
}

export function Sidebar({ mode = "ai", lang, health, healthState, onNewChat }: SidebarProps) {
  const copy = UI_COPY[lang];
  const chunksCount = health?.chunks_indexed ?? 35;

  const statusTooltip =
    healthState === "online"
      ? `${copy.onlineLabel} · ${chunksCount} ${copy.chunksIndexedSuffix}`
      : healthState === "checking"
        ? copy.checkingLabel
        : copy.reconnectingLabel;

  return (
    <aside
      className="hidden md:flex w-[68px] shrink-0 h-full flex-col items-center justify-between py-4 bg-[var(--bg-alt)] border-e border-[var(--line)]"
      aria-label={copy.appTitle}
    >
      {/* Top group: Logo + New Chat */}
      <div className="flex flex-col items-center gap-3">
        <a
          href={COMMUNITY_LINKS.website}
          target="_blank"
          rel="noopener noreferrer"
          title="MLOps MENA"
          aria-label="MLOps MENA"
          className="hover:opacity-90 transition-opacity"
        >
          <LogoMark size="md" />
        </a>

        <button
          type="button"
          onClick={onNewChat}
          title={copy.newChat}
          aria-label={copy.newChat}
          className="btn-primary h-10 w-10 rounded-full flex items-center justify-center cursor-pointer"
        >
          <Plus className="h-4 w-4 stroke-[2.5]" />
        </button>
      </div>

      {/* Bottom group: Telegram Bot + Live Status Indicator */}
      <div className="flex flex-col items-center gap-3">
        {mode !== "no-llm" && (
          <a
            href={COMMUNITY_LINKS.telegram}
            target="_blank"
            rel="noopener noreferrer"
            title={copy.telegramBot}
            aria-label={copy.telegramBot}
            className="h-9 w-9 rounded-full border border-[var(--line)] bg-[var(--surface)] text-[var(--c-cyan)] hover:border-[#2cacd1]/55 flex items-center justify-center transition-colors"
          >
            <Send className="h-4 w-4" />
          </a>
        )}

        <div
          title={statusTooltip}
          aria-label={statusTooltip}
          className="h-9 w-9 rounded-full border border-[var(--line)] bg-[var(--surface)] flex items-center justify-center"
        >
          <span
            className={`h-2.5 w-2.5 rounded-full ${
              healthState === "online"
                ? "live-dot"
                : healthState === "checking"
                  ? "bg-[#ec9723]"
                  : "bg-rose-500"
            }`}
          />
        </div>
      </div>
    </aside>
  );
}
