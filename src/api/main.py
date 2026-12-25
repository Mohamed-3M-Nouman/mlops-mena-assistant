"""
Production FastAPI Server for MLOps MENA Agentic RAG Assistant.
Serves BOTH production channels from a single $0 container:
1. Website Chat UI + Embeddable Chat Widget (full Arabic RTL + English LTR support)
2. Telegram Bot Webhook (POST /api/telegram/webhook)
"""
from __future__ import annotations

import asyncio
import logging
import time
from collections import defaultdict
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.agent.assistant import MLOpsMENAAssistant
from src.bot.telegram_bot import handle_telegram_update, register_webhook
from src.config import PROJECT_ROOT, settings

logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
# Prevent httpx/httpcore from logging Telegram Bot API URLs (which contain the bot token)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logger = logging.getLogger("mlops_mena_api")

WEB_DIR = PROJECT_ROOT / "web"
_IP_TIMESTAMPS: dict[str, list[float]] = defaultdict(list)
MAX_WEB_REQS_PER_MIN = 25

assistant_instance: MLOpsMENAAssistant | None = None


def get_assistant() -> MLOpsMENAAssistant:
    global assistant_instance
    if assistant_instance is None:
        assistant_instance = MLOpsMENAAssistant()
    return assistant_instance


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Preload retriever & index at startup so first user request is fast
    try:
        get_assistant()
        logger.info("MLOpsMENAAssistant initialized successfully.")
    except Exception as exc:
        logger.error("Assistant startup initialization failed: %s", exc)

    if settings.telegram_bot_token and settings.public_base_url:
        try:
            wh_res = await register_webhook()
            logger.info("Telegram webhook registration: %s", wh_res)
        except Exception as exc:
            logger.warning("Telegram webhook registration failed: %s", exc)
    yield


app = FastAPI(
    title="MLOps MENA Assistant API",
    description="Bilingual (AR/EN) Agentic RAG assistant for MLOps MENA Community",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled server exception: %s", exc)
    return JSONResponse(
        status_code=500,
        content={
            "error": "A temporary error occurred while processing your request. Please try again.",
            "error_ar": "حدث خطأ مؤقت أثناء معالجة طلبك. يرجى المحاولة مرة أخرى.",
        },
    )


class ChatHistoryTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1200)
    history: list[ChatHistoryTurn] = Field(default_factory=list, max_length=12)


def _check_ip_rate_limit(ip: str) -> bool:
    now = time.time()
    recent = [ts for ts in _IP_TIMESTAMPS[ip] if now - ts < 60.0]
    _IP_TIMESTAMPS[ip] = recent
    if len(recent) >= MAX_WEB_REQS_PER_MIN:
        return False
    recent.append(now)
    return True


@app.get("/health")
async def health() -> dict[str, Any]:
    asst = get_assistant()
    configured_llms = [
        name
        for name, present in [
            ("sovereign_egypt", bool(settings.sovereign_api_key)),
            ("groq", bool(settings.groq_api_key)),
            ("gemini", bool(settings.gemini_api_key)),
        ]
        if present
    ]
    return {
        "status": "ok",
        "chunks_indexed": len(asst.retriever.chunks),
        "embedding_provider": asst.retriever.meta.get("embedding_provider"),
        "embedding_model": asst.retriever.meta.get("embedding_model"),
        "llm_providers_configured": configured_llms,
        "telegram_configured": bool(settings.telegram_bot_token),
    }


@app.post("/api/chat")
async def chat_endpoint(payload: ChatRequest, request: Request) -> dict[str, Any]:
    client_ip = request.client.host if request.client else "unknown"
    if not _check_ip_rate_limit(client_ip):
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded (25 requests/minute). Please wait a moment.",
        )
    asst = get_assistant()
    history = [turn.model_dump() for turn in payload.history[-6:]]
    result = await asyncio.to_thread(asst.answer, payload.message, history)
    return result.to_dict()


@app.post("/api/telegram/webhook")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> dict[str, bool]:
    if settings.telegram_webhook_secret and x_telegram_bot_api_secret_token != settings.telegram_webhook_secret:
        raise HTTPException(status_code=403, detail="Invalid webhook secret")
    update = await request.json()
    asst = get_assistant()
    await handle_telegram_update(update, asst)
    return {"ok": True}


if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")

    @app.get("/")
    async def serve_web_app() -> FileResponse:
        return FileResponse(WEB_DIR / "index.html")
