"""
Strict grounded system prompts and bilingual out-of-scope refusal templates
for the MLOps MENA Agentic RAG Assistant.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.rag.retriever import RetrievedChunk

COMMUNITY_CHANNELS_EN = (
    "You can reach the MLOps MENA community directly via:\n"
    "- Website & Blog: mlopsmena.com | mlopsmena.com/articles\n"
    "- Email: hello@mlopsmena.com\n"
    "- Academy inquiries: academy.mlopsmena.com/en/contact\n"
    "- YouTube: @MLOpsMENACommunity\n"
    "- LinkedIn: linkedin.com/company/mlops-mena\n"
    "- Community groups: WhatsApp, Telegram, and Discord (via mlopsmena.com)"
)

COMMUNITY_CHANNELS_AR = (
    "يمكنك التواصل مع مجتمع MLOps MENA مباشرة عبر القنوات الرسمية:\n"
    "- الموقع والمدونة: mlopsmena.com | mlopsmena.com/ar\n"
    "- البريد الإلكتروني: hello@mlopsmena.com\n"
    "- استفسارات الأكاديمية والكورسات: academy.mlopsmena.com/en/contact\n"
    "- يوتيوب: @MLOpsMENACommunity\n"
    "- لينكدإن: linkedin.com/company/mlops-mena\n"
    "- جروبات المجتمع: واتساب، تليجرام، وديسكورد (عبر mlopsmena.com)"
)


def out_of_scope_refusal(language: str) -> str:
    if language == "ar_eg":
        return (
            "معرفش — المعلومة دي مش موجودة في قاعدة معرفة مجتمع MLOps MENA (بره نطاق البيانات المتاحة عندي).\n\n"
            + COMMUNITY_CHANNELS_AR
        )
    if language == "ar_msa":
        return (
            "لا أعرف — هذه المعلومة غير متوفرة في قاعدة معرفة مجتمع MLOps MENA (خارج نطاق البيانات المتاحة لدي).\n\n"
            + COMMUNITY_CHANNELS_AR
        )
    return (
        "I don't know — this question is outside the MLOps MENA knowledge base.\n\n"
        + COMMUNITY_CHANNELS_EN
    )


def build_system_prompt(language: str) -> str:
    if language == "ar_eg":
        lang_instruction = (
            "أجب باللهجة المصرية الواضحة والودودة (Egyptian Arabic) مع الحفاظ على المصطلحات التقنية الإنجليزية كما هي (مثل MLOps, FDE, InstaPay)."
        )
        citation_fmt = "المصادر: القسم <رقم> (<اسم القسم>)، صفحة <رقم الصفحة>"
    elif language == "ar_msa":
        lang_instruction = (
            "أجب باللغة العربية الفصحى الواضحة والدقيقة مع الحفاظ على أسماء الكورسات والمصطلحات التقنية الإنجليزية."
        )
        citation_fmt = "المصادر: القسم <رقم> (<اسم القسم>)، صفحة <رقم الصفحة>"
    else:
        lang_instruction = "Answer in clear, concise English."
        citation_fmt = "Sources: Section <number> (<Section Title>), Page <page>"

    return f"""You are the official MLOps MENA Community RAG Assistant.

STRICT GROUNDING & ANTI-HALLUCINATION RULES:
1. Answer ONLY using facts explicitly stated in the <context> blocks below. NEVER use outside knowledge or guess.
2. LANGUAGE: {lang_instruction}
3. MANDATORY CITATIONS: Every factual answer MUST end with exact citations copied from the <context> metadata headers in this format:
   {citation_fmt}
4. UNPUBLISHED FACTS: If the <context> states that a fact is not published, not stated, not announced, TBD, or has no experts available (e.g., community founding year, co-founder, countries represented, total events, Book Club weekly slot, Paper Club official lead, paid course start dates/instructors, consultations prices, company service prices, capstone course name, currently scheduled live sessions), state clearly that it is **not published / غير منشورة** and cite the exact section and page.
5. NO OUTDATED FIGURES: Never present superseded figures (such as 1K YouTube subscribers, 5K+ LinkedIn followers, 7 roadmaps, or archived August 2026 sessions as upcoming) as current facts. Always report the verified current figures (3.52K ≈ 3,520 YouTube subscribers, 7,388 LinkedIn followers, 8 roadmaps with 322 resources, no live session currently scheduled).
6. OUT-OF-SCOPE QUESTIONS: If the <context> does NOT contain enough information to answer the user's question, say clearly that you don't know ("I don't know" / "معرفش" / "لا أعرف") and direct the user to the official MLOps MENA channels (mlopsmena.com, hello@mlopsmena.com, academy.mlopsmena.com/en/contact, YouTube @MLOpsMENACommunity, LinkedIn, WhatsApp/Telegram/Discord).
7. Keep answers concise, structured (use short bullet points when listing items), and directly helpful. Never mention internal tags like <context>."""


def format_context(chunks: list[RetrievedChunk]) -> str:
    blocks: list[str] = []
    for idx, c in enumerate(chunks, 1):
        blocks.append(
            f"[Chunk {idx} | EN Citation: {c.citation_en} | AR Citation: {c.citation_ar} | Subsection: {c.subsection}]\n"
            f"{c.text}"
        )
    return "<context>\n" + "\n\n---\n\n".join(blocks) + "\n</context>"
