# MLOps MENA Assistant — Bilingual Agentic RAG System

> **MLOps MENA Community × GDG Assiut Final Project**
> A production-ready, zero-cost (`$0/month`), bilingual (**English + MSA Arabic + Egyptian Arabic**) Agentic RAG assistant answering grounded, cited questions about **MLOps MENA** across **two live channels**: a **Web Chat Widget (with automatic RTL/LTR)** and a **Telegram Bot**.

---

## 1. Architecture

```mermaid
flowchart TD
    subgraph Offline["1. Offline Reproducible Ingestion & Indexing Pipeline"]
        PDF["mlops-mena-knowledge-base-messy.pdf (19 pages)"] --> EXT["Hybrid Extractor: PyMuPDF + pdfplumber + Tesseract OCR (ara+eng)"]
        EXT --> CLN["Programmatic Cleaner: Boilerplate, OCR Repair, Normalization, Table Merging, Dedup, FAQ Re-pair"]
        CLN --> OUT["Committed Clean KB (JSONL + Markdown + cleaning_report.json)"]
        OUT --> CHK["Structure-Aware Chunker (Section + True 1-Based PDF Page Metadata)"]
        CHK --> VEC["FAISS IndexFlatIP (intfloat/multilingual-e5-small, CPU)"]
        CHK --> BM25["BM25Okapi Index (Arabic-Normalized)"]
    end

    subgraph Online["2. Online 4-Node Agentic RAG Engine (FastAPI)"]
        USR["User Question (EN / AR MSA / Egyptian AR)"] --> QA["Node 1: Query Analyzer (Language Detect + Bilingual Expansion + OOS Screen)"]
        QA --> RET["Node 2: Hybrid Retriever (FAISS + BM25 + RRF)"]
        VEC --> RET
        BM25 --> RET
        RET --> GATE{"Confidence Gate"}
        GATE -- "Out-of-Scope" --> REF["Safe Refusal + Official Community Channels"]
        GATE -- "Grounded" --> GEN["Node 3: Grounded LLM (SovereignEG Qwen 4M Free -> Groq -> Gemini -> Extractive)"]
        GEN --> VER["Node 4: Citation & Grounding Verifier"]
        VER --> ANS["Cited Bilingual Answer + RTL/LTR Metadata"]
    end

    subgraph Channels["3. Dual Production Channels ($0/month)"]
        TG["Telegram Bot (Webhook)"] <--> Online
        WEB["Web Chat UI & Widget (Auto RTL/LTR)"] <--> Online
    end
```

