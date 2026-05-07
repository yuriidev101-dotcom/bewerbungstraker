"""
core/classifier.py – Regelbasierte + optionale KI-Klassifikation von E-Mails
"""

import logging
import re
from dataclasses import dataclass
from enum import Enum

from config.settings import ALL_INVITE_KEYWORDS, ALL_REJECTION_KEYWORDS

logger = logging.getLogger(__name__)


class EmailCategory(Enum):
    INVITATION  = "einladung"
    REJECTION   = "absage"
    UNKNOWN     = "unbekannt"


@dataclass
class ClassificationResult:
    category:    EmailCategory
    confidence:  float          # 0.0 – 1.0
    matched_kws: list[str]      # Gefundene Schlüsselwörter
    reason:      str            # Kurze Begründung


class EmailClassifier:
    """
    Klassifiziert E-Mails in drei Kategorien:
        INVITATION  – Einladung zum Gespräch
        REJECTION   – Absage
        UNKNOWN     – Nicht bewerbungsrelevant
    """

    def classify(self, subject: str, body: str) -> ClassificationResult:
        """Hauptmethode: Gibt ein ClassificationResult zurück."""
        text = self._normalize(f"{subject} {body}")

        invite_hits    = self._find_keywords(text, ALL_INVITE_KEYWORDS)
        rejection_hits = self._find_keywords(text, ALL_REJECTION_KEYWORDS)

        inv_score = self._score(invite_hits)
        rej_score = self._score(rejection_hits)

        logger.debug("Einladungs-Score: %.2f | Absage-Score: %.2f", inv_score, rej_score)

        # ── Entscheidungslogik ───────────────────────────────────────────────
        if inv_score == 0 and rej_score == 0:
            return ClassificationResult(
                EmailCategory.UNKNOWN, 0.0, [], "Keine bewerbungsrelevanten Schlüsselwörter."
            )

        if inv_score > rej_score:
            conf = min(inv_score / 3.0, 1.0)
            return ClassificationResult(
                EmailCategory.INVITATION,
                conf,
                invite_hits,
                f"Einladungs-Indikatoren gefunden: {', '.join(invite_hits[:3])}",
            )
        elif rej_score > inv_score:
            conf = min(rej_score / 3.0, 1.0)
            return ClassificationResult(
                EmailCategory.REJECTION,
                conf,
                rejection_hits,
                f"Absage-Indikatoren gefunden: {', '.join(rejection_hits[:3])}",
            )
        else:
            # Gleichstand → UNKNOWN (zu mehrdeutig)
            return ClassificationResult(
                EmailCategory.UNKNOWN,
                0.3,
                invite_hits + rejection_hits,
                "Gemischte Signale – manuelle Prüfung empfohlen.",
            )

    # ── Hilfsfunktionen ───────────────────────────────────────────────────────

    @staticmethod
    def _normalize(text: str) -> str:
        """Lowercase + Whitespace normalisieren."""
        return re.sub(r"\s+", " ", text.lower()).strip()

    @staticmethod
    def _find_keywords(text: str, keywords: list[str]) -> list[str]:
        """Gibt alle im Text gefundenen Keywords zurück (Duplikate entfernt)."""
        found = []
        for kw in keywords:
            if kw.lower() in text:
                found.append(kw)
        return list(dict.fromkeys(found))  # Reihenfolge erhalten, Duplikate weg

    @staticmethod
    def _score(hits: list[str]) -> float:
        """
        Einfaches Scoring:
        - Jedes Keyword +1.0
        - Mehrwort-Keywords (z.B. "vorstellungsgespräch") +0.5 Bonus
        """
        score = 0.0
        for kw in hits:
            score += 1.0
            if " " in kw:
                score += 0.5
        return score
