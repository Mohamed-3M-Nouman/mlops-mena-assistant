"use client";

import React, { useMemo, useState } from "react";
import { ChevronDown, FileText } from "lucide-react";
import {
  deduplicateCitations,
  formatCitationLabel,
  renderMarkdownToSafeHtml,
  stripInlineSources,
} from "@/lib/markdown";
import type { ChatMessage } from "@/lib/types";

interface MessageBubbleProps {
  message: ChatMessage;
}

export function MessageBubble({ message }: MessageBubbleProps) {
  const [sourcesOpen, setSourcesOpen] = useState(false);

  const uniqueCitations = useMemo(
    () => deduplicateCitations(message.citations),
    [message.citations]
  );

  const renderedHtml = useMemo(() => {
    if (message.role !== "assistant" || message.isLoading) return "";
    const content =
      uniqueCitations.length > 0 ? stripInlineSources(message.content) : message.content;
    return renderMarkdownToSafeHtml(content);
  }, [message.role, message.isLoading, message.content, uniqueCitations.length]);

  if (message.role === "user") {
    return (
      <div className="flex justify-end w-full">
        <div
          dir={message.isRtl ? "rtl" : "ltr"}
          className={`max-w-[88%] sm:max-w-[78%] rounded-2xl rounded-ee-sm px-4 py-3 text-[14.5px] sm:text-[15px] leading-relaxed text-white border whitespace-pre-wrap break-words shadow-xs ${
            message.isRtl ? "font-arabic text-right" : "text-left"
          }`}
          style={{
            backgroundColor: "var(--user-bubble-bg)",
            borderColor: "var(--user-bubble-border)",
          }}
        >
          {message.content}
        </div>
      </div>
    );
  }

  const sourcesLabel = message.isRtl
    ? `المصادر (${uniqueCitations.length})`
    : `Sources (${uniqueCitations.length})`;

  return (
    <div className="flex justify-start w-full">
      <article
        dir={message.isRtl ? "rtl" : "ltr"}
        className={`card-elevated w-full max-w-full sm:max-w-[90%] rounded-2xl rounded-es-sm p-3.5 sm:p-5 ${
          message.isRtl ? "font-arabic text-right" : "text-left"
        }`}
      >
        {message.isLoading ? (
          <div className="inline-flex items-center gap-2.5 text-sm text-[var(--muted)] py-0.5">
            <span className="inline-flex items-center gap-1" aria-hidden="true">
              <span className="typing-dot h-1.5 w-1.5 rounded-full bg-[#33cec0]" />
              <span className="typing-dot h-1.5 w-1.5 rounded-full bg-[#2cacd1]" />
              <span className="typing-dot h-1.5 w-1.5 rounded-full bg-[#ec9723]" />
            </span>
            <span>{message.content}</span>
          </div>
        ) : (
          <>
            <div
              className="markdown-body text-[14.5px] sm:text-[15px] leading-[1.72] break-words"
              dangerouslySetInnerHTML={{ __html: renderedHtml }}
            />

            {/* Telemetry Metadata + Collapsible Sources Dropdown */}
            {!message.isError && (message.provider || uniqueCitations.length > 0) && (
              <div className="mt-4 pt-3 border-t border-[var(--line)]">
                <div className="flex flex-wrap items-center justify-between gap-2.5">
                  <div className="font-mono-tech text-[11.5px] text-[var(--muted)]">
                    {message.provider ? (
                      <bdi dir="ltr">
                        {message.provider} · {message.latencyMs ?? 0}ms
                      </bdi>
                    ) : null}
                  </div>

                  {uniqueCitations.length > 0 && (
                    <button
                      type="button"
                      aria-expanded={sourcesOpen}
                      onClick={() => setSourcesOpen((prev) => !prev)}
                      className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors cursor-pointer ${
                        sourcesOpen
                          ? "border-[#2cacd1]/50 bg-[#2cacd1]/12 text-[var(--c-cyan)]"
                          : "border-[var(--line)] bg-[var(--surface-2)] text-[var(--muted)] hover:text-[var(--fg)] hover:border-[#2cacd1]/45"
                      }`}
                    >
                      <FileText className="h-3.5 w-3.5 shrink-0 opacity-85" />
                      <span>{sourcesLabel}</span>
                      <ChevronDown
                        className={`h-3.5 w-3.5 shrink-0 transition-transform duration-150 ${
                          sourcesOpen ? "rotate-180" : ""
                        }`}
                      />
                    </button>
                  )}
                </div>

                {uniqueCitations.length > 0 && sourcesOpen && (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {uniqueCitations.map((c, idx) => {
                      const formatted = formatCitationLabel(c, message.isRtl);
                      return (
                        <span
                          key={`${c.section_number ?? idx}-${idx}`}
                          className="inline-flex items-center gap-1.5 rounded-lg border border-[#2cacd1]/30 bg-[#2cacd1]/10 px-2.5 py-1 text-xs font-medium text-[var(--c-cyan)] leading-snug"
                        >
                          <FileText className="h-3.5 w-3.5 shrink-0 opacity-85" />
                          <span>
                            {formatted.prefix}
                            {formatted.title ? (
                              <>
                                {" ("}
                                <bdi dir="ltr">{formatted.title}</bdi>
                                {")"}
                              </>
                            ) : null}
                            {formatted.pagePart}
                          </span>
                        </span>
                      );
                    })}
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </article>
    </div>
  );
}