### Why Hybrid PDF Extraction + Programmatic Cleaning?
Benchmarking `PyMuPDF` vs `pdfplumber` (`scripts/benchmark_extractors.py`) revealed three root causes in `mlops-mena-knowledge-base-messy.pdf`:
1. **Broken Arabic Type3 Fonts:** Arabic body paragraphs use custom `Type3` fonts with dotless glyphs and broken `\x00` ToUnicode mappings, so plain text extractors shatter Arabic — while Latin spans and Arabic-Indic digits stay lossless in the PDF text layer.
2. **Embedded Raster Scan Images:** Page 6 (`3c. Team members by team`) and Page 15 (`Paper Club (scan)`) are full-resolution raster images with zero PDF text layer.
3. **Structural Traps Handled Programmatically (verified by `tests/test_cleaning.py` — 9/9 passing):**
   - **Headers/Footers & Swapped Page Numbers:** Removed 38 headers/footers; anchored every document to its **true 1-based PDF page** (fixing the swapped printed footers on Page 16 `17/19` and Page 17 `16/19`).
   - **Boilerplate Removed (20 blocks):** Cover legal disclaimer, `FINAL ✔` stamps, Page 4 EN/AR disclaimers & opinion draft, Page 6 & 18 cookie notices, Page 18 Terms of Use (Lorem ipsum), and Page 19 `Appendix C — Glossary`.
   - **Split Tables Merged:** Section 2 Statistics (Pages 3–4, dropping 4 outdated snapshot rows: `1K` YT subs, `5K+` LinkedIn, `4K+` YT views, `7` roadmaps) and Section 7 Roadmaps (Pages 11–12, automatically correcting Page 12's swapped `Time ↔ Level` and `Res. ↔ Phases` columns, verified to **8 roadmaps and 322 total resources**).
   - **OCR Scans Captured & Repaired:** Native-res Tesseract OCR + programmatic hyphen/glyph repair (`rn→m`, `|→l`) on Page 6 (`3c`) and Page 15 (`Paper Club`).
   - **Smart Deduplication & Outdated Removal:** Dropped `3b` Team v1, Page 13 `ARCHIVED` August 2026 schedule, Page 14 `OLD` YouTube block, Page 17 duplicate Arabic refunds paste, and Page 19 `Appendix A (OLD COPY)`, while **preserving unique content** on Page 10 (LLMOps syllabus, AI Architecture Design, Kubernetes Mastery, 6.3 Learning Paths).
   - **Programmatic FAQ Re-pairing:** Fixed all 10 Q/A pairs on Page 16 (inverted `A→Q` / `ج→س` pairs, inline pairs, and cross-swapped Q4/Q5).

---

## 2. Live Demo & Branches

- **Live Web Chat UI (RTL/LTR):** *(Update with Hugging Face Spaces URL upon deployment)*
- **Live Telegram Bot:** *(Update with `@YourBotUsername` upon deployment)*
- **Main Branch (`main`):** Full Agentic RAG + Hybrid Retrieval + Multi-Provider Free-Tier LLM (`SovereignEG Qwen -> Groq -> Gemini`).
- **No-LLM Bonus Branch (`no-llm`):** Classic Search (**BM25 + TF-IDF**) + Extractive/Templated cited answers with **zero LLM**.

---

## 3. Run Locally & Rebuild Index from Scratch

### Prerequisites
- Python 3.11+
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) with `ara` + `eng` language packs (`apt-get install tesseract-ocr tesseract-ocr-ara tesseract-ocr-eng` on Linux, or `winget install UB-Mannheim.TesseractOCR` on Windows).

### Setup
```bash
git clone <YOUR_REPO_URL>
cd mlops-mena-assistant

python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

# Install CPU-only PyTorch first (fast & lightweight)
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.16.0
pip install -r requirements.txt

cp .env.example .env
# Edit .env with your FREE-TIER API keys (at least one of SOVEREIGN_API_KEY, GROQ_API_KEY, or GEMINI_API_KEY)
```

### Rebuild Clean Data & FAISS/BM25 Index from the Messy PDF
```bash
# Full end-to-end rebuild (PDF -> OCR -> Clean JSONL/MD -> FAISS + BM25 Index)
python scripts/build_pipeline.py

# Or rebuild cleaning + index reusing cached raw extraction:
python scripts/build_pipeline.py --skip-extract
```

### Run Tests & Local Server
```bash
# Run all unit & integration tests (cleaning, retrieval, API)
pytest -v

# Start FastAPI server (Web Chat UI at http://127.0.0.1:7860)
uvicorn src.api.main:app --host 0.0.0.0 --port 7860

# (Optional) Test Telegram bot locally via long-polling:
python -m src.bot.telegram_bot
```

---

## 4. Environment Variables (`.env.example`)

> **Security:** Never commit `.env` or any API keys/tokens to Git.

| Variable | Required? | Purpose |
|---|---|---|
| `SOVEREIGN_API_KEY` | Optional (Primary LLM) | Sovereign Egypt API key for **Qwen Free Tier (4M free tokens)** |
| `SOVEREIGN_BASE_URL` | Optional | OpenAI-compatible base URL (default: `https://api.sovereigneg.com/v1`) |
| `SOVEREIGN_LLM_MODEL` | Optional | Free-tier Qwen model identifier on SovereignEG |
| `GROQ_API_KEY` | Optional (Fallback 1) | Groq Free Tier API key (`llama-3.3-70b-versatile`) |
| `GEMINI_API_KEY` | Optional (Fallback 2) | Google AI Studio Free Tier API key (`gemini-2.5-flash`) |
| `EMBEDDING_PROVIDER` | Default: `local` | `local` (`intfloat/multilingual-e5-small`, CPU, `$0`), `sovereign`, or `gemini` |
| `TELEGRAM_BOT_TOKEN` | For Telegram channel | Bot token from `@BotFather` |
| `TELEGRAM_WEBHOOK_SECRET` | Recommended | Random secret token to authenticate Telegram webhook calls |
| `PUBLIC_BASE_URL` | For Production Webhook | Public HTTPS URL of the deployed Space (registers webhook automatically on startup) |

