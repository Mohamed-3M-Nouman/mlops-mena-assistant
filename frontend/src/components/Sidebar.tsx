"use client";

import React from "react";
import { Plus, Send, X } from "lucide-react";
import { COMMUNITY_LINKS, UI_COPY } from "@/lib/constants";
import type { HealthApiResponse, UiLanguage } from "@/lib/types";
import { LogoMark } from "./LogoMark";

interface SidebarProps {
  lang: UiLanguage;
  health: HealthApiResponse | null;
  healthState: "checking" | "online" | "offline";
  desktopCollapsed: boolean;
  mobileOpen: boolean;
  onCloseMobile: () => void;
  onNewChat: () => void;
}

export function Sidebar({
  lang,
  health,
  healthState,
  desktopCollapsed,
  mobileOpen,
  onCloseMobile,
  onNewChat,
}: SidebarProps) {
  const copy = UI_COPY[lang];
  const chunksCount = health?.chunks_indexed ?? 35;

  const sidebarContent = (
    <div className="flex h-full flex-col bg-[var(--bg-alt)] border-e border-[var(--line)]">
      {/* Brand header */}
      <div className="flex items-center justify-between px-4 pt-5 pb-4">
        <a
          href={COMMUNITY_LINKS.website}
          target="_blank"
          rel="noopener noreferrer"
          className="flex items-center gap-3 min-w-0 group"
        >
          <LogoMark size="md" />
          <div className="min-w-0">
            <div className="text-[15px] font-bold leading-tight text-[var(--fg)] tracking-tight truncate group-hover:text-[var(--c-cyan)] transition-colors">
              MLOps MENA
            </div>
            <div className="text-[10.5px] font-semibold uppercase tracking-[0.16em] text-[var(--muted)] mt-0.5">
              {copy.communitySub}
            </div>
          </div>
        </a>

        <button
          type="button"
          onClick={onCloseMobile}
          aria-label={copy.closeMenuLabel}
          className="md:hidden h-8 w-8 rounded-full border border-[var(--line)] bg-[var(--surface)] text-[var(--muted)] hover:text-[var(--fg)] flex items-center justify-center cursor-pointer"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Primary Gradient Pill CTA: + New Chat */}
      <div className="px-4">
        <button
          type="button"
          onClick={() => {
            onNewChat();
            onCloseMobile();
          }}
          className="btn-primary w-full rounded-full py-2.5 px-4 text-sm flex items-center justify-center gap-2 cursor-pointer"
        >
          <Plus className="h-4 w-4 stroke-[2.5]" />
          <span>{copy.newChat}</span>
        </button>
      </div>

      {/* Clean breathing space */}
      <div className="flex-1" />

      {/* Compact Live Knowledge Base Status Card */}
      <div className="p-3.5">
        <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-3.5 shadow-2xs space-y-2.5">
          <div className="flex items-center gap-2 text-xs font-semibold text-[var(--fg)]">
            <span
              className={`h-2 w-2 rounded-full shrink-0 ${
                healthState === "online"
                  ? "live-dot"
                  : healthState === "checking"
                    ? "bg-[#ec9723]"
                    : "bg-rose-500"
              }`}
            />
            <span className="truncate">
              {healthState === "online"
                ? `${copy.onlineLabel} · ${chunksCount} ${copy.chunksIndexedSuffix}`
                : healthState === "checking"
                  ? copy.checkingLabel
                  : copy.reconnectingLabel}
            </span>
          </div>

          <div>
            <span className="inline-flex items-center rounded-full border border-[#2cacd1]/30 bg-[#2cacd1]/10 px-2.5 py-0.5 text-[11px] font-medium text-[var(--c-cyan)]">
              {copy.groundedBadge}
            </span>
          </div>

          <a
            href={COMMUNITY_LINKS.telegram}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--c-cyan)] hover:underline underline-offset-2"
          >
            <Send className="h-3.5 w-3.5" />
            <span>{copy.telegramBot}</span>
          </a>
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Collapsible Sidebar */}
      <aside
        className={`hidden md:block shrink-0 h-full transition-[width] duration-200 ease-out overflow-hidden ${
          desktopCollapsed ? "w-0" : "w-[252px]"
        }`}
      >
        <div className="w-[252px] h-full">{sidebarContent}</div>
      </aside>

      {/* Mobile Slide-Over Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div
            className="fixed inset-0 bg-[#050d1f]/55 backdrop-blur-xs"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <div className="relative z-10 w-[264px] max-w-[85vw] h-full shadow-2xl">
            {sidebarContent}
          </div>
        </div>
      )}
    </>
  );
}
