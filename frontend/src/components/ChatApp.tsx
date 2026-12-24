"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { MOBILE_QUICK_CHIPS, UI_COPY } from "@/lib/constants";
import { isArabicText } from "@/lib/markdown";
import type {
  ChatApiResponse,
  ChatMessage,
  HealthApiResponse,
  ThemeMode,
  TopicId,
  UiLanguage,
} from "@/lib/types";
import { Composer } from "./Composer";
import { MessageBubble } from "./MessageBubble";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";
import { WelcomeHero } from "./WelcomeHero";

export function ChatApp() {
  const [lang, setLang] = useState<UiLanguage>("en");
  const [theme, setTheme] = useState<ThemeMode>("light");
  const [desktopCollapsed, setDesktopCollapsed] = useState(false);
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);
  const [activeTopic, setActiveTopic] = useState<TopicId | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputValue, setInputValue] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [health, setHealth] = useState<HealthApiResponse | null>(null);
  const [healthState, setHealthState] = useState<"checking" | "online" | "offline">("checking");

  const scrollEndRef = useRef<HTMLDivElement>(null);

  // Sync persisted theme & language on mount
  useEffect(() => {
    try {
      const savedTheme = localStorage.getItem("mlops_mena_theme");
      if (savedTheme === "dark" || savedTheme === "light") {
        setTheme(savedTheme);
      }
      const savedLang = localStorage.getItem("mlops_mena_lang");
      if (savedLang === "ar" || savedLang === "en") {
        setLang(savedLang);
      }
    } catch {
      // Ignore storage access errors
    }
  }, []);

  // Apply theme class to <html>
  useEffect(() => {
    const root = document.documentElement;
    if (theme === "dark") {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
    try {
      localStorage.setItem("mlops_mena_theme", theme);
    } catch {
      // Ignore
    }
  }, [theme]);

  // Apply language & RTL/LTR direction to <html>
  useEffect(() => {
    const root = document.documentElement;
    root.lang = lang;
    root.dir = lang === "ar" ? "rtl" : "ltr";
    try {
      localStorage.setItem("mlops_mena_lang", lang);
    } catch {
      // Ignore
    }
  }, [lang]);

  // Fetch /api/health on mount
  useEffect(() => {
    let active = true;
    async function loadHealth() {
      try {
        const res = await fetch("/api/health", { cache: "no-store" });
        if (!res.ok) throw new Error("unhealthy");
        const data: HealthApiResponse = await res.json();
        if (active) {
          setHealth(data);
          setHealthState("online");
        }
      } catch {
        if (active) setHealthState("offline");
      }
    }
    loadHealth();
    return () => {
      active = false;
    };
  }, []);

  // Auto-scroll to latest message
  useEffect(() => {
    scrollEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  const sendQuestion = useCallback(
    async (rawQuestion: string, topicId?: TopicId) => {
      const q = rawQuestion.trim();
      if (!q || isSending) return;

      if (topicId) setActiveTopic(topicId);

      const qIsRtl = isArabicText(q);
      const userId = `u-${Date.now()}`;
      const loadingId = `a-loading-${Date.now()}`;
      const copy = UI_COPY[lang];

      setMessages((prev) => [
        ...prev,
        { id: userId, role: "user", content: q, isRtl: qIsRtl },
        {
          id: loadingId,
          role: "assistant",
          content: qIsRtl ? copy.searchingAr : copy.searchingEn,
          isRtl: qIsRtl,
          isLoading: true,
        },
      ]);
      setInputValue("");
      setIsSending(true);

      try {
        const resp = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: q }),
        });

        const data = (await resp.json()) as ChatApiResponse & {
          detail?: string;
          error?: string;
        };

        if (!resp.ok) {
          const errText =
            data.detail || data.error || (qIsRtl ? copy.networkErrorAr : copy.networkErrorEn);
          setMessages((prev) =>
            prev.map((m) =>
              m.id === loadingId
                ? {
                    id: `a-err-${Date.now()}`,
                    role: "assistant",
                    content: errText,
                    isRtl: isArabicText(errText),
                    isError: true,
                  }
                : m
            )
          );
        } else {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === loadingId
                ? {
                    id: `a-${Date.now()}`,
                    role: "assistant",
                    content: data.answer,
                    isRtl:
                      typeof data.is_rtl === "boolean"
                        ? data.is_rtl
                        : isArabicText(data.answer),
                    citations: data.citations || [],
                    provider: data.provider || "rag",
                    latencyMs: data.latency_ms ?? 0,
                  }
                : m
            )
          );
        }
      } catch {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === loadingId
              ? {
                  id: `a-err-${Date.now()}`,
                  role: "assistant",
                  content: qIsRtl ? copy.networkErrorAr : copy.networkErrorEn,
                  isRtl: qIsRtl,
                  isError: true,
                }
              : m
          )
        );
      } finally {
        setIsSending(false);
      }
    },
    [isSending, lang]
  );

  function handleNewChat() {
    setMessages([]);
    setActiveTopic(null);
    setInputValue("");
  }

  return (
    <div className="flex h-[100dvh] w-full overflow-hidden ambient-canvas">
      {/* Collapsible Sidebar (Desktop) + Slide-Over Drawer (Mobile) */}
      <Sidebar
        lang={lang}
        activeTopic={activeTopic}
        health={health}
        healthState={healthState}
        desktopCollapsed={desktopCollapsed}
        mobileOpen={mobileDrawerOpen}
        onCloseMobile={() => setMobileDrawerOpen(false)}
        onNewChat={handleNewChat}
        onSelectTopic={(topicId, prompt) => sendQuestion(prompt, topicId)}
      />

      {/* Main Chat Workspace */}
      <div className="flex-1 flex flex-col min-w-0 h-full overflow-hidden">
        <Topbar
          lang={lang}
          theme={theme}
          health={health}
          healthState={healthState}
          onToggleDesktopSidebar={() => setDesktopCollapsed((c) => !c)}
          onOpenMobileDrawer={() => setMobileDrawerOpen(true)}
          onToggleTheme={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
          onToggleLang={() => setLang((l) => (l === "en" ? "ar" : "en"))}
        />

        {/* Mobile Horizontal Swipeable Quick Chips (QA Fix #3: explicit dir per chip) */}
        <div
          className="md:hidden shrink-0 border-b border-[var(--line)] bg-[var(--bg-alt)]/65 px-3 py-2 flex items-center gap-2 overflow-x-auto no-scrollbar"
          aria-label="Quick sample prompts"
        >
          {MOBILE_QUICK_CHIPS.map((chip) => (
            <button
              key={chip.id}
              type="button"
              disabled={isSending}
              dir={chip.dir}
              onClick={() => sendQuestion(chip.question)}
              className={`shrink-0 inline-flex items-center gap-1.5 rounded-full border border-[var(--line)] bg-[var(--surface)] px-3 py-1 text-xs font-medium text-[var(--fg)] hover:border-[#2cacd1]/50 transition-colors cursor-pointer disabled:opacity-50 ${
                chip.dir === "rtl" ? "font-arabic" : ""
              }`}
            >
              <span className="text-[var(--c-cyan)] font-semibold">{chip.tag}</span>
              <span className="opacity-45" aria-hidden="true">
                ·
              </span>
              <span>{chip.shortLabel}</span>
            </button>
          ))}
        </div>

        {/* Scrollable Workspace: Welcome Hero OR Active Conversation Stream */}
        <main className="flex-1 overflow-y-auto flex flex-col" role="log" aria-live="polite">
          {messages.length === 0 ? (
            <WelcomeHero
              lang={lang}
              onSelectPrompt={(q, topicId) => sendQuestion(q, topicId)}
            />
          ) : (
            <div className="mx-auto w-full max-w-[820px] px-3 sm:px-6 py-5 sm:py-7 space-y-5">
              {messages.map((msg) => (
                <MessageBubble key={msg.id} message={msg} />
              ))}
              <div ref={scrollEndRef} />
            </div>
          )}
        </main>

        {/* Bottom Docked Bilingual Composer */}
        <Composer
          lang={lang}
          value={inputValue}
          disabled={isSending}
          showFollowUps={messages.length > 0}
          onChange={setInputValue}
          onSubmit={(q) => sendQuestion(q)}
        />
      </div>
    </div>
  );
}
