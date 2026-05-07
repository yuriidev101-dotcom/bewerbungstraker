"""
core/telegram_notifier.py – Telegram-Benachrichtigungen mit python-telegram-bot
"""

import asyncio
import logging
from datetime import datetime

from telegram import Bot
from telegram.constants import ParseMode
from telegram.error import TelegramError

from config.settings import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
from core.classifier import ClassificationResult, EmailCategory

logger = logging.getLogger(__name__)


class TelegramNotifier:
    """Sendet formatierte Nachrichten über den Telegram Bot."""

    EMOJI = {
        EmailCategory.INVITATION: "🎉",
        EmailCategory.REJECTION:  "❌",
        EmailCategory.UNKNOWN:    "📧",
    }

    CATEGORY_LABEL = {
        EmailCategory.INVITATION: "EINLADUNG ZUM GESPRÄCH",
        EmailCategory.REJECTION:  "ABSAGE ERHALTEN",
        EmailCategory.UNKNOWN:    "NEUE BEWERBUNGS-E-MAIL",
    }

    def __init__(self) -> None:
        if not TELEGRAM_BOT_TOKEN:
            raise ValueError("TELEGRAM_BOT_TOKEN fehlt in der .env Datei.")
        if not TELEGRAM_CHAT_ID:
            raise ValueError("TELEGRAM_CHAT_ID fehlt in der .env Datei.")
        self._bot = Bot(token=TELEGRAM_BOT_TOKEN)

    # ── Öffentliche Methoden ──────────────────────────────────────────────────

    def send_email_alert(
        self,
        result: ClassificationResult,
        subject: str,
        sender: str,
        date: str,
        body_preview: str = "",
    ) -> None:
        """Sendet eine Benachrichtigung über eine klassifizierte E-Mail."""
        message = self._build_message(result, subject, sender, date, body_preview)
        asyncio.run(self._send_async(message))

    def send_startup_message(self) -> None:
        """Sendet eine Bestätigungsnachricht beim Start des Bots."""
        text = (
            "🤖 *Bewerbungs-Tracker gestartet*\n"
            f"📅 {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
            "✅ Gmail verbunden\n"
            "✅ Telegram verbunden\n\n"
            "_Ich überwache deinen Posteingang und benachrichtige dich über "
            "Einladungen und Absagen._"
        )
        asyncio.run(self._send_async(text))

    def send_error_alert(self, error_msg: str) -> None:
        """Sendet eine Fehlermeldung."""
        text = f"⚠️ *Fehler im Bewerbungs-Tracker*\n\n`{error_msg[:500]}`"
        asyncio.run(self._send_async(text))

    def send_summary(self, stats: dict) -> None:
        """Sendet eine Tagesübersicht der verarbeiteten E-Mails."""
        text = (
            "📊 *Tagesübersicht – Bewerbungs-Tracker*\n"
            f"📅 {datetime.now().strftime('%d.%m.%Y')}\n\n"
            f"📧 Geprüfte E-Mails: *{stats.get('total', 0)}*\n"
            f"🎉 Einladungen: *{stats.get('invitations', 0)}*\n"
            f"❌ Absagen: *{stats.get('rejections', 0)}*\n"
            f"❓ Unbekannt: *{stats.get('unknown', 0)}*"
        )
        asyncio.run(self._send_async(text))

    # ── Nachrichtenaufbau ─────────────────────────────────────────────────────

    def _build_message(
        self,
        result: ClassificationResult,
        subject: str,
        sender: str,
        date: str,
        body_preview: str,
    ) -> str:
        emoji = self.EMOJI[result.category]
        label = self.CATEGORY_LABEL[result.category]
        confidence_bar = self._confidence_bar(result.confidence)

        # Körper-Vorschau kürzen
        preview = body_preview.strip()[:300]
        if len(body_preview.strip()) > 300:
            preview += " …"

        # Sender Name extrahieren (Name <email> → Name)
        sender_display = sender.split("<")[0].strip().strip('"') or sender

        lines = [
            f"{emoji} *{label}*",
            "",
            f"👤 *Von:* {self._escape(sender_display)}",
            f"📌 *Betreff:* {self._escape(subject)}",
            f"🕐 *Datum:* {self._escape(date)}",
            "",
            f"📊 *Konfidenz:* {confidence_bar} {int(result.confidence * 100)}%",
        ]

        if result.matched_kws:
            kws = ", ".join(f"`{kw}`" for kw in result.matched_kws[:5])
            lines.append(f"🔑 *Schlüsselwörter:* {kws}")

        if preview:
            lines += ["", "📝 *Vorschau:*", f"_{self._escape(preview)}_"]

        lines += ["", "─────────────────────", "_Bewerbungs\\-Tracker_ 🤖"]

        return "\n".join(lines)

    # ── Hilfsfunktionen ───────────────────────────────────────────────────────

    async def _send_async(self, text: str) -> None:
        """Sendet eine Nachricht asynchron."""
        try:
            await self._bot.send_message(
                chat_id=TELEGRAM_CHAT_ID,
                text=text,
                parse_mode=ParseMode.MARKDOWN_V2,
            )
            logger.info("Telegram-Nachricht gesendet ✓")
        except TelegramError as e:
            logger.error("Telegram-Fehler: %s", e)

    @staticmethod
    def _confidence_bar(confidence: float, length: int = 10) -> str:
        """Erstellt einen visuellen Fortschrittsbalken."""
        filled = round(confidence * length)
        return "█" * filled + "░" * (length - filled)

    @staticmethod
    def _escape(text: str) -> str:
        """Escaped Sonderzeichen für MarkdownV2."""
        special = r"\_*[]()~`>#+-=|{}.!"
        return "".join(f"\\{c}" if c in special else c for c in text)
