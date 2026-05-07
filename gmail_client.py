"""
core/gmail_client.py – Gmail API Authentifizierung & E-Mail-Abruf
"""

import base64
import logging
import os
from email import message_from_bytes
from typing import Generator

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config.settings import (
    GMAIL_SCOPES,
    GMAIL_SEARCH_QUERY,
    GOOGLE_CREDENTIALS_FILE,
    GOOGLE_TOKEN_FILE,
    MAX_EMAILS_PER_RUN,
    DEBUG,
)

logger = logging.getLogger(__name__)


class GmailClient:
    """Kapselt die gesamte Gmail API Kommunikation."""

    def __init__(self) -> None:
        self._service = None
        self._seen_ids: set[str] = set()  # Verhindert Doppel-Benachrichtigungen

    # ── Authentifizierung ─────────────────────────────────────────────────────

    def authenticate(self) -> None:
        """
        OAuth 2.0 Flow:
        1. Vorhandenes token.json laden und ggf. erneuern.
        2. Wenn kein Token → Browser-Flow starten (einmalig).
        """
        creds: Credentials | None = None

        if os.path.exists(GOOGLE_TOKEN_FILE):
            creds = Credentials.from_authorized_user_file(GOOGLE_TOKEN_FILE, GMAIL_SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                logger.info("Token abgelaufen – wird erneuert …")
                creds.refresh(Request())
            else:
                if not os.path.exists(GOOGLE_CREDENTIALS_FILE):
                    raise FileNotFoundError(
                        f"'{GOOGLE_CREDENTIALS_FILE}' nicht gefunden.\n"
                        "Lade die OAuth-2.0-Clientdaten aus der Google Cloud Console herunter."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(
                    GOOGLE_CREDENTIALS_FILE, GMAIL_SCOPES
                )
                creds = flow.run_local_server(port=0)
                logger.info("Authentifizierung erfolgreich – Token gespeichert.")

            with open(GOOGLE_TOKEN_FILE, "w") as token_file:
                token_file.write(creds.to_json())

        self._service = build("gmail", "v1", credentials=creds)
        logger.info("Gmail API verbunden ✓")

    # ── E-Mail-Abruf ──────────────────────────────────────────────────────────

    def fetch_new_emails(self) -> Generator[dict, None, None]:
        """
        Liefert neue (noch nicht gesehene) E-Mails als strukturierte Dicts.

        Yields:
            {
                "id":      str,
                "subject": str,
                "sender":  str,
                "body":    str,   # Nur Text, kein HTML
                "date":    str,
            }
        """
        if not self._service:
            raise RuntimeError("Nicht authentifiziert – bitte authenticate() aufrufen.")

        try:
            result = (
                self._service.users()
                .messages()
                .list(userId="me", q=GMAIL_SEARCH_QUERY, maxResults=MAX_EMAILS_PER_RUN)
                .execute()
            )
        except HttpError as e:
            logger.error("Gmail API Fehler beim Auflisten: %s", e)
            return

        messages = result.get("messages", [])
        logger.debug("%d Nachrichten gefunden.", len(messages))

        for msg_ref in messages:
            msg_id = msg_ref["id"]
            if msg_id in self._seen_ids:
                continue

            try:
                raw_msg = (
                    self._service.users()
                    .messages()
                    .get(userId="me", id=msg_id, format="raw")
                    .execute()
                )
            except HttpError as e:
                logger.warning("Nachricht %s konnte nicht geladen werden: %s", msg_id, e)
                continue

            self._seen_ids.add(msg_id)
            parsed = self._parse_raw_message(raw_msg["raw"])
            parsed["id"] = msg_id
            yield parsed

    # ── Interne Hilfsfunktionen ───────────────────────────────────────────────

    @staticmethod
    def _parse_raw_message(raw_b64: str) -> dict:
        """Dekodiert Base64url → RFC 2822 E-Mail → strukturiertes Dict."""
        raw_bytes = base64.urlsafe_b64decode(raw_b64 + "==")
        msg = message_from_bytes(raw_bytes)

        subject = msg.get("Subject", "(kein Betreff)")
        sender  = msg.get("From", "(unbekannt)")
        date    = msg.get("Date", "")
        body    = GmailClient._extract_text_body(msg)

        return {"subject": subject, "sender": sender, "date": date, "body": body}

    @staticmethod
    def _extract_text_body(msg) -> str:
        """Extrahiert lesbaren Textkörper (plain text bevorzugt)."""
        body_parts: list[str] = []

        if msg.is_multipart():
            for part in msg.walk():
                ctype = part.get_content_type()
                disposition = str(part.get("Content-Disposition", ""))
                if ctype == "text/plain" and "attachment" not in disposition:
                    charset = part.get_content_charset() or "utf-8"
                    try:
                        body_parts.append(part.get_payload(decode=True).decode(charset, errors="replace"))
                    except Exception:
                        pass
        else:
            charset = msg.get_content_charset() or "utf-8"
            try:
                body_parts.append(msg.get_payload(decode=True).decode(charset, errors="replace"))
            except Exception:
                pass

        return "\n".join(body_parts)[:3000]  # Max 3000 Zeichen für Klassifikation
