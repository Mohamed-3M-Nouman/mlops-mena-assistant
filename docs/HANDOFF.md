# Project Handoff & Context — MLOps MENA Agentic RAG Assistant

> Use this file as the single source of truth when opening a new chat inside the workspace `C:\Users\anew3\Desktop\Projects\mlops-mena-assistant`.
> Reference to the initial build session: [Parent Conversation](conversation://ebd101c8-2683-48ca-a2d0-40b2a2ebdc28)

---

## 1. Agreed Decisions & Constraints

- **Developer & Timeline:** Solo developer. Final exams start **2026-12-29**; submission deadline is before **2026-12-30**. Core build & evaluation are already finished locally with full buffer days ahead of exams.
- **Bandwidth / Mobile Data Rule:** Avoid downloads **> 100 MB** when on mobile data. Always set `HF_HUB_OFFLINE=1` locally so `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` loads from the existing local cache (0 MB download).
- **LLM Stack ($0 Free Tiers Only — Strict Rubric Compliance):**
  - **Primary:** Sovereign Egypt (`SovereignEG`) — `SovereignEG/Qwen4-35B-A3B` via `https://backend.sovereigneg.com/v1` (**4,000,000 free tokens**; do NOT require any paid EGP credits).
  - **Fallback 1:** Groq Free Tier (`llama-3.3-70b-versatile`).
  - **Fallback 2:** Google Gemini Free Tier (`gemini-2.5-flash`).
  - **Zero-Downtime Fallback:** Extractive grounded excerpts + citations if all LLM APIs hit rate limits.
- **Embeddings ($0):** Default `local` (`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, CPU, 384-dim, $0 forever). Provider interface in `src/rag/embeddings.py` also supports `sovereign` (only if free tier) and `gemini` (`gemini-embedding-001`).
- **Dual Production Channels (for 15/15 deployment points):**
  - **Web Chat UI / Widget** (auto RTL for Arabic + LTR for English, citation badges)
  - **Telegram Bot** (Webhook at `/api/telegram/webhook`, plus local `--poll` mode)
  - Both hosted together via `Dockerfile` on **Hugging Face Spaces (Docker SDK — CPU Basic, 2 vCPU, 16 GB RAM Free — $0/month)**.

---

## 2. What Is Already Completed & Verified

### Git Branches (clean, zero secrets committed — `.env` is gitignored)
- **`main`:** Complete Agentic RAG system, ingestion pipeline, hybrid retrieval, FastAPI + RTL Web UI, Telegram webhook, `Dockerfile`, pinned `requirements.txt`, evaluation suite, and complete `README.md`.
- **`no-llm` (`a43624c`):** Bonus branch using pure classic search (`BM25Okapi` + word/char `TfidfVectorizer`) + extractive/templated answers with **zero LLM and zero PyTorch**.

### Verified Results
- **PDF Ingestion & Cleaning (`tests/test_cleaning.py` — 9/9 PASSED):**
  - Hybrid extractor (`src/ingestion/extract.py`): `PyMuPDF` + `pdfplumber` + 4-thread parallel `Tesseract 5.4.0` (`ara+eng`, `tessdata_best`) for broken Arabic Type3 fonts and Pages 6 & 15 raster scan images.
  - Programmatic cleaning produced **35 structured clean documents** committed in `data/processed/knowledge_base_clean.jsonl`, `data/processed/knowledge_base_clean.md`, and `data/processed/cleaning_report.json`:
    - 38 headers/footers & 20 boilerplate blocks removed (Lorem ipsum, cookies, disclaimers, Appendix C Glossary).
    - Swapped printed page footers on PDF Pages 16 & 17 fixed (anchored to true 1-based PDF indices).
    - Merged split tables: Section 2 Statistics (Pages 3–4, 4 stale rows dropped) & Section 7 Roadmaps (Pages 11–12, double column-swap `Time↔Level` and `Res.↔Phases` fixed; verified **8 rows, 322 total resources**).
    - Page 6 (`3c` Team Members) & Page 15 (`Paper Club`) OCR scans extracted and repaired.
    - Page 10 deduplicated while preserving unique LLMOps syllabus, Other Courses, and 6.3 Learning Paths.
    - Page 13 `ARCHIVED` August 2026 schedule, Page 14 `OLD` 1K block, and Page 19 `Appendix A` dropped.
    - Page 16 scrambled FAQ (10 Q/A pairs, including inverted & cross-swapped Q4/Q5) programmatically re-paired.
- **Hybrid Retrieval & API Tests (`pytest -v tests` — 26/26 PASSED):**
  - 35 chunks indexed in `data/index/` (FAISS `IndexFlatIP` + `BM25Okapi` + RRF).
- **26-Question Bilingual Benchmark (`eval/questions.json`):**
  - **`main` (`SovereignEG/Qwen4-35B-A3B`):** **26/26 (100.0%)**, avg latency **2,356 ms**.
  - **`no-llm` (BM25 + TF-IDF):** **23/26 (88.5%)**, avg latency **7.5 ms** (314× faster, 0% generative hallucination, <120 MB RAM).
  - Full tables & analysis are already embedded in `README.md` and saved under `eval/results/`.

---

## 3. Local Environment State (Already Configured on This Machine)

- Python virtual environment: `.venv\` (Python 3.11.9, CPU PyTorch `2.16.0+cpu`, all pinned packages installed).
- Tesseract OCR: `C:\Program Files\Tesseract-OCR\tesseract.exe` + local `.tessdata\` (`ara.traineddata`, `eng.traineddata` from `tessdata_best`, gitignored).
- `.env` (gitignored): `SOVEREIGN_API_KEY`, `SOVEREIGN_BASE_URL`, `SOVEREIGN_LLM_MODEL`, and `LOCAL_EMBEDDING_MODEL` are already set. `GROQ_API_KEY`, `GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`, and `PUBLIC_BASE_URL` are ready to be filled in before production deploy.

### Quick Local Run (0 MB Download)
```powershell
cd C:\Users\anew3\Desktop\Projects\mlops-mena-assistant
$env:HF_HUB_OFFLINE = "1"
.\.venv\Scripts\uvicorn.exe src.api.main:app --host 127.0.0.1 --port 7860
```

---

## 4. Remaining Steps Before Submission (Deploy on Wi-Fi)

1. **GitHub:** Create a public (or organizer-shared) GitHub repository and push BOTH branches:
   ```powershell
   git remote add origin <YOUR_GITHUB_REPO_URL>
   git push -u origin main
   git push -u origin no-llm
   ```
2. **Free Keys & Bot:**
   - Create a Telegram bot via `@BotFather` -> copy `TELEGRAM_BOT_TOKEN`.
   - (Optional but recommended for rubric rate-limit fallback) Add free `GROQ_API_KEY` and/or `GEMINI_API_KEY`.
3. **Deploy to Hugging Face Spaces ($0):**
   - Create a **Docker (Blank)** Space on **CPU basic (2 vCPU, 16 GB RAM — Free)**.
   - Push `main` to the Space repo.
   - In Space **Settings → Variables & Secrets**, add `SOVEREIGN_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`, `PUBLIC_BASE_URL=https://<your-space>.hf.space` (plus optional `GROQ_API_KEY`, `GEMINI_API_KEY`).
   - Verify `GET /health`, live Web Chat UI (Arabic RTL + English LTR), and live Telegram Bot from phone & desktop.
   - Set up a free 5-minute `/health` ping (e.g., UptimeRobot) so the Space stays warm on grading day.
4. **Final README Update:** Fill in the live Web URL and `@TelegramBotUsername` in Section 2 of `README.md`, commit & push!
