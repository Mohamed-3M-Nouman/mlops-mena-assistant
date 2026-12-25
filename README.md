<div align="center">
  <img src="docs/assets/hero-banner.svg" alt="MLOps MENA Assistant" width="100%" />

  <br />

  <a href="https://mlops-mena-assistant.vercel.app">
    <img src="https://img.shields.io/badge/Live_Web_App-33cec0?style=for-the-badge&logo=vercel&logoColor=050d1f" alt="Live Web App" />
  </a>
  <a href="https://mlops-mena-assistant.vercel.app/no-llm">
    <img src="https://img.shields.io/badge/No--LLM_Bonus-ec9723?style=for-the-badge&logo=vercel&logoColor=050d1f" alt="No-LLM Bonus" />
  </a>
  <a href="https://t.me/mlops_mena_assistant_bot">
    <img src="https://img.shields.io/badge/Telegram_Bot-2cacd1?style=for-the-badge&logo=telegram&logoColor=050d1f" alt="Telegram Bot" />
  </a>
  <img src="https://img.shields.io/badge/Eval-26%2F26_(100%25)-0b7a71?style=for-the-badge" alt="Eval 26/26" />
  <img src="https://img.shields.io/badge/Tests-29%2F29_Passing-0e7c99?style=for-the-badge" alt="Tests 29/29" />
  <img src="https://img.shields.io/badge/Cost-%240%2Fmonth-08142e?style=for-the-badge" alt="Cost $0/month" />
</div>

<p align="center">
  <strong>MLOps MENA Community × GDG Assiut — Final Project</strong><br />
  Production-ready, bilingual (<strong>English · MSA Arabic · Egyptian Arabic</strong>) Agentic RAG assistant delivering strictly grounded, cited answers across <strong>Web Chat</strong> and <strong>Telegram</strong> — plus a standalone <strong>No-LLM</strong> bonus edition — at <strong>$0/month</strong>.
</p>

---

## Live Demos & Submission Links

