"use client";

import React, { useEffect, useRef } from "react";
import { ArrowRight } from "lucide-react";
import { COMMUNITY_LINKS, FOLLOW_UP_CHIPS, UI_COPY } from "@/lib/constants";
import { isArabicText } from "@/lib/markdown";
import type { UiLanguage } from "@/lib/types";

interface ComposerProps {
  lang: UiLanguage;
  value: string;
  disabled: boolean;
  showFollowUps: boolean;
  onChange: (next: string) => void;
  onSubmit: (question: string) => void;
}

export function Composer({
  lang,
  value,
  disabled,
  showFollowUps,
  onChange,
  onSubmit,
}: ComposerProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const copy = UI_COPY[lang];
  const followUps = FOLLOW_UP_CHIPS[lang];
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
    <div className="shrink-0 px-3 sm:px-6 pt-2 pb-3 bg-gradient-to-t from-[var(--bg)] via-[var(--bg)] to-transparent">
      <div className="mx-auto w-full max-w-[820px]">
        {/* Optional Follow-Up Chips in Active Chat (Desktop/Tablet) */}
        {showFollowUps && (
          <div className="hidden sm:flex flex-wrap items-center gap-2 mb-2.5">
            {followUps.map((chip) => (
              <button
                key={chip.label}
                type="button"
                disabled={disabled}
                dir={chip.dir}
                onClick={() => onSubmit(chip.question)}
                className={`rounded-full border border-[var(--line)] bg-[var(--surface)] px-3 py-1 text-xs font-medium text-[var(--body)] hover:border-[#2cacd1]/50 hover:text-[var(--c-cyan)] transition-colors cursor-pointer disabled:opacity-50 ${
                  chip.dir === "rtl" ? "font-arabic" : ""
                }`}
              >
                {chip.label}
              </button>
            ))}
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
            className={`flex-1 bg-transparent text-[14.5px] sm:text-[15px] leading-relaxed text-[var(--fg)] placeholder:text-[var(--faint)] resize-none outline-none py-2 max-h-[128px] ${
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
