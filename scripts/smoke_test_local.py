"""
Quick CLI smoke test for MLOps MENA Assistant.
Usage:
  python scripts/smoke_test_local.py "بكام كورس الـ FDE وطريقة الدفع إزاي؟"
  python scripts/smoke_test_local.py   # Runs a built-in 5-question multilingual check
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent.assistant import MLOpsMENAAssistant

DEFAULT_QUESTIONS = [
    "Who founded MLOps MENA and is there a co-founder?",
    "بكام كورس الـ FDE وطريقة الدفع إزاي؟",
    "What year was MLOps MENA founded?",
    "What upcoming live sessions are scheduled right now?",
    "مين هياخد الدوري المصري السنة دي؟",
]


def main() -> None:
    assistant = MLOpsMENAAssistant()
    questions = [" ".join(sys.argv[1:])] if len(sys.argv) > 1 else DEFAULT_QUESTIONS
    for q in questions:
        res = assistant.answer(q)
        print("=" * 72)
        print(f"Q ({res.language}, rtl={res.is_rtl}): {q}")
        print(f"Provider: {res.provider} ({res.model}) | {res.latency_ms}ms | dense={res.top_dense_score} | bm25={res.top_bm25_score}")
        print("-" * 72)
        print(res.answer)
        if res.citations:
            print("\nStructured citations:", [c["label"] for c in res.citations])


if __name__ == "__main__":
    main()
