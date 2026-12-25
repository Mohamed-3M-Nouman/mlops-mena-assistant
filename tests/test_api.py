"""
API and end-to-end integration tests for FastAPI (/health, /api/chat, error handling).
Works completely offline ($0) using the local FAISS+BM25 index and extractive fallback
when no LLM API key is configured.
"""
from __future__ import annotations

from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["chunks_indexed"] >= 35


def test_web_ui_served() -> None:
    resp = client.get("/")
    assert resp.status_code == 200
    assert "MLOps MENA Assistant" in resp.text


def test_chat_out_of_scope_refusal_en_and_ar() -> None:
    resp_en = client.post("/api/chat", json={"message": "What is the weather in Assiut tomorrow?"})
    assert resp_en.status_code == 200
    d_en = resp_en.json()
    assert d_en["is_refusal"] is True
    assert d_en["is_rtl"] is False
    assert "mlopsmena.com" in d_en["answer"]

    resp_ar = client.post("/api/chat", json={"message": "مين هياخد الدوري المصري السنة دي؟"})
    assert resp_ar.status_code == 200
    d_ar = resp_ar.json()
    assert d_ar["is_refusal"] is True
    assert d_ar["is_rtl"] is True
    assert "mlopsmena.com" in d_ar["answer"]


def test_chat_in_scope_bilingual_with_citations() -> None:
    resp = client.post("/api/chat", json={"message": "بكام كورس الـ FDE وطريقة الدفع إزاي؟"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_refusal"] is False
    assert data["is_rtl"] is True
    assert len(data["citations"]) >= 1
    assert "5,000" in data["answer"] or "5000" in data["answer"] or "EGP" in data["answer"]


def test_chat_accepts_history_for_followup() -> None:
    payload = {
        "message": "ومدته قد إيه؟",
        "history": [
            {"role": "user", "content": "بكام كورس الـ FDE؟"},
            {
                "role": "assistant",
                "content": "سعر كورس Forward Deployed Engineer (FDE) هو 5,000 جنيه مصري.",
            },
        ],
    }
    resp = client.post("/api/chat", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_refusal"] is False
    assert data["is_rtl"] is True
    assert len(data["citations"]) >= 1
    assert any(str(c.get("section_number")) == "6" for c in data["citations"])
