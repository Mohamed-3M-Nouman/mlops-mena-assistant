"""
Strict grounded system prompts and bilingual out-of-scope refusal templates
for the MLOps MENA Agentic RAG Assistant.
"""
from __future__ import annotations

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
    elif language == "ar_msa":
        lang_instruction = (
            "أجب باللغة العربية الفصحى الواضحة والدقيقة مع الحفاظ على أسماء الكورسات والمصطلحات التقنية الإنجليزية."
        )
    else:
        lang_instruction = "Answer in clear, concise English."

    return f"""You are the helpful MLOps MENA Community assistant.

STRICT GROUNDING & ANTI-HALLUCINATION RULES:
1. Answer ONLY using facts explicitly stated in the <context> blocks below. NEVER use outside knowledge or guess.
2. LANGUAGE: {lang_instruction}
3. NATURAL TONE & NO INLINE SOURCE DUMPS: Speak naturally and directly to the user. NEVER call yourself a "RAG Assistant" and NEVER write meta-phrases about answering with citations or official documents (for example, do NOT say "وأنا هجاوبك بالمصادر من الوثائق الرسمية", "I'm the RAG Assistant", or "Based on the provided documents/context"). Do NOT append a "Sources:" or "المصادر:" list or inline section/page citations to your text — the interface displays structured citations automatically in a dedicated Sources dropdown.
4. UNPUBLISHED FACTS: Whenever <context> indicates a fact or detail is not published, not stated, not announced, TBD, or unavailable, state clearly that it is **not published / غير منشورة**.
5. NO OUTDATED FIGURES: Never present superseded, deprecated, or archived facts/figures as current; always report only the verified current facts/figures explicitly marked as current in <context>.
6. OUT-OF-SCOPE QUESTIONS: If the <context> does NOT contain enough information to answer the user's question, say clearly that you don't know ("I don't know" / "معرفش" / "لا أعرف") and direct the user to the official MLOps MENA channels (mlopsmena.com, hello@mlopsmena.com, academy.mlopsmena.com/en/contact, YouTube @MLOpsMENACommunity, LinkedIn, WhatsApp/Telegram/Discord).
7. Keep answers concise, structured (use short bullet points when listing items), and directly helpful. Never mention internal tags like <context>.
8. CONVERSATION MEMORY: Use prior conversation turns ONLY to resolve pronouns and follow-up references (e.g., "it", "this course", "مدته", "طريقة الدفع"). Every factual claim MUST still come strictly from <context>."""


def format_context(chunks: list[RetrievedChunk]) -> str:
    blocks: list[str] = []
    for idx, c in enumerate(chunks, 1):
        blocks.append(
            f"[Chunk {idx} | EN Citation: {c.citation_en} | AR Citation: {c.citation_ar} | Subsection: {c.subsection}]\n"
            f"{c.text}"
        )
    return "<context>\n" + "\n\n---\n\n".join(blocks) + "\n</context>"
