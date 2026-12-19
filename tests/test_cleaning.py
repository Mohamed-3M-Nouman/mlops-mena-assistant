"""
Automated verification tests proving every single trap in mlops-mena-knowledge-base-messy.pdf
(19 pages) was programmatically cleaned and verified.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from src.config import settings

JSONL_PATH = settings.processed_dir / "knowledge_base_clean.jsonl"
MD_PATH = settings.processed_dir / "knowledge_base_clean.md"
REPORT_PATH = settings.processed_dir / "cleaning_report.json"


@pytest.fixture(scope="module")
def clean_docs() -> list[dict]:
    assert JSONL_PATH.exists(), "Run `python -m src.ingestion.pipeline` first."
    return [json.loads(line) for line in JSONL_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]


@pytest.fixture(scope="module")
def full_text(clean_docs: list[dict]) -> str:
    return "\n\n".join(d["content"] for d in clean_docs)


def test_clean_outputs_exist_and_non_empty(clean_docs: list[dict]) -> None:
    assert len(clean_docs) >= 24
    assert MD_PATH.exists() and MD_PATH.stat().st_size > 10_000
    assert REPORT_PATH.exists()


def test_no_boilerplate_or_headers_footers(full_text: str) -> None:
    forbidden = [
        "Lorem ipsum",
        "Cookie notice:",
        "This site uses cookies",
        "ملفات تعريف الارتباط",
        "without warranty of any kind",
        "This paragraph intentionally left verbose",
        "إخلاء مسؤولية",
        "This glossary is generic",
        "Appendix C",
        "Internal-ish draft",
        "dedupe this doc lol",
        "FINAL ✔",
        "end of scan",
    ]
    for phrase in forbidden:
        assert phrase.lower() not in full_text.lower(), f"Boilerplate leaked into clean KB: {phrase!r}"


def test_no_archived_or_outdated_blocks(clean_docs: list[dict], full_text: str) -> None:
    assert "UPCOMING — Docker Deep Dive" not in full_text
    assert "UPCOMING — The On-Prem MLOps Playbook" not in full_text
    assert "OLD COPY" not in full_text
    assert "YouTube views 4K+" not in full_text
    # Ensure Section 2 stats table has current figures and NOT stale 1K YT / 5K+ LinkedIn rows
    sec2 = next(d for d in clean_docs if d["doc_id"] == "sec02_statistics")
    assert "3.52K" in sec2["content"]
    assert "7,388" in sec2["content"]
    assert "| YouTube subscribers | 1K |" not in sec2["content"]
    assert "| Roadmaps | 7 |" not in sec2["content"]


def test_no_arabic_indic_digits_remain(full_text: str) -> None:
    indic = re.findall(r"[\u0660-\u0669]", full_text)
    assert not indic, f"Arabic-Indic digits still present: {indic[:10]}"


def test_ocr_scans_captured_and_repaired(clean_docs: list[dict], full_text: str) -> None:
    # Page 6 3c Team Members scan
    sec3c = next(d for d in clean_docs if d["doc_id"] == "sec03c_team_members")
    assert sec3c["pages"] == [6]
    for expected_name in ["Abdallah Elmalawany", "Amira Tantawy", "Omar Khalil", "Ibrahim Mamdouh", "Platform & Social Media"]:
        assert expected_name in sec3c["content"], f"Missing repaired 3c name: {expected_name}"

    # Page 15 Paper Club scan
    paper = next(d for d in clean_docs if d["doc_id"] == "sec10_paper_club")
    assert paper["pages"] == [15]
    for expected_token in ["KRAG", "Omar Abdel Hamid", "Attention Is All You Need", "Ahmed Abdelaal", "1706.03762"]:
        assert expected_token in paper["content"], f"Missing repaired Paper Club fact: {expected_token}"

    # No OCR corruption tokens anywhere (use word boundaries to avoid matching 'learning' -> 'rnin')
    for bad_pat in [r"\bTearn\b", r"\bmernbers\b", r"\bAhrned\b", r"\bArnira\b", r"Elma-\s+lawany", r"bui-\s+lds", r"bui-\s+148", r"\brnin\b", r"\bcomrnunity\b", r"Kha\|il", r"P\|atform"]:
        assert not re.search(bad_pat, full_text), f"Unrepaired OCR noise leaked: {bad_pat!r}"


def test_split_roadmaps_table_merged_and_columns_fixed(clean_docs: list[dict]) -> None:
    rm = next(d for d in clean_docs if d["doc_id"] == "sec07_roadmaps_table")
    assert rm["pages"] == [11, 12]
    assert "| MLOps Roadmap for Seniors | Mid → Senior | Ongoing — pick 2–3 specialisations | 7 | 85 |" in rm["content"]
    assert "| AWS Certified AI Practitioner (AIF-C01) | Beginner → Exam-ready | 8 weeks, 6–8 h/week | 4 | 8 |" in rm["content"]
    assert "| DevOps to MLOps Transition | DevOps → MLOps |" in rm["content"]
    assert "322" in rm["content"]


def test_faq_repaired_and_true_pdf_page_numbers(clean_docs: list[dict]) -> None:
    faqs = [d for d in clean_docs if d["doc_id"].startswith("sec11_faq_")]
    assert len(faqs) == 10
    for f in faqs:
        assert f["pages"] == [16], f"FAQ must cite true PDF page 16 (not misprinted 17): {f['doc_id']}"

    # Verify cross-swapped Q4 & Q5 are fixed
    q_roadmap = next(f for f in faqs if "Which roadmap should I start with?" in f["content"])
    assert "Basic MLOps Engineer" in q_roadmap["content"]
    assert "reproducibility" not in q_roadmap["content"]

    q_research = next(f for f in faqs if "Can researchers get help?" in f["content"])
    assert "reproducibility" in q_research["content"]
    assert "Basic MLOps Engineer" not in q_research["content"]

    # Verify Arabic inverted Q/A with 48h rule
    q_rec = next(f for f in faqs if "التسجيلات بتفضل متاحة" in f["content"])
    assert "48" in q_rec["content"]

    # Verify Section 12 Policies anchored to true PDF page 17 (not misprinted 16)
    refunds = next(d for d in clean_docs if d["doc_id"] == "sec12_refunds")
    assert refunds["pages"] == [17]


def test_page10_unique_content_preserved_while_deduped(clean_docs: list[dict]) -> None:
    doc_ids = {d["doc_id"] for d in clean_docs}
    assert "sec06_other_courses" in doc_ids
    assert "sec06_3_learning_paths" in doc_ids
    other = next(d for d in clean_docs if d["doc_id"] == "sec06_other_courses")
    assert "Sameh Amin" in other["content"]
    assert "Kubernetes Mastery" in other["content"]
    paths = next(d for d in clean_docs if d["doc_id"] == "sec06_3_learning_paths")
    assert "MLOps Engineer path" in paths["content"]


def test_urls_and_emails_intact(full_text: str) -> None:
    for url in [
        "hello@mlopsmena.com",
        "linkedin.com/company/mlops-mena",
        "academy.mlopsmena.com/en/verify-certificate",
        "academy.mlopsmena.com/en/contact",
        "@MLOpsMENACommunity",
    ]:
        assert url in full_text, f"Expected intact URL/contact missing: {url}"
