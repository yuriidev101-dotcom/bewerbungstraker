"""
config/settings.py – Zentrale Konfiguration & Schlüsselwörter
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ── Telegram ──────────────────────────────────────────────────────────────────
TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID: str   = os.getenv("TELEGRAM_CHAT_ID", "")

# ── Gmail OAuth ───────────────────────────────────────────────────────────────
GOOGLE_CREDENTIALS_FILE: str = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
GOOGLE_TOKEN_FILE: str       = os.getenv("GOOGLE_TOKEN_FILE", "token.json")
GMAIL_SCOPES: list[str]      = ["https://www.googleapis.com/auth/gmail.readonly"]

# ── Laufzeit ──────────────────────────────────────────────────────────────────
CHECK_INTERVAL_SECONDS: int = int(os.getenv("CHECK_INTERVAL_SECONDS", "120"))
MAX_EMAILS_PER_RUN: int     = int(os.getenv("MAX_EMAILS_PER_RUN", "20"))
DEBUG: bool                 = os.getenv("DEBUG", "false").lower() == "true"

# ── Klassifikations-Schlüsselwörter ──────────────────────────────────────────
INVITE_KEYWORDS_DE = [
    "einladung", "einladen", "vorstellungsgespräch", "interview",
    "gespräch", "kennenlernen", "terminvorschlag", "termin vereinbaren",
    "zum gespräch", "zu einem gespräch", "möchten sie kennenlernen",
    "telefoninterview", "videointerview", "probearbeit", "probetag",
]

INVITE_KEYWORDS_EN = [
    "interview", "invite", "invitation", "schedule a call",
    "would like to meet", "next steps", "phone screen",
    "video call", "meet with", "arrange a meeting", "hiring manager",
]

REJECTION_KEYWORDS_DE = [
    "absage", "abgelehnt", "leider nicht", "nicht berücksichtigen",
    "nicht weiterverfolgen", "anderweitig besetzt", "kein passendes profil",
    "nicht in die engere auswahl", "bedauern", "leider müssen wir",
    "haben uns für einen anderen kandidaten", "wünschen ihnen alles gute",
]

REJECTION_KEYWORDS_EN = [
    "unfortunately", "not moving forward", "not selected",
    "decided to pursue other candidates", "position has been filled",
    "not a fit", "after careful consideration", "regret to inform",
    "we will not be", "not be proceeding", "wish you all the best",
]

# Alle Keywords kombiniert (für schnelle Vorfilterung)
ALL_INVITE_KEYWORDS    = INVITE_KEYWORDS_DE + INVITE_KEYWORDS_EN
ALL_REJECTION_KEYWORDS = REJECTION_KEYWORDS_DE + REJECTION_KEYWORDS_EN

# Gmail-Suchfilter – schließt Newsletter & Eigennachrichten aus
GMAIL_SEARCH_QUERY = (
    "in:inbox "
    "newer_than:1d "
    "-from:me "
    "-label:newsletter "
    "-label:promotions "
    "-label:social"
)