---

## 5. Production Deployment (`$0` on Hugging Face Spaces Docker)

1. Create a new **Hugging Face Space** -> select **Docker (Blank)** -> Hardware: **CPU basic (2 vCPU, 16 GB RAM — Free)**.
2. Push this repository to the Space (or connect via GitHub Actions).
3. In Space **Settings -> Variables and secrets**, add:
   - Secrets: `SOVEREIGN_API_KEY` (and/or `GROQ_API_KEY`, `GEMINI_API_KEY`), `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`.
   - Variable: `PUBLIC_BASE_URL=https://<your-space>.hf.space`.
4. On startup, the container automatically serves:
   - **Web Chat UI (RTL/LTR):** `https://<your-space>.hf.space/`
   - **Health Check:** `https://<your-space>.hf.space/health`
   - **Telegram Bot Webhook:** auto-registered at `https://<your-space>.hf.space/api/telegram/webhook`
5. Keep the Space warm on presentation day using a free 5-minute HTTP monitor (e.g., UptimeRobot pinging `/health`).

---

## 6. Cost Breakdown (`$0 / month`) & Rate-Limit Behavior

| Service / Component | Tier & Free Limits | Expected Monthly Cost | What Happens When a Limit Is Hit? |
|---|---|---:|---|
| **PDF Extraction & OCR** (`PyMuPDF`, `pdfplumber`, `Tesseract`) | Open-source, runs locally / at build time | **\$0** | No API limit. |
| **Embeddings** (`intfloat/multilingual-e5-small` on CPU) | Open-source, runs inside container (~470 MB) | **\$0** | No external rate limit. |
| **Vector & Sparse Search** (`FAISS CPU` + `rank_bm25`) | Open-source, local index (< 5 MB) | **\$0** | No external rate limit. |
| **Primary LLM — Sovereign Egypt (Qwen Free Tier)** | **4,000,000 free tokens** (~1,500–2,000 RAG turns) | **\$0** | Automatic instant failover to **Groq Free Tier**. |
| **Fallback LLM 1 — Groq Free Tier** (`llama-3.3-70b-versatile`) | ~30 req/min, ~1,000 req/day, ~100K tokens/day | **\$0** | Automatic instant failover to **Google Gemini Free Tier**. |
| **Fallback LLM 2 — Google Gemini Free Tier** (`gemini-2.5-flash`) | ~10–15 req/min, ~250–1,000 req/day | **\$0** | Automatic graceful **Extractive Fallback** (returns top grounded chunks + citations with zero LLM, no crash/stack trace). |
| **Hosting — Hugging Face Spaces (Docker CPU Basic)** | 2 vCPU, 16 GB RAM, unlimited public traffic | **\$0** | Sleeps after 48h inactivity; prevented via free `/health` ping; wakes automatically on first request. |
| **Telegram Bot API** | Free (up to 30 msg/sec) | **\$0** | Per-user sliding-window rate limit (15 msg/min) returns a polite wait notice. |
| **Total** | | **\$0 / month** | |

---

## 7. Evaluation & Branch Comparison (`main` vs `no-llm`)

Run the 26-question bilingual evaluation suite (`eval/questions.json` — covering English, MSA Arabic, Egyptian Arabic, unpublished/outdated traps, OCR-scanned sections, and 4 out-of-scope questions):

```bash
python eval/run_eval.py --tag main
```

*(Detailed 26-question results table and `main` vs `no-llm` comparison table are generated into `eval/results/` and embedded here once evaluated with live keys.)*
