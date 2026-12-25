"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { UI_COPY } from "@/lib/constants";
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

export type AssistantMode = "ai" | "no-llm";

export function ChatApp({ mode = "ai" }: { mode?: AssistantMode } = {}) {
  const isNoLlm = mode === "no-llm";
  const healthEndpoint = isNoLlm ? "/api/health/no-llm" : "/api/health";
  const chatEndpoint = isNoLlm ? "/api/chat/no-llm" : "/api/chat";

  const [lang, setLang] = useState<UiLanguage>("en");
  const [theme, setTheme] = useState<ThemeMode>("light");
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

  // Fetch health endpoint on mount
  useEffect(() => {
    let active = true;
    async function loadHealth() {
      try {
        const res = await fetch(healthEndpoint, { cache: "no-store" });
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
  }, [healthEndpoint]);

  // Auto-scroll to latest message
  useEffect(() => {
    scrollEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  const sendQuestion = useCallback(
    async (rawQuestion: string, topicId?: TopicId) => {
      const q = rawQuestion.trim();
      if (!q || isSending) return;

      if (topicId) setActiveTopic(topicId);

      const historyPayload = messages
        .filter((m) => !m.isLoading && !m.isError && m.content.trim())
        .slice(-6)
        .map((m) => ({
          role: m.role,
          content: m.content.trim().slice(0, 600),
        }));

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
        const payload = isNoLlm
          ? { message: q }
          : { message: q, history: historyPayload };
        const resp = await fetch(chatEndpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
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
    [chatEndpoint, isNoLlm, isSending, lang, messages]
  );

  function handleNewChat() {
    setMessages([]);
    setActiveTopic(null);
    setInputValue("");
  }

  return (
    <div className="flex h-[100dvh] w-full overflow-hidden ambient-canvas">
      {/* Fixed Slim Icon Rail (Desktop) */}
      <Sidebar
        mode={mode}
        lang={lang}
        health={health}
        healthState={healthState}
        onNewChat={handleNewChat}
      />

      {/* Main Chat Workspace */}
      <div className="flex-1 flex flex-col min-w-0 h-full overflow-hidden">
        <Topbar
          mode={mode}
          lang={lang}
          theme={theme}
          onNewChat={handleNewChat}
          onToggleTheme={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
          onToggleLang={() => setLang((l) => (l === "en" ? "ar" : "en"))}
        />

        {/* Scrollable Workspace: Welcome Hero OR Active Conversation Stream */}
        <main className="flex-1 overflow-y-auto flex flex-col" role="log" aria-live="polite">
          {messages.length === 0 ? (
            <WelcomeHero
              mode={mode}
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
          showTopics={messages.length > 0}
          activeTopic={activeTopic}
          onChange={setInputValue}
          onSubmit={(q) => sendQuestion(q)}
          onSelectTopic={(topicId, prompt) => sendQuestion(prompt, topicId)}
        />
      </div>
    </div>
  );
}
