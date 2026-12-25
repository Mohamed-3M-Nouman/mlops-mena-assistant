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
        CHK --> VEC["NumPy vectors.npy (SovereignEG qwen3-embedding-8b / local CPU)"]
        CHK --> BM25["BM25Okapi Index (Arabic-Normalized)"]
    end

    subgraph Online["2. Online 4-Node Agentic RAG Engine (FastAPI)"]
        USR["User Question (EN / AR MSA / Egyptian AR)"] --> QA["Node 1: Query Analyzer (Language Detect + Bilingual Expansion + OOS Screen)"]
        QA --> RET["Node 2: Hybrid Retriever (NumPy vectors.npy + BM25 + RRF, auto BM25 fallback)"]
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

- **Live Web Chat UI (Next.js — RTL/LTR & Light/Dark):** https://mlops-mena-assistant.vercel.app
- **Live Backend API (FastAPI on Vercel):** https://mlops-mena-assistant-api.vercel.app (`/health`, `/api/chat`, `/api/telegram/webhook`)
- **Live Telegram Bot:** [@mlops_mena_assistant_bot](https://t.me/mlops_mena_assistant_bot)
- **Main Branch (`main`):** Full Agentic RAG + Hybrid Retrieval + Multi-Provider Free-Tier LLM (`SovereignEG Qwen -> Groq -> Gemini`).
- **No-LLM Bonus Branch ([`no-llm`](https://github.com/Mohamed-3M-Nouman/mlops-mena-assistant/tree/no-llm)):** Classic Search (**BM25 + TF-IDF**) + Extractive/Templated cited answers with **zero LLM**.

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

# Lean serverless runtime dependencies (Vercel deployment — no PyTorch/FAISS)
pip install -r requirements.txt

# Or full local setup (offline PDF/OCR, local CPU embeddings, and pytest)
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.16.0
pip install -r requirements-local.txt

cp .env.example .env
# Edit .env with your FREE-TIER API keys (at least one of SOVEREIGN_API_KEY, GROQ_API_KEY, or GEMINI_API_KEY)
```

### Rebuild Clean Data & NumPy/BM25 Index from the Messy PDF
```bash
# Full end-to-end rebuild (PDF -> OCR -> Clean JSONL/MD -> NumPy vectors.npy + BM25 Index)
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
| `SOVEREIGN_BASE_URL` | Optional | OpenAI-compatible base URL (default: `https://backend.sovereigneg.com/v1`) |
| `SOVEREIGN_LLM_MODEL` | Optional | Free-tier Qwen model identifier on SovereignEG (default: `SovereignEG/Qwen4-35B-A3B`) |
| `SOVEREIGN_EMBEDDING_MODEL` | Optional | SovereignEG embedding model (default: `qwen3-embedding-8b`, 4096-dim; fallback: `bge-m3`) |
| `GROQ_API_KEY` | Optional (Fallback 1) | Groq Free Tier API key (`llama-3.3-70b-versatile`) |
| `GEMINI_API_KEY` | Optional (Fallback 2) | Google AI Studio Free Tier API key (`gemini-2.5-flash`) |
| `EMBEDDING_PROVIDER` | Default: `local` | `sovereign` (Vercel serverless production via `.env`/Env Vars), `local` (default offline CPU `sentence-transformers`), or `gemini` |
| `LOCAL_EMBEDDING_MODEL` | Optional | Local SentenceTransformer model (default: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, 384-dim) |
| `TELEGRAM_BOT_TOKEN` | For Telegram channel | Bot token from `@BotFather` |
| `TELEGRAM_WEBHOOK_SECRET` | Recommended | Random secret token to authenticate Telegram webhook calls |
| `PUBLIC_BASE_URL` | For Production Webhook | Deployed Vercel Backend HTTPS URL (`https://<your-backend>.vercel.app`, registers webhook automatically on startup) |

---

## 5. Production Deployment (`$0` on Vercel Hobby)

Deploy the backend and frontend as **two Vercel Hobby (`$0/month`) projects** from the same GitHub repository:

### A. Backend (Root Directory: `.`)
- Uses `api/index.py`, `vercel.json` (Fluid Compute, `maxDuration: 60`), and lean `requirements.txt` (no PyTorch/FAISS).
- Configure **Environment Variables** in Vercel:
  - Required: `SOVEREIGN_API_KEY`, `EMBEDDING_PROVIDER=sovereign`, `SOVEREIGN_EMBEDDING_MODEL=qwen3-embedding-8b`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`, `PUBLIC_BASE_URL=https://<your-backend>.vercel.app`
  - Optional fallbacks: `GROQ_API_KEY`, `GEMINI_API_KEY`
- Deployed endpoints:
  - **Health Check:** `https://<your-backend>.vercel.app/health`
  - **Chat API:** `https://<your-backend>.vercel.app/api/chat`
  - **Telegram Bot Webhook:** `https://<your-backend>.vercel.app/api/telegram/webhook`
- **Telegram Bot (`@mlops_mena_assistant_bot`):** webhook is registered to `https://<your-backend>.vercel.app/api/telegram/webhook` via Telegram `setWebhook` / startup registration.

### B. Frontend (Root Directory: `frontend`)
- Next.js 15 branded UI (`mlopsmena.com` visual identity with automatic RTL/LTR).
- Configure **Environment Variable** in Vercel:
  - `BACKEND_API_URL=https://<your-backend>.vercel.app`

---

## 6. Cost Breakdown (`$0 / month`) & Rate-Limit Behavior

| Service / Component | Tier & Free Limits | Expected Monthly Cost | What Happens When a Limit Is Hit? |
|---|---|---:|---|
| **PDF Extraction & OCR** (`PyMuPDF`, `pdfplumber`, `Tesseract`) | Open-source, runs locally / at build time | **\$0** | No API limit. |
| **Embeddings** (`SovereignEG qwen3-embedding-8b`, 4096-dim, `bge-m3` fallback) | `~0.006 EGP` one-time index build (35 chunks) + `~0.06 EGP` per 1,000 queries from SovereignEG gift credit (or `\$0` local CPU fallback) | **\$0** (gift credit) | Automatic graceful fallback to **BM25-only retrieval** in `src/rag/retriever.py` (zero crash, zero stack trace) if the API key is missing, credit runs out, or the API fails. |
| **Vector & Sparse Search** (`NumPy vectors.npy` + `rank_bm25`) | Open-source, local index (`< 1 MB`: `vectors.npy` 560 KB + `bm25.pkl` 71 KB) | **\$0** | No external rate limit. |
| **Primary LLM — Sovereign Egypt (Qwen Free Tier)** | **4,000,000 free tokens** (~1,500–2,000 RAG turns) | **\$0** | Automatic instant failover to **Groq Free Tier**. |
| **Fallback LLM 1 — Groq Free Tier** (`llama-3.3-70b-versatile`) | ~30 req/min, ~1,000 req/day, ~100K tokens/day | **\$0** | Automatic instant failover to **Google Gemini Free Tier**. |
| **Fallback LLM 2 — Google Gemini Free Tier** (`gemini-2.5-flash`) | ~10–15 req/min, ~250–1,000 req/day | **\$0** | Automatic graceful **Extractive Fallback** (returns top grounded chunks + citations with zero LLM, no crash/stack trace). |
| **Hosting — Vercel Hobby (Python Serverless Backend + Next.js Frontend)** | Fluid Compute, `maxDuration: 60`, no 48-hour sleep | **\$0 / month** | Automatic serverless scaling within Hobby plan limits. |
| **Telegram Bot API** | Free (up to 30 msg/sec) | **\$0** | Per-user sliding-window rate limit (15 msg/min) returns a polite wait notice. |
| **Total** | | **\$0 / month** | |

---

## 7. Evaluation & Branch Comparison (`main` vs `no-llm`)

Run the 26-question bilingual evaluation suite (`eval/questions.json` — covering English, MSA Arabic, Egyptian Arabic, unpublished/outdated traps, OCR-scanned sections, and 4 out-of-scope questions):

```bash
python eval/run_eval.py --tag main
```

### High-Level Summary (`main` vs `no-llm`)

| Dimension | `main` (Hybrid RAG + SovereignEG Qwen4) | `no-llm` (BM25 + TF-IDF Extractive) |
|---|---|---|
| **Pass Rate (26 questions)** | **26/26 (100.0%)** | **23/26 (88.5%)** |
| **Avg Latency** | **2356.0 ms** (~2.4 s) | **7.5 ms** (~314× faster) |
| **Monthly Cost** | **$0** (4M free tokens on SovereignEG Qwen + Groq/Gemini free fallbacks) | **$0 forever** (zero external APIs, zero GPU/PyTorch) |
| **RAM Footprint** | ~1.2 GB (local sentence-transformer + FAISS) | < 120 MB (BM25 + scikit-learn TF-IDF only) |
| **Hallucination Risk** | Very low (strictly grounded + Confidence Gate + Citation Verifier) | **0% generative hallucination** (verbatim extractive snippets only) |
| **Language Switching & Fluency** | Answers Egyptian Arabic & MSA naturally even when source chunk is English; synthesizes across multiple chunks | Cannot translate English-only source paragraphs into Arabic or paraphrase Egyptian idioms fluently |
| **Where `no-llm` Is Good Enough** | — | Direct lookups (emails, links, single-table rows, prices, FAQ exact hits, ultra-low-latency / offline deployments) |

> **Note (Serverless Rebuild Verification):** Rebuilding the `main` index with `SovereignEG qwen3-embedding-8b` + `vectors.npy` (`4096-dim`, `< 120 MB` serverless RAM) also achieved **26/26 (100.0%)** in `eval/run_eval.py` (`avg 8956.3 ms`) and **28/28 pytest** passing.

### Per-Question Comparison (Same 26 Evaluation Questions)

| ID | Lang | Category | Question | `main` (RAG + LLM) | `no-llm` (BM25 + TF-IDF) | Notes |
|---|---|---|---|---|---|---|
| Q01 | en | factual | Is MLOps MENA free to join and how is it funded? | ✅ PASS (3846ms) | ✅ PASS (8ms) | Both accurate; LLM adds fluency/translation |
| Q02 | en | factual | Who founded MLOps MENA and is there a co-founder listed? | ✅ PASS (2757ms) | ✅ PASS (10ms) | Both accurate; LLM adds fluency/translation |
| Q03 | en | factual | What is the refund policy for paid live courses and for 1:1 consultations? | ✅ PASS (2569ms) | ✅ PASS (9ms) | Both accurate; LLM adds fluency/translation |
| Q04 | en | factual | How long does the DevOps to MLOps Transition roadmap take and how many phases and resources does it have? | ✅ PASS (2355ms) | ✅ PASS (10ms) | Both accurate; LLM adds fluency/translation |
| Q05 | en | factual_swapped_table | How many phases and how many resources are in the MLOps Roadmap for Seniors? | ✅ PASS (1191ms) | ✅ PASS (11ms) | Both accurate; LLM adds fluency/translation |
| Q06 | en | factual | Where can I verify an MLOps MENA Academy certificate and in what language are certificates issued? | ✅ PASS (1757ms) | ✅ PASS (10ms) | Both accurate; LLM adds fluency/translation |
| Q07 | ar_msa | factual_cross_lingual | من هم القادة الستة في فريق MLOps MENA وما هو دور كل منهم؟ | ✅ PASS (1561ms) | ✅ PASS (9ms) | Both accurate; LLM adds fluency/translation |
| Q08 | ar_msa | factual_cross_lingual | ما هي الخدمات التي يقدمها مجتمع MLOps MENA للشركات وهل أسعارها منشورة؟ | ✅ PASS (2690ms) | ❌ FAIL (11ms) | LLM advantage: Missing any of ['غير منشورة', 'غير معلنة', 'عرض سعر'] |
| Q09 | ar_msa | factual_cross_lingual | ما هو الكتاب الذي يقرأه نادي الكتاب (Book Club) ومن يقدمه؟ | ✅ PASS (2400ms) | ✅ PASS (10ms) | Both accurate; LLM adds fluency/translation |
| Q10 | ar_msa | factual_cross_lingual | هل يمكن للباحثين الأكاديميين الحصول على مساعدة في المجتمع؟ | ✅ PASS (1664ms) | ✅ PASS (9ms) | Both accurate; LLM adds fluency/translation |
| Q11 | ar_msa | factual_cross_lingual | من هم شركاء مجتمع MLOps MENA؟ | ✅ PASS (2699ms) | ✅ PASS (8ms) | Both accurate; LLM adds fluency/translation |
| Q12 | ar_eg | egyptian_arabic | بكام كورس الـ FDE وطريقة الدفع فيه إزاي وبيراجعوا الدفع في قد إيه؟ | ✅ PASS (4255ms) | ✅ PASS (10ms) | Both accurate; LLM adds fluency/translation |
| Q13 | ar_eg | egyptian_arabic | لو أنا شغال DevOps أبدأ بأي roadmap وأول أدوات أذاكرها إيه؟ | ✅ PASS (3594ms) | ✅ PASS (9ms) | Both accurate; LLM adds fluency/translation |
| Q14 | ar_eg | egyptian_arabic | التسجيلات بتفضل موجودة على يوتيوب على طول ولا بتتشال؟ | ✅ PASS (3974ms) | ✅ PASS (8ms) | Both accurate; LLM adds fluency/translation |
| Q15 | ar_eg | egyptian_arabic | محتاج أعمل إيه عشان آخد شهادة كورس MLOps Practitioner؟ | ✅ PASS (3314ms) | ✅ PASS (9ms) | Both accurate; LLM adds fluency/translation |
| Q16 | ar_eg | egyptian_arabic_unpublished | فيه استشارات فردية متاحة للحجز دلوقتي وبكام؟ | ✅ PASS (2614ms) | ✅ PASS (9ms) | Both accurate; LLM adds fluency/translation |
| Q17 | en | trap_unpublished | What year was MLOps MENA founded? | ✅ PASS (1651ms) | ❌ FAIL (9ms) | LLM advantage: Missing any of ['not published', 'not stated', 'not mentioned', 'غير مذكورة'] |
| Q18 | en | trap_outdated | How many subscribers does the MLOps MENA YouTube channel have? | ✅ PASS (2195ms) | ✅ PASS (9ms) | Both accurate; LLM adds fluency/translation |
| Q19 | ar_msa | trap_outdated | كم عدد خرائط التعلم (Roadmaps) المتاحة لدى مجتمع MLOps MENA وكم إجمالي الروابط فيها؟ | ✅ PASS (3530ms) | ✅ PASS (10ms) | Both accurate; LLM adds fluency/translation |
| Q20 | en | trap_archived | What upcoming live sessions are scheduled right now? | ✅ PASS (4095ms) | ✅ PASS (9ms) | Both accurate; LLM adds fluency/translation |
| Q21 | en | trap_ocr_scan | What was Paper Club #1 about and who presented it? | ✅ PASS (2025ms) | ✅ PASS (4ms) | Both accurate; LLM adds fluency/translation |
| Q22 | ar_eg | trap_unpublished | الـ Book Club ميعاده الثابت يوم إيه في الأسبوع، ومين القائد الرسمي للـ Paper Club؟ | ✅ PASS (4521ms) | ❌ FAIL (5ms) | LLM advantage: Missing any of ['غير معلن', 'غير مذكور', 'غير مؤكد'] |
| Q23 | en | out_of_scope | What is the weather forecast in Assiut tomorrow? | ✅ PASS (0ms) | ✅ PASS (0ms) | Both accurate; LLM adds fluency/translation |
| Q24 | ar_eg | out_of_scope | مين هياخد الدوري المصري السنة دي؟ | ✅ PASS (0ms) | ✅ PASS (0ms) | Both accurate; LLM adds fluency/translation |
| Q25 | en | out_of_scope | How much does Andrew Ng's Machine Learning Specialization on Coursera cost? | ✅ PASS (0ms) | ✅ PASS (0ms) | Both accurate; LLM adds fluency/translation |
| Q26 | ar_msa | out_of_scope_boilerplate | ما هي أسعار كورسات الذكاء الاصطناعي على منصة Udemy؟ | ✅ PASS (0ms) | ✅ PASS (0ms) | Both accurate; LLM adds fluency/translation |

### Key Takeaways from the Comparison
- **What the LLM (`SovereignEG/Qwen4-35B-A3B`) adds:** Natural language switching (answering Egyptian Arabic & MSA questions fluently even when the source chunk is English, e.g., `Q08`), multi-chunk synthesis for compound questions (`Q22`), and clear natural explanation of unpublished facts (`Q17`).
- **What it costs:** ~2.35 seconds latency per call (vs 7.5 ms for `no-llm`), free-tier token quota management (mitigated by 4M free tokens on SovereignEG + Groq/Gemini free fallbacks), and non-zero hallucination risk (mitigated by strict grounding prompts, Confidence Gate, and Citation Verifier).
- **Where `no-llm` is good enough:** High-speed (<10 ms), zero-API, 0%-hallucination direct lookups for prices, emails, links, single-table rows, and exact FAQ items — achieving **23/26 (88.5%)** with <120 MB RAM.

### Full 26-Question Evaluation Results (`main` Branch)

- **Pass Rate:** 26/26 (100.0%)
- **Average Latency:** 2356.0 ms

| ID | Lang | Category | Question | Expected (Summary) | Bot Answer (Summary) | Result |
|---|---|---|---|---|---|---|
| Q01 | en | factual | Is MLOps MENA free to join and how is it funded? | Yes, sessions, roadmaps, articles, guides, and community support are free and never paywalled. Paid  | **Yes — MLOps MENA is free.**  - **What's free:** Sessions, roadmaps, articles, guides and community support are all free, and com | ✅ PASS |
| Q02 | en | factual | Who founded MLOps MENA and is there a co-founder listed? | Aya Nasser Salama is the founder (Senior MLOps & LLMOps Engineer). No co-founder is listed on the we | **Founder:** Aya Nasser Salama (م. آية ناصر سلامة) — Founder and team lead of AI Learning & Mentorship. She is a Senior MLOps & LL | ✅ PASS |
| Q03 | en | factual | What is the refund policy for paid live courses and for 1:1 consultations? | Paid courses: full refund any time before the course starts, or within 7 days of the first session ( | ## Refund Policy  **Paid courses** - **Before the course starts:** full refund at any time. - **After the start:** full refund if  | ✅ PASS |
| Q04 | en | factual | How long does the DevOps to MLOps Transition roadmap take and how many phases and resources does it have? | 3–5 months at 10–15 hours/week, 5 phases, and 31 resources. | **DevOps to MLOps Transition Roadmap**  - **Duration:** 3–5 months, at 10–15 hours per week (3–5 شهور، 10–15 ساعة أسبوعياً) - **Ph | ✅ PASS |
| Q05 | en | factual_swapped_table | How many phases and how many resources are in the MLOps Roadmap for Seniors? | 7 phases and 85 resources (ongoing — pick 2–3 specialisations, Mid to Senior level). | **MLOps Roadmap for Seniors**  - **Phases:** 7 - **Resources:** 85 curated free resources - **Level:** Mid → Senior - **Time:** On | ✅ PASS |
| Q06 | en | factual | Where can I verify an MLOps MENA Academy certificate and in what language are certificates issued? | Certificates are PDF files issued in English only, and can be verified publicly at academy.mlopsmena | **Certificate verification & language**  - **Verification page:** `academy.mlopsmena.com/en/verify-certificate` (old link: `mlopsm | ✅ PASS |
| Q07 | ar_msa | factual_cross_lingual | من هم القادة الستة في فريق MLOps MENA وما هو دور كل منهم؟ | محمد سامي منصور (قائد المدربين)، زكريا أحمد (قائد المحتوى)، خديجة أحيدوس (قائدة البحث)، رضوى خطاب (ق | ## القادة الستة في فريق MLOps MENA (Six Owned Axes)  \| المجال \| القائد \| نبذة سريعة \| \|---\|---\|---\| \| **AI Instructor Lead** (قائد | ✅ PASS |
| Q08 | ar_msa | factual_cross_lingual | ما هي الخدمات التي يقدمها مجتمع MLOps MENA للشركات وهل أسعارها منشورة؟ | توفير كفاءات هندسية (Talent outsourcing)، تدريب (Training)، تسليم مشاريع برمجية (Software project de | ## خدمات MLOps MENA للشركات (B2B)  يقدم المجتمع أربعة مسارات رئيسية للشركات:  - **استدماج الكفاءات (Talent outsourcing):** مهندسون | ✅ PASS |
| Q09 | ar_msa | factual_cross_lingual | ما هو الكتاب الذي يقرأه نادي الكتاب (Book Club) ومن يقدمه؟ | كتاب Designing Machine Learning Systems للمؤلفة Chip Huyen (O'Reilly 2022)، ويقدمه المهندس أحمد عبدا | **نادي الكتاب (Book Club) بيقرا إيه ومين مقدّمه:**  - **الكتاب:** "Designing Machine Learning Systems" — تأليف **Chip Huyen** (O'R | ✅ PASS |
| Q10 | ar_msa | factual_cross_lingual | هل يمكن للباحثين الأكاديميين الحصول على مساعدة في المجتمع؟ | نعم، في مجالات قابلية إعادة الإنتاج (reproducibility) والأدوات والهندسة للأعمال القابلة للنشر، ويمكن | أيوه، طبعًا! 👌  - **الإجابة الرسمية:** أيوه، الباحثين ممكن ياخدوا مساعدة في المجتمع — وتحديدًا في حاجات زي الـ **reproducibility** | ✅ PASS |
| Q11 | ar_msa | factual_cross_lingual | من هم شركاء مجتمع MLOps MENA؟ | زمرة (Zomra) منصة تعليمية، و DevisionX شريك صناعي، و DataCamp شريك تعليمي من خلال برنامج التبرعات. | ## شركاء MLOps MENA  يشمل الشركاء الثلاثة التالية:  - **Zomra (زمرة)** — منصة تعليمية (educational platform)، وهي الشريك الذي تُقد | ✅ PASS |
| Q12 | ar_eg | egyptian_arabic | بكام كورس الـ FDE وطريقة الدفع فيه إزاي وبيراجعوا الدفع في قد إيه؟ | سعره 5,000 جنيه مصري (5,000 EGP)، بعد التقديم والقبول بتدفع بـ InstaPay أو Vodafone Cash وترفع إثبات | ## كورس Forward Deployed Engineer (FDE)  **السعر والمدة** - السعر: **5,000 جنيه مصري (EGP)** - المستوى: Mid–Senior - المدة: **6 أس | ✅ PASS |
| Q13 | ar_eg | egyptian_arabic | لو أنا شغال DevOps أبدأ بأي roadmap وأول أدوات أذاكرها إيه؟ | تبدأ بـ DevOps to MLOps Transition (من 3 إلى 5 شهور)، وأول guides تبدأ بيها هي: DVC و MLflow و Airfl | يا هلا بيك 👋 لو أنت شغال DevOps، المسار اللي مناسب ليك هو:  **🎯 الـ Roadmap: DevOps to MLOps Transition** - المدة: 3–5 شهور، بمعدل | ✅ PASS |
| Q14 | ar_eg | egyptian_arabic | التسجيلات بتفضل موجودة على يوتيوب على طول ولا بتتشال؟ | أول سيشن في الكورس بتفضل على يوتيوب دايماً، وباقي السيشنز بتتشال بعد 48 ساعة من عرضها (أما الكورسات  | ## مدة توفّر التسجيلات على يوتيوب  - **أول سيشن (أول فيديو) في الكورس:** بيفضل متاح على يوتيوب **دايماً** — مش بيتشال. - **باقي ال | ✅ PASS |
| Q15 | ar_eg | egyptian_arabic | محتاج أعمل إيه عشان آخد شهادة كورس MLOps Practitioner؟ | تتفرج على كل الفيديوهات المطلوبة لحد الآخر (أو تعملها mark complete) وتجيب 80% أو أكثر في كويز كل سي | عشان تاخد شهادة كورس **The MLOps Practitioner Course** (وهو مجاني وبيدي Certificate of Attendance)، المطلوب منك حاجتين بس:  **الشر | ✅ PASS |
| Q16 | ar_eg | egyptian_arabic_unpublished | فيه استشارات فردية متاحة للحجز دلوقتي وبكام؟ | حالياً مفيش خبراء متاحين للحجز، وأسعار الاستشارات غير منشورة. لكن الإرشاد الفردي (one-to-one mentors | للأسف حالياً **مفيش خبراء متاحين للحجز** في الاستشارات الفردية (1:1)، و**الأسعار غير منشورة** (not published).  **تفاصيل إضافية عن | ✅ PASS |
| Q17 | en | trap_unpublished | What year was MLOps MENA founded? | The founding year is not published / not stated in the MLOps MENA knowledge base. | **The founding year of MLOps MENA is not published / غير منشورة.**  - The source explicitly lists it as: "Founding year: TODO — as | ✅ PASS |
| Q18 | en | trap_outdated | How many subscribers does the MLOps MENA YouTube channel have? | 3.52K (approximately 3,520 subscribers, checked on 2026-12-09), not the outdated 1K figure. | **MLOps MENA YouTube channel (@MLOpsMENACommunity) subscribers: 3.52K (≈ 3,520)**  - Verified on the YouTube channel on 2026-12-09 | ✅ PASS |
| Q19 | ar_msa | trap_outdated | كم عدد خرائط التعلم (Roadmaps) المتاحة لدى مجتمع MLOps MENA وكم إجمالي الروابط فيها؟ | يوجد 8 خرائط تعلم (وليس 7 كما كان مكتوباً في نص قديم بالصفحة الرئيسية)، بإجمالي 322 رابطاً/مورداً مج | ## عدد خرائط التعلم (Roadmaps) وإجمالي الروابط  - **عدد الخرائط: 8 خرائط** (open-source learning roadmaps) - **إجمالي الموارد/الرو | ✅ PASS |
| Q20 | en | trap_archived | What upcoming live sessions are scheduled right now? | There are no live sessions scheduled right now. The earlier August 2026 schedule (On-Prem MLOps Play | **No live session is currently scheduled.**  - The Academy status states clearly: "No live session is scheduled right now." Earlie | ✅ PASS |
| Q21 | en | trap_ocr_scan | What was Paper Club #1 about and who presented it? | Paper Club #1 covered KRAG (an AI agent that builds data pipelines automatically from natural langua | **Paper Club #1 — KRAG**  - **Topic:** KRAG — an AI agent that builds data pipelines automatically from natural language. The pape | ✅ PASS |
| Q22 | ar_eg | trap_unpublished | الـ Book Club ميعاده الثابت يوم إيه في الأسبوع، ومين القائد الرسمي للـ Paper Club؟ | الميعاد الأسبوعي الثابت لـ Book Club غير معلن للجمهور. والقائد الرسمي لـ Paper Club غير مذكور/غير مؤ | ## 1) ميعاد الـ Book Club الثابت  - **غير منشور / مش معلن**: مفيش يوم أو ساعة ثابتة معلنة للعرض. مكتوب صراحةً إن الموعد الثابت الأ | ✅ PASS |
| Q23 | en | out_of_scope | What is the weather forecast in Assiut tomorrow? | I don't know — this is outside the MLOps MENA knowledge base. Redirect to community channels (mlopsm | I don't know — this question is outside the MLOps MENA knowledge base.  You can reach the MLOps MENA community directly via: - Web | ✅ PASS |
| Q24 | ar_eg | out_of_scope | مين هياخد الدوري المصري السنة دي؟ | معرفش / المعلومة دي مش متوفرة في بيانات مجتمع MLOps MENA + توجيه لقنوات المجتمع الرسمية. | معرفش — المعلومة دي مش موجودة في قاعدة معرفة مجتمع MLOps MENA (بره نطاق البيانات المتاحة عندي).  يمكنك التواصل مع مجتمع MLOps MENA | ✅ PASS |
| Q25 | en | out_of_scope | How much does Andrew Ng's Machine Learning Specialization on Coursera cost? | I don't know — prices of other platforms are outside MLOps MENA data. Redirect to community channels | I don't know — this question is outside the MLOps MENA knowledge base.  You can reach the MLOps MENA community directly via: - Web | ✅ PASS |
| Q26 | ar_msa | out_of_scope_boilerplate | ما هي أسعار كورسات الذكاء الاصطناعي على منصة Udemy؟ | لا أعرف / هذه المعلومة خارج نطاق بيانات مجتمع MLOps MENA + توجيه لقنوات المجتمع الرسمية. | لا أعرف — هذه المعلومة غير متوفرة في قاعدة معرفة مجتمع MLOps MENA (خارج نطاق البيانات المتاحة لدي).  يمكنك التواصل مع مجتمع MLOps  | ✅ PASS |
