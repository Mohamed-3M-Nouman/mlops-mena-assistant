(() => {
  const ARABIC_RE = /[\u0600-\u06FF]/;
  const chatWindow = document.getElementById("chat-window");
  const form = document.getElementById("chat-form");
  const input = document.getElementById("user-input");
  const sendBtn = document.getElementById("send-btn");
  const clearBtn = document.getElementById("clear-btn");
  const statusPill = document.getElementById("status-pill");
  const statusText = document.getElementById("status-text");

  const INITIAL_WELCOME_HTML = chatWindow.innerHTML;

  function isArabicText(text) {
    return ARABIC_RE.test(text || "");
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatInline(rawText) {
    // 1. Escape HTML first (100% XSS-safe)
    let text = escapeHtml(rawText);

    // 2. Protect inline `code` spans so markdown rules don't run inside them
    const codeTokens = [];
    text = text.replace(/`([^`]+)`/g, (_m, code) => {
      const idx = codeTokens.length;
      codeTokens.push(`<code>${code}</code>`);
      return `\u0000CODE${idx}\u0000`;
    });

    // 3. Protect Markdown links [label](url)
    const linkTokens = [];
    text = text.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_m, label, url) => {
      const safeUrl = /^(https?:\/\/|mailto:)/i.test(url) ? url : "";
      if (!safeUrl) return label;
      const idx = linkTokens.length;
      linkTokens.push(
        `<a href="${safeUrl}" target="_blank" rel="noopener noreferrer">${label}</a>`
      );
      return `\u0000LINK${idx}\u0000`;
    });

    // 4. Auto-link bare https:// URLs
    text = text.replace(/(https?:\/\/[^\s<)]+[^\s<).,;:!?"'\]])/g, (url) => {
      const idx = linkTokens.length;
      linkTokens.push(
        `<a href="${url}" target="_blank" rel="noopener noreferrer">${url}</a>`
      );
      return `\u0000LINK${idx}\u0000`;
    });

    // 5. Auto-link email addresses
    text = text.replace(/\b([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})\b/g, (email) => {
      const idx = linkTokens.length;
      linkTokens.push(`<a href="mailto:${email}">${email}</a>`);
      return `\u0000LINK${idx}\u0000`;
    });

    // 6. Bold (**text**) and italic (*text*)
    text = text.replace(/\*\*([^*\n]+?)\*\*/g, "<strong>$1</strong>");
    text = text.replace(/(^|[\s(])\*([^*\n]+?)\*(?=[\s).,;:!?]|$)/g, "$1<em>$2</em>");

    // 7. Restore protected links and inline code
    text = text.replace(/\u0000LINK(\d+)\u0000/g, (_m, i) => linkTokens[Number(i)] || "");
    text = text.replace(/\u0000CODE(\d+)\u0000/g, (_m, i) => codeTokens[Number(i)] || "");

    return text;
  }

  function isTableSeparator(line) {
    return /^\s*\|?(\s*:?-{2,}:?\s*\|)+\s*:?-{2,}:?\s*\|?\s*$/.test(line);
  }

  function splitTableRow(line) {
    return line
      .trim()
      .replace(/^\|/, "")
      .replace(/\|$/, "")
      .split("|")
      .map((cell) => cell.trim());
  }

  function renderMarkdown(raw) {
    const lines = String(raw || "").replace(/\r\n/g, "\n").split("\n");
    const html = [];
    let i = 0;

    while (i < lines.length) {
      const line = lines[i];
      const trimmed = line.trim();

      if (!trimmed) {
        i += 1;
        continue;
      }

      // Horizontal rule
      if (/^([-*_])\1{2,}$/.test(trimmed)) {
        html.push("<hr />");
        i += 1;
        continue;
      }

      // Headings (# .. ####)
      const headingMatch = trimmed.match(/^(#{1,4})\s+(.+)$/);
      if (headingMatch) {
        const level = Math.min(headingMatch[1].length + 1, 4);
        html.push(`<h${level}>${formatInline(headingMatch[2])}</h${level}>`);
        i += 1;
        continue;
      }

      // Markdown table
      if (trimmed.includes("|") && i + 1 < lines.length && isTableSeparator(lines[i + 1])) {
        const headers = splitTableRow(trimmed);
        i += 2;
        const rows = [];
        while (i < lines.length && lines[i].trim() && lines[i].includes("|")) {
          rows.push(splitTableRow(lines[i]));
          i += 1;
        }
        const thead = `<thead><tr>${headers.map((h) => `<th>${formatInline(h)}</th>`).join("")}</tr></thead>`;
        const tbody = rows.length
          ? `<tbody>${rows
              .map(
                (r) =>
                  `<tr>${headers
                    .map((_, idx) => `<td>${formatInline(r[idx] || "")}</td>`)
                    .join("")}</tr>`
              )
              .join("")}</tbody>`
          : "";
        html.push(`<div class="md-table-wrap"><table>${thead}${tbody}</table></div>`);
        continue;
      }

      // Unordered list (- , * , • )
      if (/^\s*[-*•]\s+/.test(line)) {
        const items = [];
        while (i < lines.length && /^\s*[-*•]\s+/.test(lines[i])) {
          items.push(lines[i].replace(/^\s*[-*•]\s+/, ""));
          i += 1;
        }
        html.push(`<ul>${items.map((it) => `<li>${formatInline(it)}</li>`).join("")}</ul>`);
        continue;
      }

      // Ordered list (1. , 2. )
      if (/^\s*\d+[.)]\s+/.test(line)) {
        const items = [];
        while (i < lines.length && /^\s*\d+[.)]\s+/.test(lines[i])) {
          items.push(lines[i].replace(/^\s*\d+[.)]\s+/, ""));
          i += 1;
        }
        html.push(`<ol>${items.map((it) => `<li>${formatInline(it)}</li>`).join("")}</ol>`);
        continue;
      }

      // Paragraph (accumulate consecutive plain lines)
      const paraLines = [];
      while (
        i < lines.length &&
        lines[i].trim() &&
        !/^(#{1,4})\s+/.test(lines[i].trim()) &&
        !/^\s*[-*•]\s+/.test(lines[i]) &&
        !/^\s*\d+[.)]\s+/.test(lines[i]) &&
        !/^([-*_])\1{2,}$/.test(lines[i].trim()) &&
        !(lines[i].includes("|") && i + 1 < lines.length && isTableSeparator(lines[i + 1]))
      ) {
        paraLines.push(formatInline(lines[i].trim()));
        i += 1;
      }
      html.push(`<p>${paraLines.join("<br />")}</p>`);
    }

    return html.join("");
  }

  function deduplicateCitations(citations) {
    if (!Array.isArray(citations) || citations.length === 0) return [];
    const bySection = new Map();
    for (const c of citations) {
      const sec = String(c.section_number || "");
      const pages = Array.isArray(c.pages) ? c.pages : [];
      if (!bySection.has(sec)) {
        bySection.set(sec, { ...c, pages: [...pages] });
      } else {
        const existing = bySection.get(sec);
        const merged = Array.from(new Set([...existing.pages, ...pages])).sort((a, b) => a - b);
        existing.pages = merged;
      }
    }
    return Array.from(bySection.values());
  }

  function buildCitationBadgeHtml(c, isRtl) {
    const secNum = escapeHtml(c.section_number || "");
    const rawTitle = String(c.section_title || "").replace(/^\d+[a-z]?\.\s*/i, "").trim();
    const title = escapeHtml(rawTitle);
    const pages = Array.isArray(c.pages) ? c.pages : [];
    const pageStr =
      pages.length === 0
        ? ""
        : pages.length === 1
          ? String(pages[0])
          : `${pages[0]}–${pages[pages.length - 1]}`;

    if (isRtl) {
      const pagePart = pageStr ? (pages.length > 1 ? `، صفحات ${pageStr}` : `، صفحة ${pageStr}`) : "";
      const titlePart = title ? ` (<bdi dir="ltr">${title}</bdi>)` : "";
      return `📄 القسم ${secNum}${titlePart}${pagePart}`;
    }

    const pagePart = pageStr ? (pages.length > 1 ? `, Pages ${pageStr}` : `, Page ${pageStr}`) : "";
    const titlePart = title ? ` (${title})` : "";
    return `📄 Section ${secNum}${titlePart}${pagePart}`;
  }

  function resizeInput() {
    input.style.height = "auto";
    const nextHeight = Math.min(input.scrollHeight, 120);
    input.style.height = nextHeight + "px";
    input.style.overflowY = input.scrollHeight > 120 ? "auto" : "hidden";
  }

  // Automatically switch input direction between RTL (Arabic) and LTR (English) while typing
  input.addEventListener("input", () => {
    const rtl = isArabicText(input.value);
    input.dir = rtl ? "rtl" : "ltr";
    resizeInput();
  });

  // Submit on Enter (Shift+Enter for newline)
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      form.requestSubmit();
    }
  });

  function appendMessage(role, text, opts = {}) {
    const wrapper = document.createElement("div");
    const rtl = typeof opts.isRtl === "boolean" ? opts.isRtl : isArabicText(text);
    wrapper.className = `message ${role}`;
    wrapper.dir = rtl ? "rtl" : "ltr";

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    if (opts.loading) {
      bubble.innerHTML = `<span class="typing-wrap"><span class="typing-dots" aria-hidden="true"><span></span><span></span><span></span></span><span>${escapeHtml(text)}</span></span>`;
    } else if (role === "bot") {
      bubble.innerHTML = renderMarkdown(text);
    } else {
      bubble.textContent = text;
    }
    wrapper.appendChild(bubble);

    const uniqueCitations = deduplicateCitations(opts.citations);
    if (uniqueCitations.length > 0) {
      const citesDiv = document.createElement("div");
      citesDiv.className = "citations";
      for (const c of uniqueCitations) {
        const badge = document.createElement("span");
        badge.className = "citation-badge";
        badge.innerHTML = buildCitationBadgeHtml(c, rtl);
        citesDiv.appendChild(badge);
      }
      wrapper.appendChild(citesDiv);
    }

    if (role === "bot" && !opts.loading && (opts.meta || opts.copyable !== false)) {
      const footer = document.createElement("div");
      footer.className = "message-footer";

      const metaEl = document.createElement("div");
      metaEl.className = "meta-line";
      if (opts.meta) {
        metaEl.innerHTML = `<bdi dir="ltr">${escapeHtml(opts.meta)}</bdi>`;
      }
      footer.appendChild(metaEl);

      if (opts.copyable !== false && text) {
        const copyBtn = document.createElement("button");
        copyBtn.type = "button";
        copyBtn.className = "copy-btn";
        const defaultLabel = rtl ? "نسخ" : "Copy";
        const copiedLabel = rtl ? "تم النسخ ✓" : "Copied ✓";
        copyBtn.textContent = defaultLabel;
        copyBtn.addEventListener("click", async () => {
          try {
            await navigator.clipboard.writeText(text);
            copyBtn.textContent = copiedLabel;
            copyBtn.classList.add("copied");
            setTimeout(() => {
              copyBtn.textContent = defaultLabel;
              copyBtn.classList.remove("copied");
            }, 1800);
          } catch {
            copyBtn.textContent = rtl ? "تعذر النسخ" : "Failed";
          }
        });
        footer.appendChild(copyBtn);
      }

      wrapper.appendChild(footer);
    }

    chatWindow.appendChild(wrapper);
    chatWindow.scrollTop = chatWindow.scrollHeight;
    return wrapper;
  }

  async function checkHealth() {
    try {
      const resp = await fetch("/health");
      if (!resp.ok) throw new Error("unhealthy");
      const data = await resp.json();
      statusPill.classList.add("online");
      statusText.textContent = `Online · ${data.chunks_indexed} chunks`;
    } catch {
      statusText.textContent = "Reconnecting...";
    }
  }

  async function sendQuestion(question) {
    const q = question.trim();
    if (!q || sendBtn.disabled) return;

    appendMessage("user", q, { isRtl: isArabicText(q) });
    input.value = "";
    input.dir = "ltr";
    resizeInput();
    sendBtn.disabled = true;

    const loadingNode = appendMessage(
      "bot",
      isArabicText(q) ? "جاري البحث في قاعدة المعرفة..." : "Searching MLOps MENA knowledge base...",
      { isRtl: isArabicText(q), loading: true }
    );

    try {
      const resp = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: q }),
      });
      const data = await resp.json();
      loadingNode.remove();

      if (!resp.ok) {
        const errMsg = data.detail || data.error || "Temporary error. Please try again.";
        appendMessage("bot", errMsg, { isRtl: isArabicText(errMsg), copyable: false });
      } else {
        const meta = `${data.provider || "rag"} · ${data.latency_ms || 0}ms`;
        appendMessage("bot", data.answer, {
          isRtl: Boolean(data.is_rtl),
          citations: data.citations || [],
          meta,
        });
      }
    } catch {
      loadingNode.remove();
      appendMessage(
        "bot",
        isArabicText(q)
          ? "تعذّر الاتصال بالسيرفر حالياً، حاول مرة تانية بعد لحظات."
          : "Could not reach the server right now. Please try again in a moment.",
        { isRtl: isArabicText(q), copyable: false }
      );
    } finally {
      sendBtn.disabled = false;
      input.focus();
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    sendQuestion(input.value);
  });

  document.querySelectorAll(".chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      btn.blur();
      sendQuestion(btn.getAttribute("data-q") || btn.textContent);
    });
  });

  if (clearBtn) {
    clearBtn.addEventListener("click", () => {
      chatWindow.innerHTML = INITIAL_WELCOME_HTML;
      input.focus();
    });
  }

  checkHealth();
})();
