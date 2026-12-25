"""
Telegram Bot handler for MLOps MENA Assistant.
Supports both:
- Production Webhook mode (integrated directly into FastAPI at POST /api/telegram/webhook)
- Local Long-Polling mode (`python -m src.bot.telegram_bot --poll`) for local testing
"""
from __future__ import annotations

import asyncio
import html
import logging
import re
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

# Short-term in-memory conversation history per chat_id (last 6 msgs / 3 turns, 20m TTL)
_CHAT_HISTORY: dict[int, list[dict[str, str]]] = {}
_CHAT_LAST_ACTIVE: dict[int, float] = {}
HISTORY_TTL_SEC = 1200
MAX_HISTORY_TURNS = 6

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


_CODE_SPAN_RE = re.compile(r"`([^`\n]+)`")
_LINK_RE = re.compile(r"\[([^\[\]\n]+)\]\(((?:https?://|mailto:)[^\s)]+)\)", re.IGNORECASE)
_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
_HEADING_RE = re.compile(r"^#{1,6}\s+(.+)$", re.MULTILINE)


def _markdown_to_telegram_html(text: str) -> str:
    """Convert basic Markdown to Telegram-safe HTML without corrupting raw tags or code spans."""
    escaped = html.escape(text, quote=False)

    code_spans: list[str] = []

    def _protect_code(match: re.Match[str]) -> str:
        token = f"\x00TG_CODE_{len(code_spans)}\x00"
        code_spans.append(f"<code>{match.group(1)}</code>")
        return token

    out = _CODE_SPAN_RE.sub(_protect_code, escaped)

    def _replace_link(match: re.Match[str]) -> str:
        label = match.group(1)
        url = match.group(2).replace('"', "&quot;")
        return f'<a href="{url}">{label}</a>'

    out = _LINK_RE.sub(_replace_link, out)
    out = _BOLD_RE.sub(r"<b>\1</b>", out)

    def _replace_heading(match: re.Match[str]) -> str:
        content = match.group(1).replace("<b>", "").replace("</b>", "")
        return f"<b>{content}</b>"

    out = _HEADING_RE.sub(_replace_heading, out)

    for idx, code_html in enumerate(code_spans):
        out = out.replace(f"\x00TG_CODE_{idx}\x00", code_html)

    return out


async def send_telegram_message(chat_id: int, text: str) -> None:
    if not settings.telegram_bot_token:
        logger.warning("TELEGRAM_BOT_TOKEN is not set; skipping sendMessage.")
        return
    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    # Telegram message max length is 4096 chars; keep <= 4000 after HTML escaping/conversion.
    raw_text = text[:4000]
    html_text = _markdown_to_telegram_html(raw_text)
    if len(html_text) > 4000:
        lo, hi = 0, len(raw_text)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if len(_markdown_to_telegram_html(raw_text[:mid])) <= 4000:
                lo = mid
            else:
                hi = mid - 1
        raw_text = raw_text[:lo]
        html_text = _markdown_to_telegram_html(raw_text)

    payload = {
        "chat_id": chat_id,
        "text": html_text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(url, json=payload)
        if resp.status_code == 400:
            logger.warning(
                "Telegram HTML sendMessage returned 400 (%s); retrying as plain text.",
                resp.text[:200],
            )
            plain_payload = {
                "chat_id": chat_id,
                "text": raw_text,
                "disable_web_page_preview": True,
            }
            resp = await client.post(url, json=plain_payload)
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


def _format_telegram_reply(answer: str, citations: list[dict[str, Any]], is_rtl: bool) -> str:
    """Append a compact deduplicated sources footer for Telegram messages."""
    if not citations:
        return answer
    seen: set[str] = set()
    labels: list[str] = []
    for c in citations:
        label = str(c.get("label") or "").strip()
        if label and label not in seen:
            seen.add(label)
            labels.append(label)
        if len(labels) >= 3:
            break
    if not labels:
        return answer
    heading = "📄 **المصادر:**" if is_rtl else "📄 **Sources:**"
    bullets = "\n".join(f"• {lbl}" for lbl in labels)
    return f"{answer.rstrip()}\n\n{heading}\n{bullets}"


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
    if cmd == "/new":
        _CHAT_HISTORY.pop(chat_id, None)
        _CHAT_LAST_ACTIVE.pop(chat_id, None)
        await send_telegram_message(
            chat_id,
            "🔄 تم بدء محادثة جديدة! اسألني أي سؤال عن مجتمع MLOps MENA.\n"
            "Started a new conversation! Ask me anything about MLOps MENA.",
        )
        return
    if cmd in ("/start", "/help"):
        if cmd == "/start":
            _CHAT_HISTORY.pop(chat_id, None)
            _CHAT_LAST_ACTIVE.pop(chat_id, None)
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

    now = time.time()
    if now - _CHAT_LAST_ACTIVE.get(chat_id, 0.0) > HISTORY_TTL_SEC:
        _CHAT_HISTORY.pop(chat_id, None)
    history = list(_CHAT_HISTORY.get(chat_id, []))

    await send_typing_action(chat_id)
    try:
        res = await asyncio.to_thread(assistant.answer, text, history)
        reply_text = _format_telegram_reply(res.answer, res.citations, res.is_rtl)
        await send_telegram_message(chat_id, reply_text)

        updated = history + [
            {"role": "user", "content": text[:600]},
            {"role": "assistant", "content": res.answer[:600]},
        ]
        _CHAT_HISTORY[chat_id] = updated[-MAX_HISTORY_TURNS:]
        _CHAT_LAST_ACTIVE[chat_id] = now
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
