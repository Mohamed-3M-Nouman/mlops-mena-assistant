"""
Automated Evaluation Runner for the 26-question MLOps MENA benchmark (`eval/questions.json`).
Generates JSON + Markdown tables ready to embed directly in README.md.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent.assistant import MLOpsMENAAssistant


def score_answer(q_item: dict, response: dict) -> tuple[bool, list[str]]:
    ans = response["answer"]
    ans_low = ans.lower()
    reasons: list[str] = []

    is_oos = q_item["category"].startswith("out_of_scope")
    if is_oos:
        if not response.get("is_refusal"):
            reasons.append("Expected out-of-scope refusal")
        if "mlopsmena.com" not in ans_low and "hello@mlopsmena.com" not in ans_low:
            reasons.append("Missing community channel redirect")
    else:
        # Must include a section/page citation
        if not response.get("citations") and "page" not in ans_low and "صفح" not in ans_low:
            reasons.append("Missing citation")

    must_any = q_item.get("must_contain_any") or []
    if must_any and not any(tok.lower() in ans_low for tok in must_any):
        reasons.append(f"Missing any of {must_any}")

    must_not = q_item.get("must_not_contain") or []
    for bad in must_not:
        if bad.lower() in ans_low:
            reasons.append(f"Contained forbidden token {bad!r}")

    return len(reasons) == 0, reasons


def run_evaluation(tag: str = "main") -> dict:
    questions_path = ROOT / "eval" / "questions.json"
    questions = json.loads(questions_path.read_text(encoding="utf-8"))
    assistant = MLOpsMENAAssistant()

    rows = []
    passed = 0
    total_latency = 0

    for item in questions:
        res = assistant.answer(item["question"]).to_dict()
        ok, reasons = score_answer(item, res)
        passed += int(ok)
        total_latency += res.get("latency_ms", 0)
        rows.append(
            {
                "id": item["id"],
                "language": item["language"],
                "category": item["category"],
                "question": item["question"],
                "expected_answer": item["expected_answer"],
                "actual_answer": res["answer"],
                "citations": [c["label"] for c in res.get("citations", [])],
                "provider": res.get("provider"),
                "latency_ms": res.get("latency_ms"),
                "passed": ok,
                "reasons": reasons,
            }
        )

    summary = {
        "tag": tag,
        "total": len(rows),
        "passed": passed,
        "pass_rate_pct": round(100.0 * passed / max(1, len(rows)), 1),
        "avg_latency_ms": round(total_latency / max(1, len(rows)), 1),
        "results": rows,
    }

    out_dir = ROOT / "eval" / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_out = out_dir / f"eval_{tag}.json"
    md_out = out_dir / f"eval_{tag}.md"
    json_out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    md_lines = [
        f"# Evaluation Results ({tag})",
        "",
        f"- **Pass Rate:** {passed}/{len(rows)} ({summary['pass_rate_pct']}%)",
        f"- **Average Latency:** {summary['avg_latency_ms']} ms",
        "",
        "| ID | Lang | Category | Question | Expected (Summary) | Bot Answer (Summary) | Result |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        q_short = r["question"].replace("|", "\\|")
        exp_short = r["expected_answer"][:110].replace("|", "\\|").replace("\n", " ")
        act_short = r["actual_answer"][:140].replace("|", "\\|").replace("\n", " ")
        status = "✅ PASS" if r["passed"] else f"❌ FAIL ({'; '.join(r['reasons'])})"
        md_lines.append(
            f"| {r['id']} | {r['language']} | {r['category']} | {q_short} | {exp_short} | {act_short} | {status} |"
        )

    md_out.write_text("\n".join(md_lines), encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", default="main")
    args = parser.parse_args()
    res = run_evaluation(tag=args.tag)
    print(f"Eval [{res['tag']}]: {res['passed']}/{res['total']} passed ({res['pass_rate_pct']}%), avg {res['avg_latency_ms']} ms")
