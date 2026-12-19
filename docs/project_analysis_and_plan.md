# تحليل كامل وخطة تنفيذ مشروع: MLOps MENA Agentic RAG Assistant

> **الموعد المستهدف للانتهاء:** إنهاء البناء والنشر بحلول **26 ديسمبر 2026**، مع **يومي Buffer كاملين (27 و 28 ديسمبر)** للمشاكل غير المتوقعة والمراجعة، ليكون المشروع جاهزاً 100% **قبل بداية الامتحانات يوم 29 ديسمبر** (وقبل موعد التسليم يوم 30).
> **مسار المشروع:** `C:\Users\anew3\Desktop\Projects\mlops-mena-assistant` (عمل فردي + Git Repo محلي جاهز للرفع على GitHub).
> **الهدف:** بناء مساعد ذكي بنظام **Agentic RAG** ثنائي اللغة (عربي فصحى + عامية مصرية + إنجليزي) يجيب بدقة وبدون هلوسة مع ذكر المصادر (القسم + رقم الصفحة) من ملف المعرفة `mlops-mena-knowledge-base-messy.pdf`، ونشره في الـ Production على **قناتين (Telegram Bot + Web Chat Widget)** بتكلفة **\$0 شهرياً**، مع فرع **no-LLM** للمقارنة — لاستهداف **95–100 / 100** في التقييم.

---

## 1. ملخص المتطلبات وتحليل معايير التقييم (Rubric Strategy — 100 نقطة)

| المعيار | الدرجة | ماذا يريد المحكّمون فعلاً؟ | استراتيجيتنا لضمان الدرجة الكاملة |
|---|---:|---|---|
| **1. جودة تنظيف البيانات (Data Cleaning)** | 15 | Pipeline برمجي (ممنوع التعديل اليدوي) يعالج كل فخاخ الـ PDF ويعيد البناء من الصفر، مع رفع الناتج النظيف في الـ Repo. | معالجة برمجية لكل الـ 19 صفحة + OCR للصور الممسوحة + اختبارات تحقق آلية (Assertions) + حفظ `JSONL` و `Markdown` وتقرير تنظيف. |
| **2. جودة الاسترجاع والمصادر (Retrieval & Citations)** | 15 | Chunking ذكي بـ Metadata (القسم + الصفحة)، استرجاع دقيق باللغتين، ومصدر صحيح في كل إجابة. | Chunking هيكلي (Section/FAQ/Table-aware) + Hybrid Search (**Dense + BM25 + RRF**) + Reranker + التحقق البرمجي من صحة الاستشهاد. |
| **3. منع الهلوسة والتقييم (No Hallucination)** | 15 | لا معلومات من خارج الملف، رفض الأسئلة خارج النطاق مع توجيه للقنوات، ذكر أن المعلومات غير المنشورة «غير منشورة»، عدم ذكر أرقام قديمة، و20+ سؤال تقييم. | Confidence Gate قبل الـ LLM + System Prompt صارم + Verification Node + حذف/توسيم كل البيانات القديمة + مجموعة تقييم من **25+ سؤال** تغطي كل الفخاخ. |
| **4. النشر الفعلي (Production Deployment)** | 15 | **ملاحظة حاسمة في الـ Rubric:** قناة واحدة فقط = حد أقصى **12/15**، قناتين معاً (Telegram + Web) = إمكانية **15/15**! بدون تشغيل اللابتوب وبدون Stack Traces. | نشر **كلا القناتين** (Telegram Bot + Web Chat Widget) على سيرفر مجاني 24/7 مع معالجة أخطاء نظيفة وزمن استجابة سريع. |
| **5. التكلفة ≈ \$0 وتفصيلها** | 10 | Open-source / Free tiers فقط، CPU-friendly، توثيق حدود كل خدمة + **ماذا يحدث عند الوصول للحد المجاني**. | جدول تفصيلي في الـ README + آلية **Automatic Fallback** (مثلاً Groq → Gemini Free Tier) مع رسالة لطيفة لو انتهت الكوتا. |
| **6. التعامل مع العربي والإنجليزي** | 10 | فصحى + عامية مصرية + إنجليزي، الرد بنفس لغة المستخدم، **دعم RTL في الويب**، و**Cross-language Retrieval** (سؤال عربي يجلب نصاً إنجليزياً والعكس). | Embeddings متعددة اللغات (`multilingual-e5`) + Query Expansion ثنائي اللغة + تحديد اتجاه `dir="rtl"` تلقائياً في شات الويب. |
| **7. جودة الكود والـ README وإعادة الإنتاج** | 10 | كود منظم، Dependencies مثبّتة، بدون Secrets، أي محكّم يقدر يعيد بناء الـ Index من الـ PDF باتباع الـ README. | هيكلة Modules واضحة، `requirements.txt` مثبّت، `.env.example`، وسكربت أمر واحد لإعادة البناء `python scripts/build_pipeline.py`. |
| **8. البونص: فرع `no-llm` والمقارنة** | 10 | Branch منفصل بدون أي LLM (BM25/TF-IDF + إجابات مستخرجة/قوالب) + جدول مقارنة على نفس أسئلة التقييم. | فرع `no-llm` مشترك في نفس البيانات النظيفة، مع سكربت يقارن تلقائياً الدقة، السرعة، التكلفة، ومخاطر الهلوسة بين النسختين. |
| **الإجمالي** | **100** | درجة النجاح: 60 | **الهدف: 95–100 / 100** |

