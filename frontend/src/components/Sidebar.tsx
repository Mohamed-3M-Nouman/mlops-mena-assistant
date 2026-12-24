"use client";

import React from "react";
import {
  BookOpen,
  GitBranch,
  GraduationCap,
  Plus,
  Send,
  Users,
  X,
} from "lucide-react";
import { COMMUNITY_LINKS, KNOWLEDGE_TOPICS, UI_COPY } from "@/lib/constants";
import type { HealthApiResponse, TopicId, UiLanguage } from "@/lib/types";
import { LogoMark } from "./LogoMark";

interface SidebarProps {
  lang: UiLanguage;
  activeTopic: TopicId | null;
  health: HealthApiResponse | null;
  healthState: "checking" | "online" | "offline";
  desktopCollapsed: boolean;
  mobileOpen: boolean;
  onCloseMobile: () => void;
  onNewChat: () => void;
  onSelectTopic: (topicId: TopicId, prompt: string) => void;
}

const TOPIC_ICON: Record<TopicId, React.ElementType> = {
  academy: GraduationCap,
  roadmaps: GitBranch,
  clubs: BookOpen,
  team: Users,
};

const TOPIC_BADGE_CLASS: Record<"teal" | "cyan" | "amber" | "violet", string> = {
  teal: "bg-[#33cec0]/12 text-[var(--c-teal)]",
  cyan: "bg-[#2cacd1]/12 text-[var(--c-cyan)]",
  amber: "bg-[#ec9723]/14 text-[var(--c-amber)]",
  violet: "bg-[#5b37d4]/12 dark:bg-[#a78bfa]/15 text-[var(--c-violet)]",
};

export function Sidebar({
  lang,
  activeTopic,
  health,
  healthState,
  desktopCollapsed,
  mobileOpen,
  onCloseMobile,
  onNewChat,
  onSelectTopic,
}: SidebarProps) {
  const copy = UI_COPY[lang];
  const chunksCount = health?.chunks_indexed ?? 48;

  const sidebarContent = (
    <div className="flex h-full flex-col bg-[var(--bg-alt)] border-e border-[var(--line)]">
      {/* Brand header */}
      <div className="flex items-center justify-between px-4 pt-4 pb-3">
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
      <div className="px-4 pb-4">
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

      {/* Knowledge Topics */}
      <div className="flex-1 overflow-y-auto px-3 pb-3">
        <div
          className={`px-2 pb-2 text-[11px] font-semibold text-[var(--muted)] ${
            lang === "en" ? "uppercase tracking-[0.14em]" : ""
          }`}
        >
          {copy.topicsHeading}
        </div>

        <nav className="space-y-1.5" aria-label={copy.topicsHeading}>
          {KNOWLEDGE_TOPICS.map((topic) => {
            const Icon = TOPIC_ICON[topic.id];
            const isActive = activeTopic === topic.id;
            const label = lang === "ar" ? topic.labelAr : topic.labelEn;
            const prompt = lang === "ar" ? topic.promptAr : topic.promptEn;

            return (
              <button
                key={topic.id}
                type="button"
                onClick={() => {
                  onSelectTopic(topic.id, prompt);
                  onCloseMobile();
                }}
                className={`w-full flex items-center gap-3 rounded-xl px-2.5 py-2 text-start text-[13.5px] font-medium transition-all cursor-pointer border ${
                  isActive
                    ? "bg-[var(--surface)] border-[#2cacd1]/45 text-[var(--c-cyan)] shadow-xs"
                    : "bg-transparent border-transparent text-[var(--body)] hover:bg-[var(--surface)] hover:border-[var(--line)] hover:text-[var(--fg)]"
                }`}
              >
                <span
                  className={`h-8 w-8 rounded-lg shrink-0 flex items-center justify-center ${TOPIC_BADGE_CLASS[topic.accent]}`}
                >
                  <Icon className="h-4 w-4" />
                </span>
                <span className="truncate">{label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Live Knowledge Base Status Card + Spaced Community Links */}
      <div className="p-3 pt-2 space-y-3">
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

        {/* Fixed QA Finding #1: Clean horizontal spacing & separator between links */}
        <div
          dir="ltr"
          className="flex flex-wrap items-center justify-center gap-x-2 gap-y-1 px-1 text-[11.5px] text-[var(--muted)]"
        >
          <a
            href={COMMUNITY_LINKS.website}
            target="_blank"
            rel="noopener noreferrer"
            className="hover:text-[var(--c-cyan)] transition-colors"
          >
            mlopsmena.com
          </a>
          <span aria-hidden="true" className="opacity-50">
            ·
          </span>
          <a
            href={`mailto:${COMMUNITY_LINKS.email}`}
            className="hover:text-[var(--c-cyan)] transition-colors"
          >
            {COMMUNITY_LINKS.email}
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
          desktopCollapsed ? "w-0" : "w-[276px]"
        }`}
      >
        <div className="w-[276px] h-full">{sidebarContent}</div>
      </aside>

      {/* Mobile Slide-Over Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div
            className="fixed inset-0 bg-[#050d1f]/55 backdrop-blur-xs"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <div className="relative z-10 w-[286px] max-w-[85vw] h-full shadow-2xl">
            {sidebarContent}
          </div>
        </div>
      )}
    </>
  );
}
