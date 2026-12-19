"""
Node 1: Query Analyzer, Language Detector (EN / MSA Arabic / Egyptian Arabic),
Bilingual Query Expander, and Fast Out-of-Scope Pre-Screener.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from src.ingestion.normalize import normalize_arabic_for_search

ARABIC_CHAR_RE = re.compile(r"[\u0621-\u064A]")

EGYPTIAN_MARKERS = [
    "بكام", "ازاي", "إزاي", "مفيش", "عاوز", "عايز", "دلوقتي", "قد ايه", "قد إيه",
    "محتاج", "ابدا", "أبدأ", "بانهي", "بأنهي", "مين", "فين", "ايه", "إيه",
    "هياخد", "بتفضل", "بتتشال", "عشان", "شغال", "تايه", "لحد", "بيدفع", "بدفع",
    "بيراجعوا", "بتشتغل", "امتى", "إمتى", "اقدر", "أقدر", "كده", "ده", "دي",
]

# Deterministic bilingual concept map to boost cross-language recall (AR <-> EN) with 0 extra LLM latency
BILINGUAL_EXPANSION_MAP: list[tuple[list[str], str]] = [
    (["سعر", "بكام", "تكلفه", "فلوس", "جنيه", "الدفع", "بدفع", "يدفع"], "price EGP 5000 cost payment InstaPay Vodafone Cash"),
    (["موسس", "اسس", "موسسه", "شريك موسس"], "founder Aya Nasser Salama co-founder team"),
    (["سنه التاسيس", "اتاسس", "تاسس", "انشاء المجتمع"], "founding year TODO not published"),
    (["شهاده", "شهادات", "التحقق", "اتحقق"], "certificate attendance 80% quiz verify-certificate English only"),
    (["استرداد", "الغاء", "الغي", "ارجع", "فلوسي", "ريفاوند"], "refund policy cancel 7 days 24 hours 14 days"),
    (["تسجيل", "تسجيلات", "يوتيوب", "بتتشال", "متاحه"], "recordings YouTube 48 hours Google Drive live sessions"),
    (["استشارات", "استشاره", "حجز", "خبراء", "ارشاد"], "consultations 1:1 senior engineers not published mentorship free"),
    (["نادي الكتاب", "الكتاب", "بوك كلوب"], "Book Club Designing Machine Learning Systems Chip Huyen Ahmed Abdelaal weekly time"),
    (["نادي الاوراق", "الاوراق البحثيه", "بيبر كلوب", "ورقه"], "Paper Club KRAG Omar Abdel Hamid Attention Is All You Need Khadija"),
    (["خريطه", "خرائط", "رودماب", "مسار", "مسارات", "ادوات", "دليل"], "roadmaps 8 322 resources phases Basic MLOps DevOps Seniors student guides 89 tools"),
    (["شركاء", "شريك", "زمره", "رعاه"], "partners Zomra DevisionX DataCamp"),
    (["شركات", "خدمات", "تدريب", "توظيف"], "services for companies talent outsourcing training project delivery consultation prices"),
    (["قاده", "فريق", "مديرين", "اعضاء"], "team leadership founder directors six leads members Zakaria Khadija Radwa Mariam Mahmoud Mohamed Samy"),
    (["لايف", "مباشره", "جلسات", "مواعيد", "قادمه", "مجدوله"], "live sessions scheduled right now recordings library"),
    (["باحث", "باحثين", "اكاديمي", "نشر", "بحث"], "researchers help reproducibility tooling engineering publishable work"),
    (["تواصل", "ايميل", "قنوات", "رابط", "لينك"], "contact hello@mlopsmena.com academy.mlopsmena.com channels WhatsApp Telegram Discord LinkedIn YouTube"),
    (["مشتركين", "متابعين", "احصائيات", "ارقام", "كم عضو", "عدد"], "statistics engineers 4000 Discord 900 LinkedIn 7388 YouTube 3.52K 108 videos"),
    (["كورس", "كورسات", "دوره", "دورات", "اكاديميه"], "Academy courses MLOps Practitioner FDE Forward Deployed Engineer LLMOps AI Architecture Design Kubernetes Mastery"),
    (["حضور", "فورم"], "attendance form stay open course ends"),
    (["كابستون", "مشروع التخرج", "ورشه", "اسيوط"], "capstone submission deadline Sunday 13 December GDG Assiut workshop Badr University"),
]

# English morphological / intent expansion (e.g., "founded" -> "founder", "upcoming" -> "scheduled live sessions")
EN_EXPANSION_MAP: list[tuple[list[str], str]] = [
    (["founded", "founder", "co-founder", "cofounder", "created", "started"], "founder co-founder leadership team directors founding year"),
    (["upcoming", "next live", "scheduled"], "live sessions scheduled right now recordings library"),
    (["price", "cost", "fee", "pay", "payment"], "price EGP 5000 payment InstaPay Vodafone Cash free"),
    (["refund", "cancel", "withdraw"], "refund policy cancel 7 days 24 hours 14 days"),
    (["certificate", "verify", "quiz"], "certificate attendance 80% verify-certificate English only"),
    (["subscribers", "videos", "youtube", "playlists"], "YouTube subscribers 3.52K 108 videos playlists"),
    (["roadmaps", "resources", "phases", "guides"], "roadmaps 8 322 resources phases student guides 89 tools"),
]

# Explicit out-of-scope triggers (checked ONLY when no MLOps MENA entity is mentioned)
OOS_PATTERNS = re.compile(
    r"(?:\bweather\b|\bforecast\b|\btemperature\b|\brain\b|"
    r"\bwin the league\b|\bpremier league\b|\bfootball\b|\bsoccer\b|"
    r"\bcoursera\b|\budemy\b|\budacity\b|\bpluralsight\b|\bedx\b|"
    r"الطقس|حاله الجو|درجه الحراره|الدوري|الاهلي|الزمالك|بيراميدز|كوره|يوديمي|كورسيرا|يوداسيتي)",
    re.IGNORECASE,
)

DOMAIN_ANCHORS = re.compile(
    r"(?:mlops\s*mena|ام ال اوبس|zomra|زمره|devisionx|datacamp|aya nasser|ايه ناصر|"
    r"fde|llmops|book club|paper club|krag|chip huyen|gdg\s*assiut|ورشه\s*اسيوط|badr university)",
    re.IGNORECASE,
)


@dataclass
class QueryAnalysis:
    original_query: str
    language: str  # "en", "ar_msa", "ar_eg"
    is_rtl: bool
    expanded_queries: list[str]
    obvious_oos: bool


def detect_query_language(query: str) -> str:
    ar_chars = len(ARABIC_CHAR_RE.findall(query))
    if ar_chars < 2:
        return "en"
    norm = normalize_arabic_for_search(query)
    if any(m in norm or m in query for m in EGYPTIAN_MARKERS):
        return "ar_eg"
    return "ar_msa"


def analyze_query(query: str) -> QueryAnalysis:
    q = query.strip()
    lang = detect_query_language(q)
    is_rtl = lang != "en"
    norm_q = normalize_arabic_for_search(q)

    # Check obvious out-of-scope queries that do NOT mention MLOps MENA entities
    obvious_oos = bool(OOS_PATTERNS.search(norm_q) or OOS_PATTERNS.search(q)) and not bool(
        DOMAIN_ANCHORS.search(norm_q) or DOMAIN_ANCHORS.search(q)
    )

    expanded: list[str] = []
    if lang != "en":
        matched_en_terms: list[str] = []
        for ar_triggers, en_boost in BILINGUAL_EXPANSION_MAP:
            if any(t in norm_q for t in ar_triggers):
                matched_en_terms.append(en_boost)
        if matched_en_terms:
            latin_in_q = " ".join(re.findall(r"[A-Za-z0-9@._\-+/]+", q))
            expanded.append(f"{latin_in_q} {' '.join(matched_en_terms)}".strip())
    else:
        q_low = q.lower()
        en_boosts = [boost for triggers, boost in EN_EXPANSION_MAP if any(t in q_low for t in triggers)]
        if en_boosts:
            expanded.append(" ".join(en_boosts))

    return QueryAnalysis(
        original_query=q,
        language=lang,
        is_rtl=is_rtl,
        expanded_queries=expanded,
        obvious_oos=obvious_oos,
    )
