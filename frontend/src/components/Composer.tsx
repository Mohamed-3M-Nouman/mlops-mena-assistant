"use client";

import React, { useEffect, useRef } from "react";
import {
  ArrowRight,
  BookOpen,
  GitBranch,
  GraduationCap,
  Users,
} from "lucide-react";
import { COMMUNITY_LINKS, KNOWLEDGE_TOPICS, UI_COPY } from "@/lib/constants";
import { isArabicText } from "@/lib/markdown";
import type { TopicId, UiLanguage } from "@/lib/types";

interface ComposerProps {
  lang: UiLanguage;
  value: string;
  disabled: boolean;
  showTopics: boolean;
  activeTopic: TopicId | null;
  onChange: (next: string) => void;
  onSubmit: (question: string) => void;
  onSelectTopic: (topicId: TopicId, prompt: string) => void;
}

const TOPIC_ICON: Record<TopicId, React.ElementType> = {
  academy: GraduationCap,
  roadmaps: GitBranch,
  clubs: BookOpen,
  team: Users,
};

const TOPIC_ICON_CLASS: Record<"teal" | "cyan" | "amber" | "violet", string> = {
  teal: "text-[var(--c-teal)]",
  cyan: "text-[var(--c-cyan)]",
  amber: "text-[var(--c-amber)]",
  violet: "text-[var(--c-violet)]",
};

export function Composer({
  lang,
  value,
  disabled,
  showTopics,
  activeTopic,
  onChange,
  onSubmit,
  onSelectTopic,
}: ComposerProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const copy = UI_COPY[lang];
  const inputIsRtl = value.trim() ? isArabicText(value) : lang === "ar";

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    const nextHeight = Math.min(el.scrollHeight, 128);
    el.style.height = `${nextHeight}px`;
    el.style.overflowY = el.scrollHeight > 128 ? "auto" : "hidden";
  }, [value]);

  function handleFormSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    onSubmit(trimmed);
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      const trimmed = value.trim();
      if (!trimmed || disabled) return;
      onSubmit(trimmed);
    }
  }

  return (
    <div className="shrink-0 px-2.5 sm:px-6 pt-1.5 sm:pt-2 pb-[max(0.75rem,env(safe-area-inset-bottom))] bg-gradient-to-t from-[var(--bg)] via-[var(--bg)] to-transparent">
      <div className="mx-auto w-full max-w-[820px]">
        {/* Knowledge Topic Pills (moved from Sidebar to area #3) */}
        {showTopics && (
          <div
            className="flex items-center gap-2 mb-2.5 overflow-x-auto sm:flex-wrap no-scrollbar"
            aria-label={copy.topicsHeading}
          >
            {KNOWLEDGE_TOPICS.map((topic) => {
              const Icon = TOPIC_ICON[topic.id];
              const isActive = activeTopic === topic.id;
              const label = lang === "ar" ? topic.labelAr : topic.labelEn;
              const prompt = lang === "ar" ? topic.promptAr : topic.promptEn;

              return (
                <button
                  key={topic.id}
                  type="button"
                  disabled={disabled}
                  onClick={() => onSelectTopic(topic.id, prompt)}
                  className={`shrink-0 inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition-all cursor-pointer disabled:opacity-50 ${
                    isActive
                      ? "bg-[var(--surface)] border-[#2cacd1]/55 text-[var(--c-cyan)] shadow-2xs"
                      : "bg-[var(--surface)] border-[var(--line)] text-[var(--body)] hover:border-[#2cacd1]/45 hover:text-[var(--fg)]"
                  } ${lang === "ar" ? "font-arabic" : ""}`}
                >
                  <Icon className={`h-3.5 w-3.5 shrink-0 ${TOPIC_ICON_CLASS[topic.accent]}`} />
                  <span>{label}</span>
                </button>
              );
            })}
          </div>
        )}

        {/* Floating Rounded Bilingual Composer */}
        <form
          onSubmit={handleFormSubmit}
          className="card-elevated rounded-[20px] border border-[var(--line-strong)] focus-within:border-[#2cacd1] focus-within:ring-2 focus-within:ring-[#2cacd1]/20 transition-all p-2 ps-3.5 flex items-end gap-2"
        >
          <textarea
            ref={textareaRef}
            rows={1}
            value={value}
            dir={inputIsRtl ? "rtl" : "ltr"}
            onChange={(e) => onChange(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={copy.inputPlaceholder}
            aria-label={copy.inputPlaceholder}
            maxLength={1200}
            className={`flex-1 bg-transparent text-[16px] sm:text-[15px] leading-relaxed text-[var(--fg)] placeholder:text-[var(--faint)] resize-none outline-none py-2 max-h-[128px] ${
              inputIsRtl ? "font-arabic" : ""
            }`}
          />

          <button
            type="submit"
            disabled={disabled || !value.trim()}
            aria-label={copy.send}
            className="btn-primary shrink-0 h-10 w-10 sm:w-auto sm:px-5 rounded-full text-sm flex items-center justify-center gap-1.5 cursor-pointer"
          >
            <span className="hidden sm:inline">{copy.send}</span>
            <ArrowRight className="h-4 w-4 stroke-[2.3] rtl:-scale-x-100" />
          </button>
        </form>

        {/* Quiet Single-Line Footer */}
        <footer className="mt-2.5 flex flex-wrap items-center justify-center gap-x-2 gap-y-0.5 text-[11.5px] text-[var(--muted)] text-center">
          <span className="hidden sm:inline">{copy.footerBrand}</span>
          <span className="hidden sm:inline opacity-50" aria-hidden="true">
            ·
          </span>
          <a
            href={COMMUNITY_LINKS.website}
            target="_blank"
            rel="noopener noreferrer"
            className="hover:text-[var(--c-cyan)] transition-colors"
          >
            mlopsmena.com
          </a>
          <span className="hidden sm:inline opacity-50" aria-hidden="true">
            ·
          </span>
          <a
            href={`mailto:${COMMUNITY_LINKS.email}`}
            className="hidden sm:inline hover:text-[var(--c-cyan)] transition-colors"
          >
            {COMMUNITY_LINKS.email}
          </a>
        </footer>
      </div>
    </div>
  );
}
