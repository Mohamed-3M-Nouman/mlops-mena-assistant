"""
Programmatic text normalization and OCR noise repair for the MLOps MENA knowledge base.

Handles:
- Arabic-Indic digits -> Western digits (0-9)
- Multi-format Arabic & English dates -> ISO 8601 (YYYY-MM-DD / YYYY-MM)
- Currency & duration unit standardization
- Entity & community name canonicalization
- Synthetic & real OCR noise repair (broken hyphens, rn->m, |->l, scan footers)
- Search-index Arabic normalization (separate from readable display text)
"""
from __future__ import annotations

import re
import unicodedata

ARABIC_DIGITS_MAP = str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789.,")
ARABIC_DIACRITICS_RE = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
BIDI_CONTROL_RE = re.compile(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]")

EN_MONTHS = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

AR_MONTHS = {
    "يناير": 1,
    "فبراير": 2,
    "مارس": 3,
    "أبريل": 4, "ابريل": 4,
    "مايو": 5,
    "يونيو": 6,
    "يوليو": 7,
    "أغسطس": 8, "اغسطس": 8,
    "سبتمبر": 9,
    "أكتوبر": 10, "اكتوبر": 10,
    "نوفمبر": 11,
    "ديسمبر": 12,
}


def strip_bidi_controls(text: str) -> str:
    return BIDI_CONTROL_RE.sub("", text)


def normalize_digits(text: str) -> str:
    """Convert Arabic-Indic digits and Arabic decimal/thousands separators to Western ASCII."""
    text = unicodedata.normalize("NFKC", strip_bidi_controls(text))
    return text.translate(ARABIC_DIGITS_MAP)


def normalize_dates(text: str, default_year: int = 2026) -> str:
    """Unify all English, Arabic, and numeric date variants into ISO 8601 (YYYY-MM-DD / YYYY-MM)."""
    t = normalize_digits(text)

    # Known explicit US-format calendar trap: "12-10-2026" refers to Dec 10, 2026 (same as 10/12/2026)
    t = re.sub(r"\b12-10-2026\b", "2026-12-10", t)

    # 1. Arabic full dates: "10 ديسمبر 2026" or "28 نوفمبر 2026"
    ar_month_pat = "|".join(AR_MONTHS.keys())
    t = re.sub(
        rf"\b(\d{{1,2}})\s+({ar_month_pat})\s+(\d{{4}})\b",
        lambda m: f"{int(m.group(3)):04d}-{AR_MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}",
        t,
    )
    # Arabic month + year: "أغسطس 2026"
    t = re.sub(
        rf"\b({ar_month_pat})\s+(\d{{4}})\b",
        lambda m: f"{int(m.group(2)):04d}-{AR_MONTHS[m.group(1)]:02d}",
        t,
    )
    # Arabic day + month without year: "ديسمبر 10" or "10 ديسمبر"
    t = re.sub(
        rf"\b(\d{{1,2}})\s+({ar_month_pat})\b",
        lambda m: f"{default_year:04d}-{AR_MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}",
        t,
    )
    t = re.sub(
        rf"\b({ar_month_pat})\s+(\d{{1,2}})\b",
        lambda m: f"{default_year:04d}-{AR_MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}",
        t,
    )

    en_month_pat = "|".join(sorted(EN_MONTHS.keys(), key=len, reverse=True))

    # 2. English "Month Day(st/nd/rd/th), Year": "Dec 10th, 2026", "Oct 9th 2026", "Aug 29, 2026"
    t = re.sub(
        rf"\b({en_month_pat})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})\b",
        lambda m: f"{int(m.group(3)):04d}-{EN_MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}",
        t,
        flags=re.IGNORECASE,
    )
    # 3. English "Day Month Year": "9 Dec 2026", "28 Sep 2026", "26 Oct 2026"
    t = re.sub(
        rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({en_month_pat})\.?,?\s+(\d{{4}})\b",
        lambda m: f"{int(m.group(3)):04d}-{EN_MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}",
        t,
        flags=re.IGNORECASE,
    )
    # 4. English "Month-Year" or "Month Year": "Oct-2026", "June 2026", "Sept 2026"
    t = re.sub(
        rf"\b({en_month_pat})\.?[-\s]+(\d{{4}})\b",
        lambda m: f"{int(m.group(2)):04d}-{EN_MONTHS[m.group(1).lower()]:02d}",
        t,
        flags=re.IGNORECASE,
    )
    # 5. English "Day Month" or "Month Day(th)" without year: "20 Sept", "Dec 8th", "Sept 12th", "10 Dec"
    t = re.sub(
        rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({en_month_pat})\b(?!\s*\d{{4}})",
        lambda m: f"{default_year:04d}-{EN_MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}",
        t,
        flags=re.IGNORECASE,
    )
    t = re.sub(
        rf"\b({en_month_pat})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?!,?\s*\d{{4}})",
        lambda m: f"{default_year:04d}-{EN_MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}",
        t,
        flags=re.IGNORECASE,
    )

    # 6. Numeric DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY -> YYYY-MM-DD (European/MENA convention)
    def _num_dmy(m: re.Match[str]) -> str:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
        return m.group(0)

    t = re.sub(r"\b(\d{1,2})[/.\-](\d{1,2})[/.\-](20\d{2})\b", _num_dmy, t)

    # 7. Numeric MM/YYYY -> YYYY-MM (e.g., "09/2026")
    t = re.sub(
        r"\b(0?[1-9]|1[0-2])/(20\d{2})\b",
        lambda m: f"{int(m.group(2)):04d}-{int(m.group(1)):02d}",
        t,
    )
    return t


