"""
Benchmark & inspect PDF extractors (PyMuPDF vs pdfplumber + embedded images check)
on data/raw/mlops-mena-knowledge-base-messy.pdf.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

import fitz  # PyMuPDF
import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
PDF_PATH = ROOT / "data" / "raw" / "mlops-mena-knowledge-base-messy.pdf"
REPORT_PATH = ROOT / "data" / "processed" / "extractor_benchmark.json"


def count_arabic_stats(text: str) -> dict:
    basic_ar = len(re.findall(r"[\u0600-\u06FF]", text))
    pres_forms = len(re.findall(r"[\uFB50-\uFDFF\uFE70-\uFEFF]", text))
    indic_digits = len(re.findall(r"[\u0660-\u0669]", text))
    # Common readable Arabic markers vs reversed markers
    readable_hits = sum(
        1
        for w in ["المجتمع", "الكورسات", "الأسئلة", "صفحة", "أكاديمية", "ديسمبر", "أغسطس", "نوفمبر", "سياسة", "فريق"]
        if w in text
    )
    reversed_hits = sum(
        1
        for w in ["عمتجملا", "تاسروكلا", "ةلئسألا", "ةحفص", "ربمسيد", "سطغأ", "ربمفون", "ةسايس", "قيرف"]
        if w in text
    )
    return {
        "basic_ar": basic_ar,
        "pres_forms": pres_forms,
        "indic_digits": indic_digits,
        "readable_hits": readable_hits,
        "reversed_hits": reversed_hits,
    }


def main() -> None:
    if not PDF_PATH.exists():
        raise FileNotFoundError(f"PDF not found at {PDF_PATH}")

    doc = fitz.open(PDF_PATH)
    plumber_doc = pdfplumber.open(PDF_PATH)

    summary = {
        "pdf_path": str(PDF_PATH),
        "num_pages": len(doc),
        "pages": [],
    }

    print(f"=== PDF Benchmark: {PDF_PATH.name} ({len(doc)} pages) ===\n")
    for i in range(len(doc)):
        page_num = i + 1
        fitz_page = doc[i]
        plumber_page = plumber_doc.pages[i]

        fitz_text = fitz_page.get_text("text") or ""
        plumber_text = plumber_page.extract_text() or ""

        fitz_nfkc = unicodedata.normalize("NFKC", fitz_text)
        plumber_nfkc = unicodedata.normalize("NFKC", plumber_text)

        images = fitz_page.get_images(full=True)
        plumber_tables = plumber_page.extract_tables() or []
        fitz_tables = fitz_page.find_tables().tables if hasattr(fitz_page, "find_tables") else []

        f_stats = count_arabic_stats(fitz_text)
        p_stats = count_arabic_stats(plumber_text)

        page_info = {
            "page": page_num,
            "images_count": len(images),
            "fitz_chars": len(fitz_text),
            "plumber_chars": len(plumber_text),
            "fitz_tables": len(fitz_tables),
            "plumber_tables": len(plumber_tables),
            "fitz_ar": f_stats,
            "plumber_ar": p_stats,
            "has_3c_in_fitz": "3c." in fitz_text or "Tearm" in fitz_text or "Elma" in fitz_text,
            "has_paper_club_scan_in_fitz": "Paper C|ub" in fitz_text or "KRAG" in fitz_text,
        }
        summary["pages"].append(page_info)

        print(
            f"P{page_num:02d} | imgs={len(images)} | "
            f"fitz={len(fitz_text):4d}ch (ar={f_stats['basic_ar']:3d}, pres={f_stats['pres_forms']:3d}, ok={f_stats['readable_hits']}, rev={f_stats['reversed_hits']}) | "
            f"plumber={len(plumber_text):4d}ch (ar={p_stats['basic_ar']:3d}, pres={p_stats['pres_forms']:3d}, ok={p_stats['readable_hits']}, rev={p_stats['reversed_hits']}) | "
            f"tbls(f/p)={len(fitz_tables)}/{len(plumber_tables)}"
        )

    # Print key diagnostic snippets
    print("\n--- SAMPLE SNIPPET: PAGE 2 (PyMuPDF raw vs NFKC) ---")
    p2 = doc[1].get_text("text")
    for line in p2.splitlines()[:14]:
        print("  ", repr(line))

    print("\n--- SAMPLE SNIPPET: PAGE 6 (Check 3c scanned box) ---")
    p6 = doc[5].get_text("text")
    print("  Images on P6:", doc[5].get_images(full=True))
    print("  fitz text len:", len(p6))
    for line in p6.splitlines():
        if any(k in line for k in ["3c", "Tearm", "Team", "Elma", "Cookie", "DUPLICATE"]):
            print("  ", repr(line))

    print("\n--- SAMPLE SNIPPET: PAGE 15 (Check Paper Club scan) ---")
    p15 = doc[14].get_text("text")
    print("  Images on P15:", doc[14].get_images(full=True))
    for line in p15.splitlines():
        if any(k in line for k in ["Paper", "KRAG", "Attention", "1706", "008", "Fixed"]):
            print("  ", repr(line))

    print("\n--- SAMPLE TABLES: PAGE 11 & PAGE 12 (pdfplumber) ---")
    for pno in (11, 12):
        tbls = plumber_doc.pages[pno - 1].extract_tables()
        print(f"  Page {pno} tables ({len(tbls)}):")
        for t in tbls:
            for row in t[:3]:
                print("    ", row)

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved benchmark report to {REPORT_PATH}")

    doc.close()
    plumber_doc.close()


if __name__ == "__main__":
    main()
