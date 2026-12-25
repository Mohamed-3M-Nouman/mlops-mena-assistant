"use client";

import React from "react";
import { CreditCard, FileCheck2, GitBranch, Users } from "lucide-react";
import { UI_COPY, WELCOME_PROMPT_CARDS } from "@/lib/constants";
import type { TopicId, UiLanguage } from "@/lib/types";
import { HexMotifs } from "./HexMotifs";

interface WelcomeHeroProps {
  mode?: "ai" | "no-llm";
  lang: UiLanguage;
  onSelectPrompt: (question: string, topicId: TopicId) => void;
}

const CARD_ICON: Record<string, React.ElementType> = {
  "fde-price": CreditCard,
  "devops-roadmap": GitBranch,
  "six-leaders": Users,
  "refund-policy": FileCheck2,
};

const ICON_ACCENT: Record<string, string> = {
  "fde-price": "bg-[#33cec0]/12 text-[var(--c-teal)]",
  "devops-roadmap": "bg-[#2cacd1]/12 text-[var(--c-cyan)]",
  "six-leaders": "bg-[#ec9723]/14 text-[var(--c-amber)]",
  "refund-policy": "bg-[#33cec0]/12 text-[var(--c-teal)]",
};

const TAG_STYLE: Record<"amber" | "cyan" | "teal", string> = {
  amber: "border-[#ec9723]/30 bg-[#ec9723]/10 text-[var(--c-amber)]",
  cyan: "border-[#2cacd1]/30 bg-[#2cacd1]/10 text-[var(--c-cyan)]",
  teal: "border-[#33cec0]/35 bg-[#33cec0]/12 text-[var(--c-teal)]",
};

export function WelcomeHero({ mode = "ai", lang, onSelectPrompt }: WelcomeHeroProps) {
  const copy = UI_COPY[lang];
  const isNoLlm = mode === "no-llm";
  const eyebrow = isNoLlm ? copy.noLlmEyebrow : copy.eyebrow;
  const heroSubtitle = isNoLlm ? copy.noLlmHeroSubtitle : copy.heroSubtitle;

  return (
    <section className="relative flex-1 flex flex-col items-center justify-start sm:justify-center px-3.5 sm:px-6 py-5 sm:py-12">
      {/* Clipped background layer so grid/hex motifs never push width while cards scroll cleanly */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden="true">
        <div className="absolute inset-0 hero-grid" />
        <HexMotifs />
      </div>

      <div className="relative z-10 w-full max-w-[760px] flex flex-col items-center text-center my-auto">
        {/* Eyebrow with Vertical Brand-Gradient Bar */}
        <div className="inline-flex items-center gap-2.5 mb-3 sm:mb-4">
          <span className="h-4 w-[3px] rounded-full brand-gradient" aria-hidden="true" />
          <span
            className={`text-xs font-semibold text-[var(--c-cyan)] ${
              lang === "en" ? "uppercase tracking-[0.18em]" : ""
            }`}
          >
            {eyebrow}
          </span>
        </div>

        {/* Hero Headline */}
        <h2 className="text-[22px] sm:text-4xl font-bold tracking-tight leading-[1.18] text-[var(--fg)] max-w-2xl">
          <span>{copy.heroPrefix}</span>
          <span className="brand-text brand-text-glow">{copy.heroHighlight}</span>
        </h2>

        {/* Concise Bilingual Subtitle */}
        <p className="mt-2.5 sm:mt-3.5 text-[13.5px] sm:text-[15.5px] leading-relaxed text-[var(--muted)] max-w-xl">
          {heroSubtitle}
        </p>

        {/* 2x2 Quick Prompt Card Grid */}
        <div className="mt-5 sm:mt-8 w-full grid grid-cols-1 sm:grid-cols-2 gap-2.5 sm:gap-3.5">
          {WELCOME_PROMPT_CARDS.map((card) => {
            const Icon = CARD_ICON[card.id] || CreditCard;
            return (
              <button
                key={card.id}
                type="button"
                onClick={() => onSelectPrompt(card.question, card.topicId)}
                className="card-elevated card-hover rounded-2xl p-3.5 sm:p-5 text-start flex flex-col gap-2.5 sm:gap-3.5 cursor-pointer"
              >
                <div className="w-full flex items-center justify-between gap-2">
                  <span
                    className={`h-9 w-9 rounded-xl flex items-center justify-center shrink-0 ${
                      ICON_ACCENT[card.id]
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                  </span>
                  <span
                    className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
                      TAG_STYLE[card.tagAccent]
                    } ${card.dir === "rtl" ? "font-arabic" : ""}`}
                  >
                    {card.tag}
                  </span>
                </div>

                <p
                  dir={card.dir}
                  className={`w-full text-[14px] sm:text-[14.5px] font-medium leading-relaxed text-[var(--fg)] ${
                    card.dir === "rtl" ? "font-arabic text-right" : "text-left"
                  }`}
                >
                  &ldquo;{card.question}&rdquo;
                </p>
              </button>
            );
          })}
        </div>
      </div>
    </section>
  );
}
