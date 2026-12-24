import type { Citation } from "./types";

const ARABIC_RE = /[\u0600-\u06FF]/;

export function isArabicText(text: string): boolean {
  return ARABIC_RE.test(text || "");
}

export function stripInlineSources(text: string): string {
  return String(text || "")
    .replace(
      /(?:^|\n)\s*(?:\*\*)?(?:Sources?|المصادر?)\s*:?\s*(?:\*\*)?\s*(?:Section|القسم)[^\n]*/gim,
      ""
    )
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function escapeHtml(str: string): string {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatInline(rawText: string): string {
  let text = escapeHtml(rawText);

  const codeTokens: string[] = [];
  text = text.replace(/`([^`]+)`/g, (_m, code: string) => {
    const idx = codeTokens.length;
    codeTokens.push(`<code>${code}</code>`);
    return `\u0000CODE${idx}\u0000`;
  });

  const linkTokens: string[] = [];
  text = text.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_m, label: string, url: string) => {
    const safeUrl = /^(https?:\/\/|mailto:)/i.test(url) ? url : "";
    if (!safeUrl) return label;
    const idx = linkTokens.length;
    linkTokens.push(
      `<a href="${safeUrl}" target="_blank" rel="noopener noreferrer">${label}</a>`
    );
    return `\u0000LINK${idx}\u0000`;
  });

  text = text.replace(/(https?:\/\/[^\s<)]+[^\s<).,;:!?"'\]])/g, (url: string) => {
    const idx = linkTokens.length;
    linkTokens.push(
      `<a href="${url}" target="_blank" rel="noopener noreferrer">${url}</a>`
    );
    return `\u0000LINK${idx}\u0000`;
  });

  text = text.replace(
    /\b([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})\b/g,
    (email: string) => {
      const idx = linkTokens.length;
      linkTokens.push(`<a href="mailto:${email}">${email}</a>`);
      return `\u0000LINK${idx}\u0000`;
    }
  );

  text = text.replace(/\*\*([^*\n]+?)\*\*/g, "<strong>$1</strong>");
  text = text.replace(/(^|[\s(])\*([^*\n]+?)\*(?=[\s).,;:!?]|$)/g, "$1<em>$2</em>");

  text = text.replace(/\u0000LINK(\d+)\u0000/g, (_m, i: string) => linkTokens[Number(i)] || "");
  text = text.replace(/\u0000CODE(\d+)\u0000/g, (_m, i: string) => codeTokens[Number(i)] || "");

  return text;
}

function isTableSeparator(line: string): boolean {
  return /^\s*\|?(\s*:?-{2,}:?\s*\|)+\s*:?-{2,}:?\s*\|?\s*$/.test(line);
}

function splitTableRow(line: string): string[] {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

export function renderMarkdownToSafeHtml(raw: string): string {
  const lines = String(raw || "")
    .replace(/\r\n/g, "\n")
    .split("\n");
  const html: string[] = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    if (!trimmed) {
      i += 1;
      continue;
    }

    if (/^([-*_])\1{2,}$/.test(trimmed)) {
      html.push("<hr />");
      i += 1;
      continue;
    }

    const headingMatch = trimmed.match(/^(#{1,4})\s+(.+)$/);
    if (headingMatch) {
      const level = Math.min(headingMatch[1].length + 1, 4);
      html.push(`<h${level}>${formatInline(headingMatch[2])}</h${level}>`);
      i += 1;
      continue;
    }

    if (trimmed.includes("|") && i + 1 < lines.length && isTableSeparator(lines[i + 1])) {
      const headers = splitTableRow(trimmed);
      i += 2;
      const rows: string[][] = [];
      while (i < lines.length && lines[i].trim() && lines[i].includes("|")) {
        rows.push(splitTableRow(lines[i]));
        i += 1;
      }
      const thead = `<thead><tr>${headers
        .map((h) => `<th>${formatInline(h)}</th>`)
        .join("")}</tr></thead>`;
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

    if (/^\s*[-*•]\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*[-*•]\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*[-*•]\s+/, ""));
        i += 1;
      }
      html.push(`<ul>${items.map((it) => `<li>${formatInline(it)}</li>`).join("")}</ul>`);
      continue;
    }

    if (/^\s*\d+[.)]\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*\d+[.)]\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*\d+[.)]\s+/, ""));
        i += 1;
      }
      html.push(`<ol>${items.map((it) => `<li>${formatInline(it)}</li>`).join("")}</ol>`);
      continue;
    }

    const paraLines: string[] = [];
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

export function deduplicateCitations(citations?: Citation[]): Citation[] {
  if (!Array.isArray(citations) || citations.length === 0) return [];
  const bySection = new Map<string, Citation>();
  for (const c of citations) {
    const sec = String(c.section_number ?? "");
    const pages = Array.isArray(c.pages) ? c.pages : [];
    const existing = bySection.get(sec);
    if (!existing) {
      bySection.set(sec, { ...c, pages: [...pages] });
    } else {
      const merged = Array.from(new Set([...(existing.pages || []), ...pages])).sort(
        (a, b) => a - b
      );
      existing.pages = merged;
    }
  }
  return Array.from(bySection.values());
}

export function formatCitationLabel(c: Citation, isRtl: boolean): {
  prefix: string;
  title: string;
  pagePart: string;
} {
  const secNum = String(c.section_number ?? "");
  const title = String(c.section_title ?? "")
    .replace(/^\d+[a-z]?\.\s*/i, "")
    .trim();
  const pages = Array.isArray(c.pages) ? c.pages : [];
  const pageStr =
    pages.length === 0
      ? ""
      : pages.length === 1
        ? String(pages[0])
        : `${pages[0]}–${pages[pages.length - 1]}`;

  if (isRtl) {
    return {
      prefix: `القسم ${secNum}`,
      title,
      pagePart: pageStr ? (pages.length > 1 ? `، صفحات ${pageStr}` : `، صفحة ${pageStr}`) : "",
    };
  }

  return {
    prefix: `Section ${secNum}`,
    title,
    pagePart: pageStr ? (pages.length > 1 ? `, Pages ${pageStr}` : `, Page ${pageStr}`) : "",
  };
}
