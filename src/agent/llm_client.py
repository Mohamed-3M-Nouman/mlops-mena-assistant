"""
Node 3: Multi-Provider Free-Tier LLM Client with Automatic Fallback.

Fallback order (all $0 free tiers):
1. Sovereign Egypt (SovereignEG) — Qwen Free Tier (4M free tokens, OpenAI-compatible)
2. Groq Free Tier — llama-3.3-70b-versatile (OpenAI-compatible)
3. Google Gemini Free Tier — gemini-2.5-flash (REST API via httpx)
4. Zero-Downtime Extractive Fallback — returns grounded excerpts + citations with zero LLM
   if all providers are unconfigured or rate-limited (never leaks stack traces to users).
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass

import httpx
from openai import OpenAI

from src.config import settings
from src.rag.retriever import RetrievedChunk

logger = logging.getLogger(__name__)


@dataclass
class LLMResult:
    text: str
    provider: str
    model: str
    latency_ms: int
    fallback_chain_errors: list[str]


class MultiProviderLLMClient:
    def __init__(self) -> None:
        self._sovereign_client = (
            OpenAI(
                api_key=settings.sovereign_api_key,
                base_url=settings.sovereign_base_url,
                timeout=25.0,
                max_retries=1,
            )
            if settings.sovereign_api_key
            else None
        )
        self._groq_client = (
            OpenAI(
                api_key=settings.groq_api_key,
                base_url="https://api.groq.com/openai/v1",
                timeout=25.0,
                max_retries=1,
            )
            if settings.groq_api_key
            else None
        )

    @staticmethod
    def _sanitize_history(history: list[dict[str, str]] | None) -> list[dict[str, str]]:
        if not history:
            return []
        cleaned: list[dict[str, str]] = []
        for turn in history[-6:]:
            role = str(turn.get("role") or "").strip().lower()
            content = str(turn.get("content") or "").strip()
            if role in ("user", "assistant") and content:
                cleaned.append({"role": role, "content": content[:600]})
        return cleaned

    def _call_openai_compat(
        self,
        client: OpenAI,
        model: str,
        system_prompt: str,
        user_prompt: str,
        history: list[dict[str, str]] | None = None,
    ) -> str:
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(history or [])
        messages.append({"role": "user", "content": user_prompt})
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.1,
            max_tokens=700,
        )
        content = resp.choices[0].message.content or ""
        return content.strip()

    def _call_gemini_rest(
        self,
        system_prompt: str,
        user_prompt: str,
        history: list[dict[str, str]] | None = None,
    ) -> str:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.gemini_llm_model}:generateContent?key={settings.gemini_api_key}"
        )
        contents: list[dict[str, object]] = []
        for turn in history or []:
            gemini_role = "model" if turn["role"] == "assistant" else "user"
            contents.append({"role": gemini_role, "parts": [{"text": turn["content"]}]})
        contents.append({"role": "user", "parts": [{"text": user_prompt}]})
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 700},
        }
        resp = httpx.post(url, json=payload, timeout=25.0)
        resp.raise_for_status()
        data = resp.json()
        candidates = data.get("candidates") or []
        if not candidates:
            raise RuntimeError("Gemini returned empty candidates")
        parts = candidates[0].get("content", {}).get("parts") or []
        return "".join(p.get("text", "") for p in parts).strip()

    @staticmethod
    def _extractive_fallback(chunks: list[RetrievedChunk], language: str) -> str:
        """Graceful zero-LLM fallback when all free-tier APIs hit rate limits or are offline."""
        top = chunks[:2]
        if language != "en":
            header = "⚠️ مزودو الـ LLM المجانيون في حالة ضغط حالياً — إليك المعلومات المباشرة من قاعدة معرفة MLOps MENA:\n\n"
            body = "\n\n".join(f"• {c.text[:450]}\n  [{c.citation_ar}]" for c in top)
            return header + body
        header = "⚠️ Free-tier LLM providers are currently rate-limited — here are the direct grounded excerpts from the MLOps MENA knowledge base:\n\n"
        body = "\n\n".join(f"• {c.text[:450]}\n  [{c.citation_en}]" for c in top)
        return header + body

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        retrieved_chunks: list[RetrievedChunk],
        language: str,
        history: list[dict[str, str]] | None = None,
    ) -> LLMResult:
        errors: list[str] = []
        safe_history = self._sanitize_history(history)
        t0 = time.perf_counter()

        # 1. Primary: Sovereign Egypt (Qwen Free Tier — 4M tokens)
        if self._sovereign_client is not None:
            try:
                text = self._call_openai_compat(
                    self._sovereign_client,
                    settings.sovereign_llm_model,
                    system_prompt,
                    user_prompt,
                    history=safe_history,
                )
                if text:
                    return LLMResult(
                        text=text,
                        provider="sovereign_egypt",
                        model=settings.sovereign_llm_model,
                        latency_ms=int((time.perf_counter() - t0) * 1000),
                        fallback_chain_errors=errors,
                    )
            except Exception as exc:
                msg = f"sovereign_egypt failed: {type(exc).__name__}"
                logger.warning(msg)
                errors.append(msg)

        # 2. Fallback 1: Groq Free Tier
        if self._groq_client is not None:
            try:
                text = self._call_openai_compat(
                    self._groq_client,
                    settings.groq_llm_model,
                    system_prompt,
                    user_prompt,
                    history=safe_history,
                )
                if text:
                    return LLMResult(
                        text=text,
                        provider="groq",
                        model=settings.groq_llm_model,
                        latency_ms=int((time.perf_counter() - t0) * 1000),
                        fallback_chain_errors=errors,
                    )
            except Exception as exc:
                msg = f"groq failed: {type(exc).__name__}"
                logger.warning(msg)
                errors.append(msg)

        # 3. Fallback 2: Google Gemini Free Tier
        if settings.gemini_api_key:
            try:
                text = self._call_gemini_rest(system_prompt, user_prompt, history=safe_history)
                if text:
                    return LLMResult(
                        text=text,
                        provider="gemini",
                        model=settings.gemini_llm_model,
                        latency_ms=int((time.perf_counter() - t0) * 1000),
                        fallback_chain_errors=errors,
                    )
            except Exception as exc:
                msg = f"gemini failed: {type(exc).__name__}"
                logger.warning(msg)
                errors.append(msg)

        # 4. Graceful Extractive Fallback (never crashes or leaks stack traces!)
        return LLMResult(
            text=self._extractive_fallback(retrieved_chunks, language),
            provider="extractive_fallback",
            model="none",
            latency_ms=int((time.perf_counter() - t0) * 1000),
            fallback_chain_errors=errors or ["no_llm_api_key_configured"],
        )
