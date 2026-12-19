"""
Telegram Bot handler for MLOps MENA Assistant.
Supports both:
- Production Webhook mode (integrated directly into FastAPI at POST /api/telegram/webhook)
- Local Long-Polling mode (`python -m src.bot.telegram_bot --poll`) for local testing
"""
from __future__ import annotations

import asyncio
import logging
import time
from collections import defaultdict
from typing import Any

import httpx

from src.agent.assistant import MLOpsMENAAssistant
from src.agent.prompts import COMMUNITY_CHANNELS_AR, COMMUNITY_CHANNELS_EN
from src.config import settings

logger = logging.getLogger(__name__)

# Simple per-chat sliding window rate limiter (15 msgs / 60s)
_CHAT_TIMESTAMPS: dict[int, list[float]] = defaultdict(list)
MAX_MSGS_PER_MIN = 15

WELCOME_TEXT = (
    "👋 أهلاً بك في مساعد مجتمع **MLOps MENA**!\n"
    "Welcome to the **MLOps MENA** Community Assistant!\n\n"
    "اسألني بالعربي (فصحى أو عامية مصرية) أو بالإنجليزي عن:\n"
    "• المجتمع والفريق والقادة\n"
    "• الأكاديمية والكورسات (Practitioner / FDE / LLMOps) والأسعار والشهادات\n"
    "• خرائط التعلم (Roadmaps) والـ Student Guides\n"
    "• نادي الكتاب (Book Club) ونادي الأوراق البحثية (Paper Club) وقناة اليوتيوب\n\n"
    "كل إجابة بتيجي بالمصدر (القسم + رقم الصفحة من قاعدة المعرفة).\n"
    "جرّب /examples لأمثلة جاهزة، أو /channels لقنوات المجتمع."
)

EXAMPLES_TEXT = (
    "💡 أمثلة أسئلة يمكنك تجربتها الآن:\n\n"
    "🇪🇬 عامية مصرية:\n"
    "• بكام كورس الـ FDE وطريقة الدفع إزاي؟\n"
    "• لو أنا شغال DevOps أبدأ بأي roadmap؟\n"
    "• التسجيلات بتفضل موجودة على يوتيوب ولا بتتشال؟\n\n"
    "🇸🇦 عربي فصحى:\n"
    "• من هم القادة الستة في فريق MLOps MENA؟\n"
    "• ما هو الكتاب الذي يقرأه نادي الكتاب؟\n\n"
    "🇬🇧 English:\n"
    "• What is the refund policy for paid courses?\n"
    "• What year was MLOps MENA founded?\n"
    "• How many phases and resources are in the MLOps Roadmap for Seniors?"
)

CHANNELS_TEXT = f"{COMMUNITY_CHANNELS_AR}\n\n---\n\n{COMMUNITY_CHANNELS_EN}"


def _is_rate_limited(chat_id: int) -> bool:
    now = time.time()
    recent = [ts for ts in _CHAT_TIMESTAMPS[chat_id] if now - ts < 60.0]
    _CHAT_TIMESTAMPS[chat_id] = recent
    if len(recent) >= MAX_MSGS_PER_MIN:
        return True
    recent.append(now)
    return False


async def send_telegram_message(chat_id: int, text: str) -> None:
    if not settings.telegram_bot_token:
        logger.warning("TELEGRAM_BOT_TOKEN is not set; skipping sendMessage.")
        return
    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    # Telegram message max length is 4096 chars
    payload = {
        "chat_id": chat_id,
        "text": text[:4000],
        "disable_web_page_preview": True,
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(url, json=payload)
        if resp.status_code != 200:
            logger.error("Telegram sendMessage failed (%s): %s", resp.status_code, resp.text[:200])


async def send_typing_action(chat_id: int) -> None:
    if not settings.telegram_bot_token:
        return
    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendChatAction"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(url, json={"chat_id": chat_id, "action": "typing"})
    except Exception:
        pass


async def handle_telegram_update(update: dict[str, Any], assistant: MLOpsMENAAssistant) -> None:
    """Process an incoming Telegram Update JSON safely without exposing stack traces."""
    message = update.get("message") or update.get("edited_message")
    if not message:
        return
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    text = (message.get("text") or "").strip()
    if not chat_id or not text:
        return

    cmd = text.split()[0].lower().split("@")[0]
    if cmd in ("/start", "/help"):
        await send_telegram_message(chat_id, WELCOME_TEXT)
        return
    if cmd == "/examples":
        await send_telegram_message(chat_id, EXAMPLES_TEXT)
        return
    if cmd == "/channels":
        await send_telegram_message(chat_id, CHANNELS_TEXT)
        return

    if _is_rate_limited(chat_id):
        await send_telegram_message(
            chat_id,
            "⏳ من فضلك انتظر دقيقة قبل إرسال المزيد من الأسئلة.\nPlease wait a minute before sending more messages.",
        )
        return

    await send_typing_action(chat_id)
    try:
        res = await asyncio.to_thread(assistant.answer, text)
        await send_telegram_message(chat_id, res.answer)
    except Exception as exc:
        logger.exception("Error handling Telegram message: %s", exc)
        await send_telegram_message(
            chat_id,
            "⚠️ حصل خطأ مؤقت أثناء معالجة سؤالك، حاول تاني بعد لحظات.\n"
            "Sorry, a temporary error occurred. Please try again in a moment.",
        )


async def register_webhook(public_base_url: str | None = None) -> dict[str, Any]:
    """Configure Telegram webhook pointing to {public_base_url}/api/telegram/webhook."""
    base = (public_base_url or settings.public_base_url).rstrip("/")
    if not settings.telegram_bot_token or not base:
        return {"skipped": True, "reason": "Missing TELEGRAM_BOT_TOKEN or PUBLIC_BASE_URL"}
    webhook_url = f"{base}/api/telegram/webhook"
    payload: dict[str, Any] = {"url": webhook_url, "drop_pending_updates": False}
    if settings.telegram_webhook_secret:
        payload["secret_token"] = settings.telegram_webhook_secret
    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/setWebhook"
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(url, json=payload)
        return resp.json()


async def _run_local_polling() -> None:
    if not settings.telegram_bot_token:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN in .env to run local polling.")
    assistant = MLOpsMENAAssistant()
    base = f"https://api.telegram.org/bot{settings.telegram_bot_token}"
    async with httpx.AsyncClient(timeout=35.0) as client:
        # Remove webhook before polling
        await client.post(f"{base}/deleteWebhook")
        print("Telegram bot polling started! Press Ctrl+C to stop.")
        offset = 0
        while True:
            try:
                resp = await client.get(f"{base}/getUpdates", params={"timeout": 25, "offset": offset})
                data = resp.json()
                for upd in data.get("result", []):
                    offset = upd["update_id"] + 1
                    await handle_telegram_update(upd, assistant)
            except Exception as exc:
                logger.warning("Polling error: %s", exc)
                await asyncio.sleep(3)


if __name__ == "__main__":
    asyncio.run(_run_local_polling())
