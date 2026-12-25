"use client";

import React from "react";
import { Moon, Plus, Send, Sun } from "lucide-react";
import { COMMUNITY_LINKS, UI_COPY } from "@/lib/constants";
import type { ThemeMode, UiLanguage } from "@/lib/types";
import { LogoMark } from "./LogoMark";

interface TopbarProps {
  mode?: "ai" | "no-llm";
  lang: UiLanguage;
  theme: ThemeMode;
  onNewChat: () => void;
  onToggleTheme: () => void;
  onToggleLang: () => void;
}

export function Topbar({
  mode = "ai",
  lang,
  theme,
  onNewChat,
  onToggleTheme,
  onToggleLang,
}: TopbarProps) {
  const copy = UI_COPY[lang];
  const title = mode === "no-llm" ? copy.noLlmAppTitle : copy.appTitle;

  return (
    <header className="sticky top-0 z-30 h-[54px] sm:h-[60px] shrink-0 border-b border-[var(--line)] bg-[var(--nav-bg)] backdrop-blur-md px-2.5 sm:px-5 flex items-center justify-between gap-1.5 sm:gap-2">
      {/* Start: Compact Logo (Mobile) + Title */}
      <div className="flex items-center gap-2 sm:gap-2.5 min-w-0">
        <div className="md:hidden shrink-0">
          <LogoMark size="sm" />
        </div>

        <h1 className="text-[13.5px] sm:text-[15.5px] font-bold text-[var(--fg)] truncate">
          {title}
        </h1>
      </div>

      {/* End: Mobile Quick Actions + Theme Toggle + Language Switcher */}
      <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
        <button
          type="button"
          onClick={onNewChat}
          title={copy.newChat}
          aria-label={copy.newChat}
          className="md:hidden btn-primary h-8 w-8 sm:h-9 sm:w-9 rounded-full flex items-center justify-center cursor-pointer"
        >
          <Plus className="h-4 w-4 stroke-[2.5]" />
        </button>

        {mode !== "no-llm" && (
          <a
            href={COMMUNITY_LINKS.telegram}
            target="_blank"
            rel="noopener noreferrer"
            title={copy.telegramBot}
            aria-label={copy.telegramBot}
            className="md:hidden h-8 w-8 sm:h-9 sm:w-9 rounded-full border border-[var(--line)] bg-[var(--surface)] text-[var(--c-cyan)] hover:border-[#2cacd1]/55 flex items-center justify-center transition-colors"
          >
            <Send className="h-3.5 w-3.5 sm:h-4 sm:w-4" />
          </a>
        )}

        <button
          type="button"
          onClick={onToggleTheme}
          aria-label={copy.toggleThemeLabel}
          title={copy.toggleThemeLabel}
          className="h-8 w-8 sm:h-9 sm:w-9 rounded-full border border-[var(--line)] bg-[var(--surface)] text-[var(--fg)] hover:border-[#2cacd1]/50 hover:text-[var(--c-cyan)] flex items-center justify-center transition-colors cursor-pointer"
        >
          {theme === "dark" ? (
            <Sun className="h-4 w-4 text-[#f5a623]" />
          ) : (
            <Moon className="h-4 w-4" />
          )}
        </button>

        <button
          type="button"
          onClick={onToggleLang}
          className={`h-8 sm:h-9 rounded-full border border-[var(--line)] bg-[var(--surface)] px-2.5 sm:px-3.5 text-[11.5px] sm:text-xs font-semibold text-[var(--fg)] hover:border-[#2cacd1]/50 hover:text-[var(--c-cyan)] transition-colors cursor-pointer ${
            lang === "en" ? "font-arabic" : ""
          }`}
        >
          {copy.switchLangLabel}
        </button>
      </div>
    </header>
  );
}