---

## 2. الفحص العميق لملف المعرفة (`mlops-mena-knowledge-base-messy.pdf` — 19 صفحة)

بعد فحص **كل صفحة** من الـ 19 صفحة بصرياً ونصياً، تم اكتشاف **كل الفخاخ المخفية** في الملف — بعضها خطير جداً وقد يوقّع أي Pipeline تقليدي:

### أ. فخاخ خطيرة جداً على مستوى الملف بالكامل
1. **كسر النص العربي في الاستخراج المباشر:** النصوص العربية مخزنة بترتيب/أشكال حروف تتكسر وتتعكس عند الاستخراج العادي (خصوصاً في الفقرات المختلطة عربي + إنجليزي). يجب اختبار `PyMuPDF` و `pdfplumber` وتطبيق `NFKC` + تصحيح اتجاه BiDi أو fallback بـ OCR ومقارنة الدقة برمجياً.
2. **صندوقان ممسوحان ضوئياً كصور (Scanned OCR Boxes) — لا يظهران في الاستخراج النصي!**
   - **صفحة 6 (`3c. Team members by team (scanned list, OCR)`):** صورة تحتوي أسماء أعضاء الفرق الأربعة، وبها أخطاء OCR متعمّدة (`Tearm mernbers`, `Ahrned`, `Arnira`, `Elma- lawany`, `Ornar`, `Kha|il`, `P|atform`, `~~ end of scan ~~ 1111`).
   - **صفحة 15 (`Paper Club (scan)`):** صورة تحتوي تفاصيل حلقتي Paper Club (#1 KRAG و #2 Attention Is All You Need)، وبها أخطاء OCR متعمّدة (`C|ub`, `bui- lds`, `tearn`, `~31 rnin`, `A|l`, `Abdelaa|`, `comrnunity`).
   - **الأثر:** أي فريق لا يفعّل استخراج الصور + OCR (`Tesseract ara+eng`) + قواعد إصلاح أخطاء OCR برمجياً سيفقد معلومات أساسية (أعضاء الفرق + Paper Club)!
3. **تبديل أرقام الصفحات المطبوعة في صفحتي 16 و 17!**
   - **صفحة الـ PDF رقم 16** (`11. FAQ`) مطبوع في ذيلها **`Page 17 / 19`**!
   - **صفحة الـ PDF رقم 17** (`12. Policies — Refunds`) مطبوع في ذيلها **`Page 16 / 19`**!
   - **الحل:** نعتمد دائماً على رقم صفحة الـ PDF الحقيقي (`1-indexed`) كمرجع أساسي للاستشهاد، ونوثق هذا الفخ في الـ README.
4. **تبديل ترتيب الأعمدة في جدول الـ Roadmaps المقسوم بين صفحتي 11 و 12!**
   - **صفحة 11:** الأعمدة هي `Roadmap | Level | Time | Phases | Resources`
   - **صفحة 12:** الأعمدة انقلبت إلى `Roadmap (cont.) | Time | Level | Res. | Phases` (**تبديل مزدوج:** `Time ↔ Level` وأيضاً `Res. ↔ Phases`!).
   - **التحقق البرمجي:** بعد الدمج الصحيح حسب اسم العمود، يجب أن يكون عدد الصفوف **8** ومجموع عمود `Resources` يساوي بالضبط **322** (`34+51+31+88+6+19+8+85 = 322`).

### ب. خريطة الفخاخ صفحة بصفحة (Pages 1–19)

| الصفحة (PDF) | القسم | الفخاخ الموجودة | الإجراء البرمجي المطلوب |
|---:|---|---|---|
| **1** | الغلاف | metadata تصدير عشوائية، ختم `FINAL ✔ FINAL v2 ✔✔`، 3 صيغ لنفس التاريخ (`Dec 10th`, `١٠ ديسمبر ٢٠٢٦`, `10/12/2026`, `12-10-2026` US)، وصندوق **Disclaimer** قانوني. | حذف الـ Disclaimer والختم والـ metadata، توحيد التواريخ إلى `2026-12-10`. |
| **2** | 1. About the community | نص مختلط عربي+إنجليزي، أرقام عربية `٤٠٠٠+` مع `1.2k+`، أسماء متغيرة (`ML Ops Mena`), معلومة **غير منشورة**: `Founding year: TODO – ask someone / سنة التأسيس: غير مذكورة`. | توحيد الأرقام والأسماء، والاحتفاظ الصريح بأن **سنة التأسيس غير منشورة**. |
| **3–4** | 2. Statistics | جدول مقسوم على صفحتين (بدون Header في ص4)، خلية مدمجة لـ `LinkedIn followers`، صفوف **قديمة متعارضة**: `YouTube 1K` (قديم) مقابل `3.52K` (حالي)، `LinkedIn 5K+` مقابل `7,388`، `Roadmaps 7` مقابل `8`، `YouTube views 4K+` قديم. في ص4: فقرة `Interpretation` (رأي وليست حقيقة) + **2 Disclaimer Boxes** (إنجليزي وعربي). | دمج الجدولين، استبعاد/توسيم الصفوف القديمة، حذف صندوقي الـ Disclaimer، وتوسيم/إزالة جملة الرأي. الاحتفاظ بـ `Countries represented` و `Total events` = **غير منشور**. |
| **5** | 3. Team & leadership | جدول المؤسسة والمديرين + جدول القادة الستة (النسخة المعتمدة الحالية). ملاحظة: **لا يوجد co-founder مذكور**، و**Hossam Mohsen ليس له bio**. | حفظها كمصدر الفريق المعتمد مع تنسيق الجداول بوضوح. |
| **6** | 3b + 3c + Cookie | **`3b. Team (v1)`** نسخة قديمة مكررة (`DUPLICATE?` ناقصة حسام محسن) + **`3c` صورة Scan** بأخطاء OCR + **صندوق Cookie Notice**. | حذف `3b` وحذف Cookie Notice؛ تشغيل **OCR + تنظيف أخطاء OCR** على `3c` ودمجه مع القسم 3. |
| **7** | 4. Notes — content sync | ملاحظات مجمّعة بها صيغ تواريخ مختلطة (`10/11/2026`, `2026-12-04`, `Dec 8th`, `٢٨ نوفمبر ٢٠٢٦`)، سطر Action Items داخلي `AI: (1) fix homepage stats (2) dedupe this doc lol`، وذيل صفحة بالعربي `صفحة ٧`. | توحيد التواريخ والأرقام، تنظيف سطر الـ `AI: ... lol` الداخلي، وتوضيح أن المرجع الرسمي هو صفحات الموقع. |
| **8** | 5. Academy | خليط عربي/إنجليزي، خطوات الدفع، `ج.م / جنيه / EGP`، 4 صيغ تواريخ في `What's new`، رابط تحقق قديم مقابل جديد. | توحيد التواريخ والعملات والاحتفاظ بكل تفاصيل الأكاديمية والمتحدثين. |
| **9** | 6. Courses (Catalog) | جدول 4 كورسات (منها `LLMOps Mid` بدون سعر وتاريخ: `To be announced`), تواريخ البدء والمدربين للكورسات المدفوعة **غير منشورة**، تفاصيل `6.1 Practitioner` و `6.2 FDE`. | توحيد الأسعار (`5,000 EGP`) والمدد، والاحتفاظ بقاعدة الشهادة (`80%` + كل الفيديوهات المطلوبة). |
| **10** | 6. Courses (DUPLICATE?) | **فخ مزدوج!** العنوان يوحي أنها مكررة كلها (وفيها أخطاء إملائية مثل `Practioner`, `attendence`)، **لكن النصف السفلي يحتوي معلومات فريدة غير موجودة في ص9** (محتوى كورس LLMOps بالتفصيل + كورسات أخرى مثل `AI Architecture Design` لـ م. سامح أمين و `Kubernetes Mastery` + قسم `6.3 Learning paths`). | **عدم حذف الصفحة بالكامل!** استخلاص المعلومات الفريدة ودمجها في القسم 6، وحذف الفقرات المكررة فقط. |
| **11–12** | 7. Roadmaps & Guides | جدول مقسوم بين صفحتين مع **انقلاب ترتيب الأعمدة في ص12** (`Time/Level` و `Res./Phases`)، أرقام عربية `٥` و `٨٥`، نصيحة البدء بعربي/إنجليزي مختلط، وقسم `Student guides (89 tools)`. | دمج الجدول بربط أسماء الأعمدة برمجياً + التحقق الحسابي (`8` صفوف، `322` مورد) + توحيد الوحدات. |
| **13** | 8. Live sessions | **صندوق أحمر `ARCHIVED`** لجلسات أغسطس 2026 بعنوان `"Upcoming sessions"` (كلها انتهت!) + الجدول الحالي للتسجيلات (بـ 10 صيغ تواريخ ومدد مختلفة: `3h50`, `185 min`, `٢٢ أغسطس ٢٠٢٦`, `10.09.2026`) + قاعدة إزالة التسجيلات بعد 48 ساعة ما عدا أول سيشن. | **حذف/عزل صندوق `ARCHIVED`** تماماً عن الفهرس حتى لا يقول البوت إنها قادمة، وتأكيد أنه **لا توجد جلسات لايف مجدولة حالياً**، وتوحيد التواريخ والمدد. |
| **14** | 9. YouTube channel | ختم **`OLD`** لفقرة `1K subscribers / 4K+ views` + الأرقام الصحيحة (`3.52K ≈ 3,520`, `108 videos`) + جدول قوائم التشغيل + أحدث الفيديوهات. | حذف بلوك `OLD` وتوحيد الأرقام والمشاهدات (`1,100`, `770`, `753`). |
| **15** | 10. Book & Paper Club | جدول Book Club (مختلط عربي/إنجليزي وتواريخ متعددة، والميعاد الأسبوعي **غير معلن**) + **صورة `Paper Club (scan)`** بأخطاء OCR ومعلومة أن قائد Paper Club الرسمي **غير مذكور**. | تشغيل OCR + إصلاح أخطاء OCR على صندوق Paper Club، توحيد التواريخ، والاحتفاظ بالمعلومات غير المعلنة. |
| **16** | 11. FAQ *(مطبوعة خطأً 17/19)* | **أسئلة وأجوبة متلخبطة الترتيب!** (3 حالات `A` قبل `Q`، و**حالتين متبدّلتين مع بعض Cross-swapped**: إجابة `Which roadmap` تحت `Can researchers get help` والعكس!) + سطر ملاحظة محرر `[editor: Q/A order got mixed...]`. | **إعادة ربط برمجية** لكل `Q/A` و `س/ج`، فك التشابك المتبادل، وحذف سطر المحرر. |
| **17** | 12. Policies *(مطبوعة خطأً 16/19)* | سياسة الاسترداد بالإنجليزي ثم مكررة بالعربي + Code of Conduct + Consultations (**الأسعار غير منشورة وحالياً لا يوجد خبراء متاحون للحجز**، والـ 1:1 mentorship مجانية لأعضاء المجتمع). | دمج النسختين بدون تكرار مع الحفاظ على دقة المصطلحات العربية والإنجليزية. |
| **18** | 13, 14, 15 + Boilerplate | الخدمات للشركات (**الأسعار غير منشورة**)، Upcoming (موعد Capstone لكورس غير مسمى + ورشة أسيوط)، Contact، ثم **Terms of use (Lorem ipsum)** + **شريط Cookies داكن** أسفل الصفحة. | حذف Terms of use (Lorem ipsum) وشريط Cookies بالكامل، وتوحيد التواريخ. |
| **19** | Appendices A, B, C | **`Appendix A (OLD COPY)`** بأرقام قديمة (5K LinkedIn, 1K YT, 7 roadmaps) + `Appendix B` (أخبار الموقع) + **`Appendix C — Glossary`** (تعريفات عامة لـ RAG/BM25 غير متعلقة بالمجتمع). | **حذف Appendix A و Appendix C بالكامل**، والإبقاء على `Appendix B` بعد توحيد تواريخه. |

### ج. قائمة «المعلومات غير المنشورة» (يجب ألا يهلوس فيها البوت أبداً!)
1. سنة تأسيس المجتمع (Founding year) — ص 2
2. عدد الدول الممثلة وإجمالي عدد الفعاليات — ص 4
3. وجود شريك مؤسس (Co-founder) — غير مذكور على الموقع — ص 5
4. السيرة الذاتية (Bio) لحسام محسن — ص 5
5. تواريخ بدء وأسماء مدربي الكورسات المدفوعة (FDE و LLMOps) — ص 7، 9
6. سعر ومدة كورس `LLMOps (Mid)` — ص 9 (`To be announced`)
7. الميعاد الأسبوعي الثابت لـ Book Club — ص 7، 15
8. القائد الرسمي لـ Paper Club — ص 7، 15
9. الجلسات المباشرة القادمة حالياً — لا يوجد حالياً — ص 13
10. أسعار الاستشارات الفردية (Consultations) — غير منشورة وحالياً لا يوجد خبراء متاحون — ص 17
11. أسعار خدمات الشركات — غير منشورة (تُحدد بعرض سعر بعد مكالمة أولى) — ص 18
12. اسم الكورس الخاص بموعد تسليم الـ Capstone (الأحد 13 ديسمبر 7 مساءً) — ص 18

---

## 3. المعمارية المقترحة (Agentic RAG Architecture)

```mermaid
flowchart TD
    subgraph Offline["1. Offline Ingestion & Indexing Pipeline (Reproducible Code)"]
        PDF["messy.pdf (19 pages)"] --> EXT["Extractor: PyMuPDF + pdfplumber + Tesseract OCR (Pages 6 & 15)"]
        EXT --> CLN["Cleaner: Headers/Footers, Boilerplate, OCR Fix, Norm, Merge Tables, Dedup, FAQ Re-pair"]
        CLN --> OUT["Committed Clean KB (JSONL + Markdown + Cleaning Report)"]
        OUT --> CHK["Structure-Aware Chunker (Section + True PDF Page Metadata)"]
        CHK --> VEC["FAISS Dense Index (SovereignEG Free / multilingual-e5)"]
        CHK --> BM25["BM25 Sparse Index (Arabic-Normalized)"]
    end

    subgraph Online["2. Online Agentic RAG Engine (FastAPI Backend)"]
        USR["User Query (EN / AR MSA / Egyptian AR)"] --> QA["Node 1: Query Analyzer (Lang Detect + Bilingual Expansion)"]
        QA --> RET["Node 2: Hybrid Retriever (FAISS + BM25 -> RRF -> Reranker)"]
        VEC --> RET
        BM25 --> RET
        RET --> GATE{"Confidence Gate (Score >= Threshold?)"}
        GATE -- "No (Out-of-Scope)" --> REF["Safe Refusal + Community Channels"]
        GATE -- "Yes" --> GEN["Node 3: Grounded Generator (Primary: SovereignEG Qwen 4M Free -> Fallback: Groq -> Gemini Free)"]
        GEN --> VER["Node 4: Citation & Grounding Verifier"]
        VER --> ANS["Final Cited Answer + RTL/LTR Metadata"]
    end

    subgraph Channels["3. Production Channels ($0/month)"]
        TG["Telegram Bot (Webhook)"] <--> Online
        WEB["Web Chat Widget (RTL/LTR + Citations UI)"] <--> Online
    end
```

### لماذا هذا التصميم «Agentic» وقوي ومناسب لمشروعك؟
- **Node 1 — Query Analyzer & Bilingual Expander:** يكتشف لغة السؤال (إنجليزي / فصحى / عامية مصرية) ويولد صيغة بحث موسّعة ثنائية اللغة عند الحاجة (مثلاً: *"بكام كورس الـ FDE؟"* → يبحث بالعربي و بـ `"Forward Deployed Engineer FDE course price EGP"`) لتحقيق أعلى دقة في الـ **Cross-Language Retrieval**.
- **Node 2 — Hybrid Retrieval + Reranking:** يجمع بين البحث الدلالي (**FAISS** عبر **Embedding Provider قابل للتبديل**: **SovereignEG Embedding Free API** أو محلياً `intfloat/multilingual-e5-small`) والبحث المعجمي (**BM25** على نص عربي موحّد الحروف) باستخدام **Reciprocal Rank Fusion (RRF)**، مع **Reranker** خفيف لترتيب أفضل 5 Chunks بدقة عالية.
- **Node 3 — Grounded LLM with Multi-Provider Automatic Fallback (OpenAI-Compatible):**
  - **الأساسي (Primary):** **Sovereign Egypt (`SovereignEG`) — Qwen Free Tier (4M Free Tokens)** عبر OpenAI-compatible SDK. اختيار ممتاز لأن عائلة **Qwen** قوية جداً في **العربي الفصحى والعامية المصرية والإنجليزي**، و 4 مليون توكن مجاني يكفوا أكثر من 1,500–2,000 محادثة RAG كاملة بتكلفة **\$0**!
  - **البديل الأول (Fallback 1):** **Groq Free Tier** (`llama-3.3-70b-versatile`) — يعمل تلقائياً إذا انتهت الكوتا المجانية أو حدث Rate Limit / Timeout في SovereignEG.
  - **البديل الثاني (Fallback 2):** **Google Gemini Free Tier** (`gemini-2.5-flash`) — طبقة أمان ثالثة مجانية تماماً.
  - **الملاذ الأخير (Zero-Downtime Fallback):** في حالة استنفاد كل المزودين، يرجع نظام احتياطي Extractive من الـ Hybrid Retriever مباشرة مع رسالة لطيفة بدون أي تعطل أو Stack Trace!
- **Node 4 — Citation & Grounding Verifier:** يتأكد برمجياً قبل إرسال الرد أن كل إجابة إما تحتوي على مصدر صالح `[Section X — Title, Page Y]` يطابق الـ Chunks المسترجعة فعلاً، أو أنها رسالة رفض آمنة تحيل المستخدم إلى قنوات المجتمع الرسمية.

> [!IMPORTANT]
> **ضمان شرط الـ Rubric (`No paid API may be required` — 10 درجات):**
> نلتزم في المشروع باستخدام **الحصة المجانية فقط (4M Free Tokens على Qwen)** في SovereignEG بدون إلزام أي رصيد مدفوع بالجنيه لتشغيل النظام. وبفضل تصميم الـ Multi-Provider، أي محكّم يعيد تشغيل المشروع محلياً بمفتاح مجاني من **SovereignEG** أو **Groq** أو **Gemini** سيشتغل معه المشروع فوراً بـ **\$0**!

---

## 4. التقنيات والتكلفة (Tech Stack & \$0 Cost Breakdown)

| المكون | الأداة / الخدمة المختارة | الحد المجاني (Free Tier) | التكلفة الشهرية | ماذا يحدث عند الوصول للحد؟ |
|---|---|---|---:|---|
| **استخراج وتنظيف الـ PDF** | `PyMuPDF` + `pdfplumber` + `Tesseract OCR (ara+eng)` | Open-source محلياً | \$0 | لا يوجد حد (يعمل محلياً وقت بناء الـ Index). |
| **الـ Embeddings** | **خيار 1 (API خفيف):** SovereignEG Embedding *(إذا كان مجانياً ضمن الباقة المجانية)* أو Gemini `gemini-embedding-001` Free<br>**خيار 2 (محلي 100%):** `intfloat/multilingual-e5-small` على CPU | مجاني بالكامل (مع ملاحظة: يجب بناء الـ FAISS Index والاستعلام بنفس الموديل) | \$0 | إذا كان SovereignEG Embedding مجانياً نستخدمه (RAM < 150MB!)؛ وإذا كان مدفوعاً نعتمد المحلي `multilingual-e5-small` أو Gemini Free لضمان **\$0 حقيقية**. |
| **Vector & Sparse Store** | `FAISS (CPU)` + `rank_bm25` | Open-source (حجم الفهرس < 5MB لملف 19 صفحة) | \$0 | لا يوجد حد (مبني ومخزّن محلياً). |
| **الـ LLM الأساسي** | **Sovereign Egypt (SovereignEG)** — موديل **Qwen** (OpenAI-compatible) | **4,000,000 توكن مجاني** (تكفي ~1,500–2,000 سؤال RAG) | \$0 | تحويل تلقائي فوري لـ **Groq Free Tier**. |
| **الـ LLM الاحتياطي 1** | **Groq API** (`llama-3.3-70b-versatile`) | ~30 req/min، ~1,000 req/day، ~100K tokens/day | \$0 | تحويل تلقائي فوري لـ **Google Gemini Free Tier**. |
| **الـ LLM الاحتياطي 2** | **Google Gemini API** (`gemini-2.5-flash`) | ~10–15 req/min، ~250–1,000 req/day | \$0 | تحويل تلقائي لوضع **Extractive Fallback** (بدون LLM) + رسالة ودّية. |
| **الاستضافة (Backend + Bot + Web)** | **Hugging Face Spaces (Docker SDK — CPU Basic)** *(أو Render Free إذا كانت الـ Embeddings عبر API)* | **HF Spaces:** `2 vCPU + 16 GB RAM` مجاناً بالكامل | \$0 | ينام بعد 48 ساعة عدم نشاط → نستخدم Ping مجاني (`UptimeRobot` / GitHub Actions cron) لإبقائه نشطاً يوم التقييم. |
| **واجهة الشات (اختياري منفصل)** | **Vercel Free Tier** (أو مدمجة مباشرة في FastAPI على HF Spaces) | 100 GB bandwidth / شهر | \$0 | إذا استُضيف مباشرة من FastAPI على HF Spaces فلا توجد حتى نقطة فشل ثانية، أو يُنشر على Vercel كـ Widget قابل للتضمين. |
| **قناة تليجرام** | **Telegram Bot API** (Webhook على FastAPI) | مجاني تماماً (30 msg/sec) | \$0 | Rate limiting خفيف لكل مستخدم مع رسالة انتظار. |
| **الإجمالي** | | | **\$0 / شهر** | |

> [!TIP]
> **ملاحظة تقنية مهمة جداً في الـ Embeddings:**
> لو **SovereignEG Embedding** مجاني ضمن الباقة المجانية، هنقدر نشغّل السيرفر بذاكرة صغيرة جداً (< 150MB RAM) واختيار الاستضافة يصبح أوسع (HF Spaces أو Render Free). أما لو الـ Embedding عندهم بفلوس (حتى لو رخيص بالجنيه)، فالأفضل لدرجة الـ Rubric (`No paid API required`) أن نجعل الـ Default هو `intfloat/multilingual-e5-small` المحلي على HF Spaces (16GB RAM مجاناً) أو `gemini-embedding-001` المجاني، مع دعم SovereignEG Embedding كخيار اختياري في `.env`!

---

## 5. تصميم فرع البونص (`no-llm` Branch — 10 درجات)

سننشئ فرع Git مستقل باسم `no-llm` يشارك نفس البيانات النظيفة ونفس مجموعة الـ 25+ سؤال تقييم، لكنه يعمل **بدون أي LLM نهائياً**:
- **الاسترجاع:** `BM25` + `TF-IDF` (word + char n-grams لتحسين التعامل مع العامية وتصريفات العربي) + قاموس مرادفات صغير ثنائي اللغة (`عربي ↔ إنجليزي`) لمصطلحات المجال (مثل: `سعر/بكام ↔ price/EGP`، `مؤسس ↔ founder`، `شهادة ↔ certificate`، `تسجيلات ↔ recordings`).
- **بناء الإجابة:** استخراج أكثر الجمل/صفوف الجداول صلةً (`Extractive Scoring`) ووضعها داخل قوالب منظّمة ثنائية اللغة (عربي/إنجليزي حسب لغة السؤال) مع المصادر `[القسم، الصفحة]`.
- **الرفض خارج النطاق:** إذا كان أعلى Score أقل من عتبة معايرة (`threshold`)، يرد بقالب «المعلومة غير متوفرة» مع روابط القنوات الرسمية.
- **جدول المقارنة في الـ README:** سكربت آلي يشغّل نفس الأسئلة على الفرعين ويقارن:
  - دقة الإجابة (`Pass Rate %`) ودقة الاستشهاد (`Citation Accuracy %`)
  - متوسط زمن الاستجابة (`Latency ms`)
  - التكلفة (`$0` مقابل حدود كوتا الـ API)
  - أين يتفوق الـ LLM (الطلاقة، الدمج بين عدة Chunks، فهم العامية المصرية، الترجمة التلقائية)
  - أين تكفي نسخة `no-llm` (الأسئلة المباشرة جداً مثل البريد الإلكتروني، رقم صفحة/سعر صريح، وبـ 0% خطر هلوسة و Latency < 50ms).

---

## 6. هيكل المشروع المقترح (Repository Structure)

```text
mlops-mena-assistant/
├── data/
│   ├── raw/
│   │   └── mlops-mena-knowledge-base-messy.pdf
│   └── processed/
│       ├── knowledge_base_clean.jsonl       # الناتج النظيف المعتمد (Committed)
│       ├── knowledge_base_clean.md          # نسخة Markdown للقراءة والمراجعة (Committed)
│       └── cleaning_report.json             # إحصائيات الفخاخ المعالجة
├── src/
│   ├── ingestion/
│   │   ├── extract.py                       # PyMuPDF + pdfplumber + Tesseract OCR
│   │   ├── clean.py                         # Boilerplate, OCR fix, normalization, dedup
│   │   ├── tables.py                        # Merge split tables + fix swapped cols (p11-12)
│   │   ├── faq_repair.py                    # Programmatic Q/A re-pairing (p16)
│   │   └── pipeline.py                      # End-to-end reproducible runner
│   ├── rag/
│   │   ├── chunker.py                       # Section/Table/FAQ-aware chunking + metadata
│   │   ├── embeddings.py                    # Provider interface: SovereignEG / local e5 / Gemini
│   │   ├── index_builder.py                 # Build & save FAISS + BM25 indices
│   │   └── retriever.py                     # Hybrid (Dense + BM25 + RRF + Reranker)
│   ├── agent/
│   │   ├── query_analyzer.py                # Language detection + bilingual expansion
│   │   ├── llm_client.py                    # SovereignEG Qwen primary -> Groq -> Gemini fallback
│   │   ├── prompts.py                       # Strict grounded prompts + refusal rules
│   │   ├── verifier.py                      # Citation & anti-hallucination verifier
│   │   └── assistant.py                     # Full Agentic RAG orchestrator
│   ├── api/
│   │   └── main.py                          # FastAPI: /chat, /health, /telegram/webhook + static web
│   └── bot/
│       └── telegram_bot.py                  # Telegram webhook & commands handler
├── web/
│   ├── index.html                           # Standalone demo page + embeddable chat widget
│   ├── widget.js                            # Auto RTL/LTR, streaming/loading, citation pills
│   └── styles.css                           # Clean bilingual UI (Arabic Cairo font + responsive)
├── eval/
│   ├── questions.json                       # 25+ test questions (EN, AR MSA, AR EG, Traps, OOS)
│   ├── run_eval.py                          # Automated evaluator + Markdown table generator
│   └── results/                             # Saved evaluation runs (main vs no-llm)
├── tests/
│   ├── test_cleaning.py                     # Unit tests verifying every PDF trap is fixed!
│   └── test_retrieval.py                    # Cross-language & citation recall tests
├── scripts/
│   └── build_pipeline.py                    # Single command to clean PDF + rebuild index
├── Dockerfile                               # Ready for Hugging Face Spaces deployment
├── requirements.txt                         # Pinned dependencies
├── .env.example                             # Documented env vars (NO secrets!)
└── README.md                                # Architecture, setup, deploy, cost, eval, comparison
```

---

## 7. خطة التنفيذ المضغوطة للعمل الفردي (7 أيام بناء + يومان Buffer قبل امتحانات يوم 29)

| اليوم | التاريخ | المرحلة | المخرجات الملموسة (Definition of Done) |
|---|---|---|---|
| **اليوم 1** | 20 ديسمبر | **التهيئة + استخراج وتنظيف الـ PDF (الجزء 1)** | إنشاء الـ Repo في `C:\Users\anew3\Desktop\Projects\mlops-mena-assistant`، إعداد `.venv`، مقارنة `PyMuPDF` و `pdfplumber` و `OCR` على الـ 19 صفحة، وحل كسر العربي واستخراج صور ص6 وص15. |
| **اليوم 2** | 21 ديسمبر | **إكمال Pipeline التنظيف والاختبارات** | برمجة كل فخاخ الـ 19 صفحة (الهيدر/الفوتر، أرقام ص16/17 المعكوسة، حذف Boilerplate والقديم، إصلاح OCR، دمج جدولي ص3–4 وص11–12 المعكوس، دمج ص10 الذكي، إعادة ترتيب FAQ ص16) + نجاح `test_cleaning.py` + حفظ الناتج النظيف. |
| **اليوم 3** | 22 ديسمبر | **Chunking + Hybrid Retrieval** | بناء Chunks هيكلية بـ Metadata (`section`, `true_pdf_page`)، بناء **FAISS (SovereignEG Free / `multilingual-e5`) + BM25 + RRF** (+ Reranker)، واختبار الاسترجاع العربي/المصري/الإنجليزي (`test_retrieval.py`). |
| **اليوم 4** | 23 ديسمبر | **محرك Agentic RAG + منع الهلوسة** | بناء الـ 4 Nodes: Query Analyzer + Confidence Gate + LLM Grounded Generator (**SovereignEG Qwen 4M Free → Groq → Gemini Fallback**) + Citation Verifier. تجربة يدوية على كل الفخاخ. |
| **اليوم 5** | 24 ديسمبر | **FastAPI + Web Widget (RTL) + Telegram Bot** | بناء الـ API + واجهة الشات بدعم تلقائي كامل لـ **RTL/LTR** وعرض المصادر + بوت التليجرام Webhook، واختبار القناتين محلياً. |
| **اليوم 6** | 25 ديسمبر | **النشر الفعلي (Production) + فرع `no-llm`** | نشر القناتين معاً (Telegram + Web) على **Hugging Face Spaces (Docker)** بـ \$0 + بناء فرع البونص `no-llm` (BM25 + TF-IDF + قوالب/استخراج بدون LLM). |
| **اليوم 7** | 26 ديسمبر | **التقييم الشامل (25+ سؤال) + الـ `README.md`** | تشغيل `run_eval.py` على `main` و `no-llm`، إصلاح أي ملاحظات، كتابة `README.md` كامل (المعمارية، التشغيل، النشر، التكلفة \$0، جداول التقييم والمقارنة)، واختبار إعادة بناء الـ Index من الصفر. |
| **بافر 1** | **27 ديسمبر** | **🛡️ Buffer Day 1 (حل مشاكل وتأخيرات)** | يوم احتياطي كامل لمعالجة أي مشكلة غير متوقعة في النشر أو OCR أو الـ APIs أو تحسين دقة أسئلة الفخاخ. |
| **بافر 2** | **28 ديسمبر** | **🛡️ Buffer Day 2 (اختبار نهائي وتجميد الكود)** | Red-teaming حي على تليجرام والموقع من الموبايل والكمبيوتر، التأكد من خلو الـ Repo من أي Secrets، رفع النسخة النهائية على GitHub → **تسليم جاهز قبل امتحانات 29 ديسمبر!** |
| **امتحانات** | **29–30 ديسمبر** | **🎓 تفرغ كامل للامتحانات** | المشروع مرفوع ويعمل 24/7 بدون لمس أي كود (فقط إرسال روابط التسليم للمنصة). |

---

## 8. قرارات تم اعتمادها
- **نمط العمل:** فردي (Solo) على المسار `C:\Users\anew3\Desktop\Projects\mlops-mena-assistant` مع Git محلي جاهز للربط بـ GitHub.
- **خطة الـ APIs المجانية (\$0):** Sovereign Egypt (`Qwen` — 4M توكن مجاني) كأساسي، و **Groq** و **Google Gemini Free Tier** كـ Fallback تلقائي، مع اختيار الـ Embedding المجاني الأعلى دقة.
- **البدء الفوري:** تم اعتماد البدء المباشر في اليوم الأول الآن!