| Deliverable | Link | Stack / Engine |
|---|---|---|
| **Web Chat UI (Main)** | [mlops-mena-assistant.vercel.app](https://mlops-mena-assistant.vercel.app) | Next.js 15 · Auto RTL/LTR · Light/Dark · Sources Dropdown |
| **Telegram Bot (Main)** | [@mlops_mena_assistant_bot](https://t.me/mlops_mena_assistant_bot) | Webhook · `/new` reset · 20-min memory TTL |
| **Backend API (Main)** | [mlops-mena-assistant-api.vercel.app](https://mlops-mena-assistant-api.vercel.app/health) | FastAPI · Python 3.12 · Vercel `fra1` (Fluid Compute) |
| **No-LLM Bonus UI** | [mlops-mena-assistant.vercel.app/no-llm](https://mlops-mena-assistant.vercel.app/no-llm) | Standalone UI (no Telegram) · `BM25 + TF-IDF` |
| **No-LLM Bonus API** | [mlops-mena-assistant-no-llm-api.vercel.app](https://mlops-mena-assistant-no-llm-api.vercel.app/health) | Branch: [`no-llm`](https://github.com/Mohamed-3M-Nouman/mlops-mena-assistant/tree/no-llm) · Zero LLM / Zero API keys |

---

## Architecture & Models

<p align="center">
  <img src="docs/assets/architecture-flow.svg" alt="Agentic RAG Workflow & No-LLM Branch" width="100%" />
</p>

### Core Models & Stack

| Component | Production (`main`) | Local / Offline Option | `no-llm` Bonus Branch |
|---|---|---|---|
| **Embeddings** | `SovereignEG / qwen3-embedding-8b` (4096-dim, L2-normalized `vectors.npy` `560 KB`; `bge-m3` fallback) | `paraphrase-multilingual-MiniLM-L12-v2` (384-dim CPU) or `gemini-embedding-001` | None (lexical only) |
| **Search / Store** | **NumPy cosine similarity** + **`BM25Okapi`** fused via **RRF** (auto-falls back to BM25 on API failure) | `FAISS (CPU)` + `BM25Okapi` | **`BM25Okapi`** + **`TF-IDF`** (`word (1,2)` + `char_wb (3,5)` n-grams) |
| **Generator (LLM)** | **1.** `SovereignEG/Qwen4-35B-A3B` (4M free tokens)<br>**2.** `Groq / llama-3.3-70b-versatile`<br>**3.** `Gemini / gemini-2.5-flash`<br>**4.** Zero-LLM Extractive Fallback | Same chain (runs offline with Extractive Fallback if no key is set) | None — extractive line/table scorer + bilingual templates |
| **Generation Params** | `temperature=0.1` · `max_tokens=700` · `timeout=25s` · `max_retries=1` | Same | Deterministic |
| **Memory** | Last **6 messages (3 turns)** passed to LLM + blended into retrieval for follow-up questions | Same (Telegram adds `/new` + 20-min TTL) | Stateless |

### The 4-Node Agentic RAG Workflow (`src/agent/assistant.py`)

1. **Node 1 — Query Analyzer (`query_analyzer.py`)**
   - Detects `en`, `ar_msa`, or `ar_eg` (Egyptian dialect marker matching) and sets `is_rtl`.
   - Applies deterministic **bilingual query expansion** (AR ↔ EN domain map) and English synonym expansion at **0 ms extra LLM latency** to maximize cross-lingual recall.
   - Blends the previous user turn into retrieval expansion so follow-up questions (e.g., *"بكام كورس الـ FDE؟"* → *"ومدته قد إيه؟"*) resolve cleanly.
   - Fast-paths obvious out-of-scope queries (weather, football, Coursera/Udemy, etc.) without touching the LLM.
2. **Node 2 — Hybrid Retriever + Confidence Gate (`retriever.py`)**
   - Fuses **dense semantic scores** (`vectors.npy` / `FAISS`) and **Arabic-normalized `BM25Okapi`** via **Reciprocal Rank Fusion (RRF)** (`top_k=5`).
   - If the embedding API errors, times out, or runs out of quota, it gracefully falls back to **BM25-only retrieval** (no crash, no stack trace).
   - **Confidence Gate:** refuses safely when **both** dense similarity (`< 0.35`) and BM25 score (`< 1.5`) fall below threshold.
3. **Node 3 — Grounded Generator (`llm_client.py` + `prompts.py`)**
   - Strict system prompt enforcing context-only facts, matching language/dialect, explicit `"not published / غير منشورة"` statements, and no outdated figures.
   - Automatically cascades `SovereignEG Qwen4-35B-A3B` → `Groq` → `Gemini` → `Extractive Fallback`.
4. **Node 4 — Citation & Grounding Verifier (`verifier.py`)**
   - Strips any internal `<context>` markup and duplicate inline source dumps.
   - Attaches deduplicated structured citations (`section_number`, `section_title`, `pages`, `label`) rendered inside a **collapsible Sources dropdown** on the Web UI and a compact footer on Telegram.
   - Ensures every refusal includes official MLOps MENA contact channels (`mlopsmena.com`, `hello@mlopsmena.com`, Academy, YouTube, LinkedIn, groups).

---

## Rubric Coverage Matrix (100 / 100 Target)

| # | Rubric Criterion | Weight | How This Project Meets It |
|---|---|---:|---|
| 1 | **Data Cleaning Pipeline** | 15 | 100% programmatic pipeline (`src/ingestion/`, zero manual edits) fixing every trap in the 19-page messy PDF: broken Arabic Type3 fonts via hybrid `PyMuPDF` + `pdfplumber` + `Tesseract OCR (ara+eng)`; OCR repair (`rn→m`, `\|→l`, hyphens) on scanned **Page 6 (`3c`)** & **Page 15 (`Paper Club`)**; **38** headers/footers & **20** boilerplate blocks removed (disclaimers, cookies, Lorem ipsum, Appendix C); **4 outdated stat rows** + archived Aug 2026 schedule + OLD YouTube/Appendix A dropped; split tables merged (**Section 2** pp. 3–4, **Section 7** pp. 11–12 fixing swapped `Time↔Level` & `Res.↔Phases` → **8 roadmaps, 322 resources**); smart dedup on Page 10 (keeping unique LLMOps/K8s/AI Arch content); **10 FAQ pairs** re-paired (including cross-swapped Q4/Q5); true 1-based PDF page anchored (fixing swapped footers on **pp. 16↔17**). Committed outputs: `data/processed/` + `cleaning_report.json`. Verified by `tests/test_cleaning.py` (**9/9**). |
| 2 | **Retrieval & Citations** | 15 | Structure-aware chunking (`chunker.py`) preserves section title, subsection, and true 1-based PDF page across **35 chunks**. Hybrid search (`qwen3-embedding-8b` + `BM25Okapi` + RRF) with automatic BM25 fallback. Every factual answer returns structured, verified citations (dropdown in Web UI, footer in Telegram). |
| 3 | **No Hallucination & Eval** | 15 | Dual defense: **Confidence Gate** + strict grounding prompt + **Citation Verifier**. Refuses out-of-scope questions with official channels; explicitly flags all **12 unpublished facts** (founding year, co-founder, countries, total events, Book Club weekly slot, Paper Club lead, paid course start dates/instructors, LLMOps Mid price, 1:1 consultation prices, company service prices, capstone course name, scheduled live sessions). Verified with **26 bilingual eval questions** (**26/26 pass**, 4 OOS traps). |
| 4 | **Production Deployment** | 15 | **Both channels live 24/7** (zero laptop dependency): Next.js Web Chat UI (`mlops-mena-assistant.vercel.app`) + Telegram Bot (`@mlops_mena_assistant_bot`) backed by FastAPI on Vercel Hobby (`fra1`, Fluid Compute), plus standalone `no-llm` deployment (`/no-llm`). Global error handlers + IP/chat rate limiting ensure zero stack traces reach users. |
| 5 | **Cost ≈ $0 & Limits** | 10 | Runs at **$0/month** using open-source tools, free tiers, and Vercel Hobby (see Cost Breakdown below). Documented free limits and **automatic graceful failover** at every external dependency. |
| 6 | **Arabic & English** | 10 | Supports **English, MSA Arabic, and Egyptian Arabic**; replies in the user's language/dialect; cross-lingual retrieval via multilingual embeddings + deterministic AR↔EN query expansion; automatic **`dir="rtl"` / `dir="ltr"`** layout in the Web UI. |
| 7 | **Code, README & Reproducibility** | 10 | Modular packages (`ingestion/`, `rag/`, `agent/`, `api/`, `bot/`), pinned lean serverless `requirements.txt` vs full `requirements-local.txt`, zero secrets in Git, `.env.example`, Open Graph link preview, **29/29 pytest** passing, and one-command rebuild (`python scripts/build_pipeline.py`). |
| 8 | **Bonus: `no-llm` Branch** | 10 | Separate [`no-llm`](https://github.com/Mohamed-3M-Nouman/mlops-mena-assistant/tree/no-llm) branch **and** live deployment (`mlops-mena-assistant.vercel.app/no-llm`) using `BM25 + TF-IDF` extractive search (zero LLM, zero API keys, `< 120 MB` RAM) with full 26-question comparison below. |

---

## Evaluation: `main` vs `no-llm` (26 Questions)

<p align="center">
  <img src="docs/assets/eval-bars.svg" alt="Benchmark Comparison: main vs no-llm" width="100%" />
</p>

| Dimension | `main` (Hybrid RAG + Qwen4) | `no-llm` (BM25 + TF-IDF Extractive) |
|---|---|---|
| **Pass Rate (26 questions)** | **26/26 (100.0%)** | **23/26 (88.5%)** |
| **Avg Latency** | `2.36s` local · `~4–6s` live (`fra1`) | **`7.5 ms`** local · **`9 ms`** live |
| **Serverless RAM** | Lightweight (no PyTorch / FAISS in prod) | **`< 120 MB`** |
| **Monthly Cost** | **$0** (4M free tokens + Groq/Gemini fallbacks) | **$0 forever** (zero external APIs) |
| **Hallucination Risk** | Very low (Confidence Gate + Verifier) | **0% generative hallucination** |
| **What LLM Adds** | Cross-lingual fluency (EN source → Egyptian/MSA answer, e.g., `Q08`), multi-chunk synthesis (`Q22`), explicit unpublished-fact phrasing (`Q17`) | Direct lookups (prices, links, emails, tables, FAQs, exact hits) at sub-10ms latency |

> **Serverless Index Note:** Rebuilding `main` with `SovereignEG qwen3-embedding-8b` + `vectors.npy` (`4096-dim`) also achieved **26/26 (100.0%)** in `eval/run_eval.py` (avg `8956.3 ms` including uncached API round-trips during batch eval; live `fra1` single-turn replies ~4–6s).  
> **Full 26-question logs & side-by-side results:** [eval/results/comparison.md](eval/results/comparison.md) · [eval/results/eval_main.md](eval/results/eval_main.md)

---

## Cost Breakdown (`$0 / month`) & Rate-Limit Behavior

| Service | Tier & Free Limits | Monthly Cost | When Limit Is Hit / API Fails |
|---|---|---:|---|
| **PDF / OCR Pipeline** (`PyMuPDF`, `pdfplumber`, `Tesseract`) | Open-source, local build-time | **$0** | No external limit |
| **Embeddings** (`SovereignEG qwen3-embedding-8b`, `bge-m3` fallback) | `~0.006 EGP` one-time index (35 chunks) + `~0.06 EGP` / 1K queries (gift credit) or `$0` local CPU | **$0** | Auto-fallback to **BM25-only retrieval** |
| **Index Storage** (`vectors.npy` `560 KB` + `bm25.pkl` `71 KB`) | Local bundled files (`< 1 MB`) | **$0** | No external limit |
| **Primary LLM** (`SovereignEG / Qwen4-35B-A3B`) | **4,000,000 free tokens** (~1,500–2,000 RAG turns) | **$0** | Auto-failover → **Groq** |
| **Fallback LLM 1** (`Groq / llama-3.3-70b-versatile`) | ~30 req/min · ~1,000 req/day · ~100K tokens/day | **$0** | Auto-failover → **Gemini** |
| **Fallback LLM 2** (`Gemini / gemini-2.5-flash`) | ~10–15 req/min · ~250–1,000 req/day | **$0** | Auto-fallback → **Extractive Fallback** (no crash) |
| **Hosting** (Vercel Hobby: `main` API, `no-llm` API, Next.js UI) | Fluid Compute · `fra1` · no 48h sleep | **$0** | Automatic scaling within Hobby limits |
| **Telegram Bot API** | Free (up to 30 msg/s) | **$0** | Per-chat limit (15 msg/min) with polite wait message |
| **Total** | | **$0 / month** | |

---

## Run Locally & Rebuild Index

```bash
git clone https://github.com/Mohamed-3M-Nouman/mlops-mena-assistant.git
cd mlops-mena-assistant

python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1  |  Linux/macOS: source .venv/bin/activate

# Lean serverless runtime (Vercel production — no PyTorch/FAISS)
pip install -r requirements.txt

# Or full local setup (PDF/OCR, local CPU embeddings, pytest)
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.16.0
pip install -r requirements-local.txt

cp .env.example .env
```

```bash
# Rebuild clean KB + index from the messy PDF (requires Tesseract ara+eng for full OCR)
python scripts/build_pipeline.py
# Or reuse cached extraction:
python scripts/build_pipeline.py --skip-extract

# Tests, evaluation, and local servers
pytest -v                                # 29/29 passing
python eval/run_eval.py --tag main       # 26-question bilingual eval
uvicorn src.api.main:app --port 7860     # Backend API
python -m src.bot.telegram_bot --poll    # Optional local Telegram polling
```

**Frontend (Next.js 15):**
```bash
cd frontend && npm install
cp .env.example .env.local   # Set BACKEND_API_URL & NO_LLM_BACKEND_API_URL
npm run dev                  # / (Main AI) and /no-llm (Classic Search)
```

---

## Deployment (Vercel Hobby — `$0/month`)

Three projects share the same GitHub repository:

1. **`mlops-mena-assistant-api` (Root `.`, branch `main`):** `api/index.py` + `vercel.json` (`fra1`, `maxDuration: 60`, no `rewrites`). Env: `SOVEREIGN_API_KEY`, `EMBEDDING_PROVIDER=sovereign`, `SOVEREIGN_EMBEDDING_MODEL=qwen3-embedding-8b`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`, `PUBLIC_BASE_URL`, optional `GROQ_API_KEY` / `GEMINI_API_KEY`.
2. **`mlops-mena-assistant-no-llm-api` (Root `.`, branch `no-llm`):** Zero env vars required, no Telegram, `commandForIgnoringBuildStep` ignores pushes to `main`.
3. **`mlops-mena-assistant` (Root `frontend`, branch `main`):** Env: `BACKEND_API_URL` and `NO_LLM_BACKEND_API_URL`.

<details>
<summary><strong>Environment Variables Reference (no secrets committed)</strong></summary>

| Variable | Default / Required | Purpose |
|---|---|---|
| `SOVEREIGN_API_KEY` | Primary LLM / Embeddings | Sovereign Egypt API key (4M free Qwen tokens) |
| `SOVEREIGN_BASE_URL` | `https://backend.sovereigneg.com/v1` | OpenAI-compatible base URL |
| `SOVEREIGN_LLM_MODEL` | `SovereignEG/Qwen4-35B-A3B` | Primary bilingual LLM |
| `SOVEREIGN_EMBEDDING_MODEL` | `qwen3-embedding-8b` | 4096-dim embeddings (`bge-m3` fallback) |
| `GROQ_API_KEY` / `GEMINI_API_KEY` | Optional fallbacks | Free-tier failover LLMs |
| `EMBEDDING_PROVIDER` | `local` (`sovereign` in prod) | `sovereign` / `local` / `gemini` |
| `TELEGRAM_BOT_TOKEN` | Required for Telegram | Token from `@BotFather` |
| `TELEGRAM_WEBHOOK_SECRET` | Recommended | Authenticates webhook header (`403` on mismatch) |
| `PUBLIC_BASE_URL` | Prod backend URL | Auto-registers Telegram webhook on startup |
| `BACKEND_API_URL` / `NO_LLM_BACKEND_API_URL` | `frontend/` | Next.js server-side proxy targets |

</details>

---

## Project Structure

```text
mlops-mena-assistant/
├── api/index.py                 # Vercel FastAPI serverless entrypoint
├── data/
│   ├── raw/                     # Original messy 19-page PDF
│   ├── processed/               # Committed clean KB (JSONL, MD, cleaning_report.json)
│   └── index/                   # vectors.npy, bm25.pkl, chunks.jsonl, index_meta.json
├── src/
│   ├── ingestion/               # extract, clean, tables, faq_repair, normalize, pipeline
│   ├── rag/                     # chunker, embeddings, index_builder, retriever
│   ├── agent/                   # query_analyzer, prompts, llm_client, verifier, assistant
│   ├── api/main.py              # FastAPI (/health, /api/chat, /api/telegram/webhook)
│   └── bot/telegram_bot.py      # Telegram webhook, rate limiter, 20m memory
├── frontend/                    # Next.js 15 UI (/ and standalone /no-llm)
├── eval/                        # 26-question suite + run_eval.py + comparison results
├── tests/                       # test_cleaning.py, test_retrieval.py, test_api.py
├── scripts/build_pipeline.py    # One-command PDF -> clean KB -> index rebuild
└── docs/assets/                 # Branded animated SVGs for this README
```

---

<p align="center">
  Built for <strong>MLOps MENA Community × GDG Assiut</strong> · <a href="https://mlopsmena.com">mlopsmena.com</a> · <a href="mailto:hello@mlopsmena.com">hello@mlopsmena.com</a>
</p>
