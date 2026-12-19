(() => {
  const ARABIC_RE = /[\u0600-\u06FF]/;
  const chatWindow = document.getElementById("chat-window");
  const form = document.getElementById("chat-form");
  const input = document.getElementById("user-input");
  const sendBtn = document.getElementById("send-btn");
  const statusPill = document.getElementById("status-pill");
  const statusText = document.getElementById("status-text");

  function isArabicText(text) {
    return ARABIC_RE.test(text || "");
  }

  // Automatically switch input direction between RTL (Arabic) and LTR (English) while typing
  input.addEventListener("input", () => {
    const rtl = isArabicText(input.value);
    input.dir = rtl ? "rtl" : "ltr";
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 120) + "px";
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
    bubble.textContent = text;
    wrapper.appendChild(bubble);

    if (Array.isArray(opts.citations) && opts.citations.length > 0) {
      const citesDiv = document.createElement("div");
      citesDiv.className = "citations";
      for (const c of opts.citations) {
        const badge = document.createElement("span");
        badge.className = "citation-badge";
        badge.textContent = `📄 ${c.label || ("Section " + c.section_number)}`;
        citesDiv.appendChild(badge);
      }
      wrapper.appendChild(citesDiv);
    }

    if (opts.meta) {
      const metaEl = document.createElement("div");
      metaEl.className = "meta-line";
      metaEl.dir = "ltr";
      metaEl.textContent = opts.meta;
      wrapper.appendChild(metaEl);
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
    if (!q) return;

    appendMessage("user", q, { isRtl: isArabicText(q) });
    input.value = "";
    input.style.height = "auto";
    sendBtn.disabled = true;

    const loadingNode = appendMessage(
      "bot",
      isArabicText(q) ? "جاري البحث في قاعدة المعرفة..." : "Searching MLOps MENA knowledge base...",
      { isRtl: isArabicText(q) }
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
        appendMessage("bot", errMsg, { isRtl: isArabicText(errMsg) });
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
        { isRtl: isArabicText(q) }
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
      sendQuestion(btn.getAttribute("data-q") || btn.textContent);
    });
  });

  checkHealth();
})();
