"""
main.py – Bewerbungs-Tracker Hauptprogramm
==========================================
Startet den Monitoring-Loop und koordiniert Gmail-Abruf,
Klassifikation und Telegram-Benachrichtigungen.
"""

import logging
import sys
import time
from collections import defaultdict
from datetime import datetime

import schedule

from config.settings import CHECK_INTERVAL_SECONDS, DEBUG
from core.classifier import EmailCategory, EmailClassifier
from core.gmail_client import GmailClient
from core.telegram_notifier import TelegramNotifier

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG if DEBUG else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("bewerbungs_tracker.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("main")


class BewerbungsTracker:
    """
    Orchestriert den gesamten Tracking-Prozess:
    Gmail → Klassifikation → Telegram-Benachrichtigung
    """

    def __init__(self) -> None:
        self.gmail      = GmailClient()
        self.classifier = EmailClassifier()
        self.notifier   = TelegramNotifier()
        self.daily_stats: dict[str, int] = defaultdict(int)
        self._last_summary_date: str = ""

    def setup(self) -> None:
        """Initialisiert alle Komponenten und sendet Startnachricht."""
        logger.info("╔══════════════════════════════════════╗")
        logger.info("║    Bewerbungs-Tracker wird gestartet  ║")
        logger.info("╚══════════════════════════════════════╝")

        self.gmail.authenticate()
        self.notifier.send_startup_message()
        logger.info("Setup abgeschlossen ✓")

    def check_emails(self) -> None:
        """
        Haupt-Polling-Funktion – wird regelmäßig aufgerufen.
        Verarbeitet neue E-Mails und sendet Benachrichtigungen.
        """
        logger.info("──── Prüfe neue E-Mails … ────")

        try:
            processed = 0

            for email in self.gmail.fetch_new_emails():
                processed += 1
                self.daily_stats["total"] += 1

                subject = email["subject"]
                sender  = email["sender"]
                date    = email["date"]
                body    = email["body"]

                logger.info("E-Mail von: %s | Betreff: %s", sender[:50], subject[:60])

                # Klassifikation
                result = self.classifier.classify(subject, body)
                category = result.category

                logger.info(
                    "Kategorie: %-12s | Konfidenz: %.0f%% | Keywords: %s",
                    category.value,
                    result.confidence * 100,
                    ", ".join(result.matched_kws[:3]) or "–",
                )

                # Benachrichtigung nur bei relevanten Kategorien
                if category in (EmailCategory.INVITATION, EmailCategory.REJECTION):
                    self.notifier.send_email_alert(
                        result=result,
                        subject=subject,
                        sender=sender,
                        date=date,
                        body_preview=body,
                    )
                    self.daily_stats[category.value] += 1
                else:
                    self.daily_stats[EmailCategory.UNKNOWN.value] += 1

            if processed == 0:
                logger.info("Keine neuen E-Mails.")
            else:
                logger.info("%d E-Mail(s) verarbeitet.", processed)

        except Exception as e:
            logger.error("Fehler beim E-Mail-Check: %s", e, exc_info=DEBUG)
            self.notifier.send_error_alert(str(e))

        # Tagesübersicht um 20:00 Uhr senden
        self._maybe_send_daily_summary()

    def _maybe_send_daily_summary(self) -> None:
        """Sendet einmal täglich um 20:00 Uhr eine Zusammenfassung."""
        now = datetime.now()
        today_key = now.strftime("%Y-%m-%d")

        if now.hour == 20 and self._last_summary_date != today_key:
            self._last_summary_date = today_key
            self.notifier.send_summary(dict(self.daily_stats))
            self.daily_stats = defaultdict(int)  # Reset
            logger.info("Tagesübersicht gesendet.")

    def run(self) -> None:
        """Startet den Scheduling-Loop."""
        self.setup()

        # Sofort einen Check durchführen
        self.check_emails()

        # Dann regelmäßig prüfen
        schedule.every(CHECK_INTERVAL_SECONDS).seconds.do(self.check_emails)

        logger.info(
            "Monitoring aktiv – Intervall: alle %d Sekunden. "
            "Mit Ctrl+C beenden.",
            CHECK_INTERVAL_SECONDS,
        )

        while True:
            try:
                schedule.run_pending()
                time.sleep(5)
            except KeyboardInterrupt:
                logger.info("Bewerbungs-Tracker beendet.")
                break


# ── Einstiegspunkt ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    tracker = BewerbungsTracker()
    tracker.run()
