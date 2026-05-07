# 🤖 Bewerbungs-Tracker – Setup-Anleitung

## Übersicht

```
bewerbungs_bot/
├── main.py                  # Hauptprogramm
├── requirements.txt         # Python-Abhängigkeiten
├── .env.example             # Konfigurationsvorlage
├── config/
│   └── settings.py          # Einstellungen & Schlüsselwörter
└── core/
    ├── gmail_client.py      # Gmail API (OAuth 2.0)
    ├── classifier.py        # E-Mail-Klassifikation
    └── telegram_notifier.py # Telegram-Benachrichtigungen
```

---

## Schritt 1 – Telegram Bot erstellen

1. Öffne Telegram und suche nach **@BotFather**
2. Sende `/newbot` und folge den Anweisungen
3. Kopiere das **Bot Token** (Format: `123456:ABC-DEF1234...`)
4. Starte deinen neuen Bot und schreibe ihm eine Nachricht
5. Öffne `https://api.telegram.org/bot<TOKEN>/getUpdates`
6. Kopiere deine **Chat ID** aus dem JSON (`"chat":{"id": XXXXX}`)

---

## Schritt 2 – Google Cloud & Gmail API

1. Gehe zu [Google Cloud Console](https://console.cloud.google.com/)
2. Erstelle ein neues Projekt (z. B. „Bewerbungs-Tracker")
3. **APIs & Dienste → Bibliothek** → „Gmail API" aktivieren
4. **APIs & Dienste → Anmeldedaten → Anmeldedaten erstellen**
   - Typ: **OAuth 2.0-Client-ID**
   - Anwendungstyp: **Desktop-Anwendung**
5. Heruntergeladene JSON-Datei als `credentials.json` speichern

---

## Schritt 3 – Python-Umgebung einrichten

```bash
# Virtuelle Umgebung erstellen
python -m venv venv

# Aktivieren (Linux/Mac)
source venv/bin/activate

# Aktivieren (Windows)
venv\Scripts\activate

# Abhängigkeiten installieren
pip install -r requirements.txt
```

---

## Schritt 4 – Konfiguration

```bash
# .env Datei aus Vorlage erstellen
cp .env.example .env
```

Die `.env` Datei ausfüllen:

```env
TELEGRAM_BOT_TOKEN=123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11
TELEGRAM_CHAT_ID=987654321
CHECK_INTERVAL_SECONDS=120
MAX_EMAILS_PER_RUN=20
```

---

## Schritt 5 – Ersten Start & OAuth-Autorisierung

```bash
python main.py
```

Beim **ersten Start** öffnet sich ein Browser-Fenster:
1. Google-Konto auswählen
2. „Bewerbungs-Tracker" Zugriff auf Gmail erlauben
3. Browser schließen – der Bot läuft jetzt!

Das Token wird als `token.json` gespeichert → kein Browser-Login mehr nötig.

---

## Als Dienst einrichten (Linux – systemd)

```bash
sudo nano /etc/systemd/system/bewerbungs-tracker.service
```

```ini
[Unit]
Description=Bewerbungs-Tracker Bot
After=network.target

[Service]
Type=simple
User=dein_benutzername
WorkingDirectory=/pfad/zum/bewerbungs_bot
Environment=PATH=/pfad/zum/bewerbungs_bot/venv/bin
ExecStart=/pfad/zum/bewerbungs_bot/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable bewerbungs-tracker
sudo systemctl start bewerbungs-tracker
sudo systemctl status bewerbungs-tracker
```

---

## Telegram-Nachrichten Beispiele

### Einladung erkannt:
```
🎉 EINLADUNG ZUM GESPRÄCH

👤 Von: Müller GmbH HR
📌 Betreff: Einladung zum Vorstellungsgespräch – Softwareentwickler
🕐 Datum: Mon, 06 May 2026 09:14:00 +0200

📊 Konfidenz: ████████░░ 80%
🔑 Schlüsselwörter: `interview`, `vorstellungsgespräch`, `terminvorschlag`

📝 Vorschau:
Sehr geehrte(r) ..., wir freuen uns, Sie zu einem ...
```

### Absage erkannt:
```
❌ ABSAGE ERHALTEN

👤 Von: Beispiel AG Recruiting
📌 Betreff: Ihre Bewerbung als Backend-Entwickler
🕐 Datum: Mon, 06 May 2026 14:30:00 +0200

📊 Konfidenz: ██████░░░░ 60%
🔑 Schlüsselwörter: `leider nicht`, `anderweitig besetzt`
```

---

## Fehlerbehebung

| Problem | Lösung |
|--------|--------|
| `credentials.json nicht gefunden` | JSON aus Google Cloud Console herunterladen |
| `TELEGRAM_BOT_TOKEN fehlt` | `.env` Datei prüfen |
| Bot sendet keine Nachrichten | Chat ID prüfen – `/start` an Bot senden |
| Token abgelaufen | `token.json` löschen und neu starten |
| Zu viele false positives | Keywords in `config/settings.py` anpassen |

---

## Schlüsselwörter anpassen

In `config/settings.py` können eigene Keywords hinzugefügt werden:

```python
INVITE_KEYWORDS_DE = [
    "einladung",
    "vorstellungsgespräch",
    "ihre_firma_spezifisch",   # ← eigene Keywords
    ...
]
```
