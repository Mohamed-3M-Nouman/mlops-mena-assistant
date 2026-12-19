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