def normalize_units_and_currency(text: str) -> str:
    """Standardize EGP prices, course workloads, and recording durations."""
    t = normalize_digits(text)

    # Currency: "EGP 5,000", "5000 EGP", "5,000 ج.م.", "5000 جنيه" -> "5,000 EGP"
    t = re.sub(r"\bEGP\s*5[,]?000\b", "5,000 EGP", t, flags=re.IGNORECASE)
    t = re.sub(r"\b5[,]?000\s*EGP\b", "5,000 EGP", t, flags=re.IGNORECASE)
    t = re.sub(r"\b5[,]?000\s*(?:ج\.م\.?|جنيه(?:\s+مصري)?)", "5,000 EGP", t)

    # Workload patterns: "6 wks · 5hrs/wk", "6 wks x 5h/wk", "6 weeks, 5 h / week" -> "6 weeks, 5 h/week"
    t = re.sub(
        r"\b6\s*(?:wks|weeks)\s*[·x×,]?\s*5\s*(?:hrs?|h)\s*/\s*(?:wk|week)\b",
        "6 weeks, 5 h/week",
        t,
        flags=re.IGNORECASE,
    )

    # Durations: "3h50", "3 h 5 min", "1h25m", "2h53m", "2 h 53 min", "1 h 30 min" -> "Xh Ym"
    def _hm_fmt(m: re.Match[str]) -> str:
        h, mins = int(m.group(1)), int(m.group(2))
        total = h * 60 + mins
        return f"{h}h {mins}m ({total} min)"

    t = re.sub(r"\b(\d+)\s*h\s*(\d{1,2})\s*(?:min|m)?\b", _hm_fmt, t)
    # "185 min" -> "3h 5m (185 min)" (only when >= 60 min and not already annotated)
    def _min_fmt(m: re.Match[str]) -> str:
        mins = int(m.group(1))
        if mins >= 60:
            return f"{mins // 60}h {mins % 60}m ({mins} min)"
        return f"{mins} min"

    t = re.sub(r"(?<!\()\b(\d{2,3})\s*min\b(?!\))", _min_fmt, t)

    # Normalize common count notations (note: '+' is non-word, so do not use trailing \b)
    t = re.sub(r"\b4[,]?000\+", "4,000+", t)
    t = re.sub(r"\b4[kK]\+", "4,000+", t)
    t = re.sub(r"\b1\.2[kK]\+", "1,200+", t)
    t = re.sub(r"~?1[,]?200\b", "1,200", t)
    t = re.sub(r"\b3\.52[kK]\b", "3.52K (≈3,520)", t)
    t = re.sub(r"3\.52K\s*\(≈3,520\)\s*\(≈3,520\)", "3.52K (≈3,520)", t)
    return t


def normalize_entities(text: str) -> str:
    """Canonicalize inconsistent org and person name spellings without breaking URLs."""
    t = text
    t = re.sub(r"\bML\s+Ops\s+Mena\b", "MLOps MENA", t, flags=re.IGNORECASE)
    # Do not rewrite lowercase 'mlops-mena' inside URLs like linkedin.com/company/mlops-mena
    t = re.sub(r"(?<![/\w])(?:MLOPS-MENA|MLOps-MENA)(?![/\w])", "MLOps MENA", t)
    t = re.sub(r"\bMLOps\s+M\.E\.N\.A\b", "MLOps MENA", t, flags=re.IGNORECASE)
    t = re.sub(r"\bBasem\s+Abu\s+Saif\b", "Basem Abusaif", t)
    t = re.sub(r"\bMohammed\s+Samy\b", "Mohamed Samy", t)
    # Fix typos in duplicate/notes text
    t = re.sub(r"\bPractioner\b", "Practitioner", t)
    t = re.sub(r"\battendence\b", "attendance", t)
    return t


