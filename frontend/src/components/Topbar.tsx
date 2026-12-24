"use client";

import React from "react";
import { Menu, Moon, PanelLeft, Sun } from "lucide-react";
import { UI_COPY } from "@/lib/constants";
import type { HealthApiResponse, ThemeMode, UiLanguage } from "@/lib/types";
import { LogoMark } from "./LogoMark";

interface TopbarProps {
  lang: UiLanguage;
  theme: ThemeMode;
  health: HealthApiResponse | null;
  healthState: "checking" | "online" | "offline";
  onToggleDesktopSidebar: () => void;
  onOpenMobileDrawer: () => void;
  onToggleTheme: () => void;
  onToggleLang: () => void;
}

export function Topbar({
  lang,
  theme,
  health,
  healthState,
  onToggleDesktopSidebar,
  onOpenMobileDrawer,
  onToggleTheme,
  onToggleLang,
}: TopbarProps) {
  const copy = UI_COPY[lang];
  const chunksCount = health?.chunks_indexed ?? 48;

  return (
    <header className="sticky top-0 z-30 h-[60px] shrink-0 border-b border-[var(--line)] bg-[var(--nav-bg)] backdrop-blur-md px-3 sm:px-5 flex items-center justify-between gap-2">
      {/* Start: Sidebar toggle + Title */}
      <div className="flex items-center gap-2.5 min-w-0">
        {/* Mobile Hamburger */}
        <button
          type="button"
          onClick={onOpenMobileDrawer}
          aria-label={copy.toggleSidebarLabel}
          className="md:hidden h-9 w-9 shrink-0 rounded-full border border-[var(--line)] bg-[var(--surface)] text-[var(--fg)] hover:border-[#2cacd1]/50 flex items-center justify-center transition-colors cursor-pointer"
        >
          <Menu className="h-4 w-4" />
        </button>

        {/* Desktop Sidebar Toggle */}
        <button
          type="button"
          onClick={onToggleDesktopSidebar}
          aria-label={copy.toggleSidebarLabel}
          className="hidden md:flex h-9 w-9 shrink-0 rounded-full border border-[var(--line)] bg-[var(--surface)] text-[var(--muted)] hover:text-[var(--fg)] hover:border-[#2cacd1]/50 items-center justify-center transition-colors cursor-pointer"
        >
          <PanelLeft className="h-4 w-4 rtl:-scale-x-100" />
        </button>

        {/* Compact Logo on Mobile */}
        <div className="md:hidden shrink-0">
          <LogoMark size="sm" />
        </div>

        <div className="flex items-center gap-2 min-w-0">
          <h1 className="text-[14.5px] sm:text-[15.5px] font-bold text-[var(--fg)] truncate">
            {copy.appTitle}
          </h1>
          {/* Compact Online dot on Mobile */}
          <span
            className={`md:hidden h-2 w-2 rounded-full shrink-0 ${
              healthState === "online"
                ? "live-dot"
                : healthState === "checking"
                  ? "bg-[#ec9723]"
                  : "bg-rose-500"
            }`}
            title={
              healthState === "online"
                ? `${copy.onlineLabel} · ${chunksCount} ${copy.chunksSuffix}`
                : copy.checkingLabel
            }
          />
        </div>
      </div>

      {/* End: Live Pill (Desktop) + Theme Toggle + Language Switcher */}
      <div className="flex items-center gap-2 shrink-0">
        <div
          className="hidden sm:inline-flex items-center gap-2 rounded-full border border-[var(--line)] bg-[var(--surface)] px-3 py-1.5 text-xs font-medium text-[var(--body)]"
          aria-live="polite"
        >
          <span
            className={`h-2 w-2 rounded-full shrink-0 ${
              healthState === "online"
                ? "live-dot"
                : healthState === "checking"
                  ? "bg-[#ec9723]"
                  : "bg-rose-500"
            }`}
          />
          <span>
            {healthState === "online"
              ? `${copy.onlineLabel} · ${chunksCount} ${copy.chunksSuffix}`
              : healthState === "checking"
                ? copy.checkingLabel
                : copy.reconnectingLabel}
          </span>
        </div>

        <button
          type="button"
          onClick={onToggleTheme}
          aria-label={copy.toggleThemeLabel}
          title={copy.toggleThemeLabel}
          className="h-9 w-9 rounded-full border border-[var(--line)] bg-[var(--surface)] text-[var(--fg)] hover:border-[#2cacd1]/50 hover:text-[var(--c-cyan)] flex items-center justify-center transition-colors cursor-pointer"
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
          className={`h-9 rounded-full border border-[var(--line)] bg-[var(--surface)] px-3.5 text-xs font-semibold text-[var(--fg)] hover:border-[#2cacd1]/50 hover:text-[var(--c-cyan)] transition-colors cursor-pointer ${
            lang === "en" ? "font-arabic" : ""
          }`}
        >
          {copy.switchLangLabel}
        </button>
      </div>
    </header>
  );
}
