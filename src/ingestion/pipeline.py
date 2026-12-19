"""
Single-command reproducible ingestion pipeline:
    PDF -> Hybrid Extraction (PyMuPDF + pdfplumber + Tesseract OCR)
        -> Programmatic Cleaning (normalize, strip boilerplate, merge tables, repair FAQ, dedup)
        -> Committed Clean JSONL + Markdown + Cleaning Report.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.config import settings
from src.ingestion.clean import clean_extracted_data, save_clean_outputs
from src.ingestion.extract import extract_pdf


def run_ingestion(pdf_path: Path | None = None, skip_extract: bool = False) -> dict:
    raw_path = settings.processed_dir / "extracted_raw.json"
    if skip_extract and raw_path.exists():
        raw_data = json.loads(raw_path.read_text(encoding="utf-8"))
    else:
        raw_data = extract_pdf(pdf_path=pdf_path or settings.raw_pdf_path, output_json=raw_path)

    docs, report = clean_extracted_data(raw_data)
    jsonl_p, md_p, report_p = save_clean_outputs(docs, report)
    return {
        "raw_path": str(raw_path),
        "jsonl_path": str(jsonl_p),
        "md_path": str(md_p),
        "report_path": str(report_p),
        "clean_documents_count": len(docs),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run MLOps MENA PDF ingestion & cleaning pipeline.")
    parser.add_argument("--skip-extract", action="store_true", help="Reuse cached extracted_raw.json")
    args = parser.parse_args()
    res = run_ingestion(skip_extract=args.skip_extract)
    print(json.dumps(res, ensure_ascii=False, indent=2))
