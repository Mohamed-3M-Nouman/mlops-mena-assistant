"""
Single-command reproducible pipeline:
  PDF -> Hybrid Extraction -> Programmatic Cleaning -> Chunking -> FAISS + BM25 Index.

Usage:
  python scripts/build_pipeline.py                # Full rebuild from PDF
  python scripts/build_pipeline.py --skip-extract # Reuse cached extracted_raw.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.ingestion.pipeline import run_ingestion
from src.rag.index_builder import build_indices


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild clean KB and FAISS+BM25 indices from PDF.")
    parser.add_argument("--skip-extract", action="store_true", help="Skip PDF OCR extraction and reuse cached JSON")
    parser.add_argument("--embedding-provider", default=None, help="Override EMBEDDING_PROVIDER (local|sovereign|gemini)")
    args = parser.parse_args()

    print("[1/2] Running PDF ingestion & cleaning pipeline...")
    ingest_res = run_ingestion(skip_extract=args.skip_extract)
    print(json.dumps(ingest_res, ensure_ascii=False, indent=2))

    print("\n[2/2] Building structure-aware chunks and FAISS + BM25 indices...")
    index_res = build_indices(embedding_provider=args.embedding_provider)
    print(json.dumps(index_res, ensure_ascii=False, indent=2))
    print("\nPipeline rebuild complete!")


if __name__ == "__main__":
    main()