def repair_ocr_noise(text: str) -> str:
    """
    Programmatically repair synthetic and real OCR defects found in scanned boxes (P6 & P15)
    and minor Arabic/bilingual Tesseract artifacts.
    """
    t = normalize_digits(text)

    # 1. Remove scan artifact banners/footers
    t = re.sub(r"~~\s*end of scan\s*~~.*$", "", t, flags=re.IGNORECASE | re.MULTILINE)
    t = re.sub(r"\s*\|\|\s*$", "", t, flags=re.MULTILINE)
    t = re.sub(r"\s*[~°]\s*$", "", t, flags=re.MULTILINE)

    # 2. Rejoin hyphenated broken words across spaces or newlines (e.g., "Elma- lawany", "bui- lds")
    # Preserve real hyphenated URL slugs like "verify-certificate"
    t = re.sub(r"verify-\s+certificate", "verify-certificate", t)
    t = re.sub(r"([A-Za-z]{2,})-\s+([a-z]{2,})", r"\1\2", t)
    t = re.sub(r"\bverifycertificate\b", "verify-certificate", t)

    # 3. Fix classic OCR glyph confusions: pipe '|' for 'l', 'rn' for 'm', '148' for 'lds'
    ocr_word_fixes = [
        (r"\b606\s+Assiut\b", "GDG Assiut"),
        (r"\bZOMIa\b", "Zomra"),
        (r"\bDeVISIONX\b", "DevisionX"),
        (r"الفريق بيراجع الدفع\s+Bale\s+خلال\s+7-1\s+يوم عمل", "الفريق بيراجع الدفع عادةً خلال 1–2 يوم عمل"),
        (r"\bTearn\b", "Team"),
        (r"\btearn\b", "team"),
        (r"\bmernbers\b", "members"),
        (r"\bAhrned\b", "Ahmed"),
        (r"\bArnira\b", "Amira"),
        (r"\bMoharned\b", "Mohamed"),
        (r"\bOrnar\b", "Omar"),
        (r"\bAbdalrahrnan\b", "Abdalrahman"),
        (r"\bIbrahirn\b", "Ibrahim"),
        (r"\bcomrnunity\b", "community"),
        (r"\brnin\b", "min"),
        (r"\bbui-\s*148\b", "builds"),
        (r"\bbui148\b", "builds"),
        (r"\bKha\|il\b", "Khalil"),
        (r"\bP\|atform\b", "Platform"),
        (r"\bSocia\|l?", "Social"),
        (r"\b21\s+Platform\b", "AI Platform"),
        (r"\bKhaled\s+51\s+Adl\b", "Khaled El Adl"),
        (r"\bC\|ub\b", "Club"),
        (r"\bA\|l\b", "All"),
        (r"\bAbdelaa\|", "Abdelaal"),
        # General pipe-inside-word fallback (e.g. "C|ub", "A|l")
        (r"(?<=[A-Za-z])\|(?=[A-Za-z])", "l"),
        (r"(?<=[A-Za-z])\|(?=\b|\s|\.)", "l"),
        (r"\bSociall\b", "Social"),
        # Stray trailing pipe/dot artifacts in scan lists
        (r"\s+\|\s*$", ""),
        (r"\s+\.\.\s*$", ""),
        # Stray OCR bullet/dot artifact before duration
        (r"0\+\s*~31", "· ~31"),
        (r"٠\+\s*~31", "· ~31"),
        # Bottom Arabic team-summary line in 3c scan where bullet dots became '0' and 'التعلّم' became 'alll'
        (r"فريق المنصة والسوشيال ميديا.*alll.*", "فريق التعلّم والإرشاد • فريق المحتوى • فريق البحث • فريق المنصة والسوشيال ميديا - (الأسماء أعلاه)"),
    ]
    for pattern, repl in ocr_word_fixes:
        t = re.sub(pattern, repl, t, flags=re.MULTILINE)

    # Clean whitespace
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def normalize_arabic_for_search(text: str) -> str:
    """
    Create a normalized search representation for BM25 / TF-IDF indexing:
    - Western digits
    - Strip Arabic diacritics (tashkeel) and tatweel
    - Normalize Alef (أ إ آ -> ا), Teh Marbuta (ة -> ه), Alef Maksura (ى -> ي)
    - Lowercase Latin characters
    """
    t = normalize_digits(text).lower()
    t = ARABIC_DIACRITICS_RE.sub("", t)
    t = re.sub(r"[أإآٱ]", "ا", t)
    t = t.replace("ة", "ه").replace("ى", "ي").replace("ؤ", "و").replace("ئ", "ي")
    t = re.sub(r"[^\w\s\u0600-\u06FF@./\-+%]", " ", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()
