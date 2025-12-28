# Microsoft Tips & Tricks Manager

Eine Streamlit-Anwendung zur Verwaltung und Generierung von Microsoft Office Tipps und Tricks.

## Features

- 📚 **Tip-Bibliothek durchsuchen** - Alle Tips nach Tool und Level filtern
- ✏️ **Tips bearbeiten** - Direkt in der App Tips anpassen
- ✨ **Grok AI Verbesserung** - KI-gestützte Tip-Optimierung mit Vorher/Nachher-Vergleich
- 🤖 **Grok AI Generierung** - 1-3 neue Tip-Ideen auf Knopfdruck generieren (mit Duplikat-Vermeidung)
- ➕ **Neue Tips erstellen** - Manuell Tips hinzufügen
- ⭐ **Review-System** - Bewertung und Qualitätskontrolle
- ☁️ **Google Sheets Integration** - Persistente Datenspeicherung mit Versionierung

## Setup

### 1. Virtual Environment erstellen und aktivieren

```bash
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac
```

### 2. Dependencies installieren

```bash
pip install -r requirements.txt
```

### 3. Google Sheets einrichten (5 Minuten)

#### Schritt 1: Google Sheet erstellen
1. Gehe zu [Google Sheets](https://sheets.google.com)
2. Erstelle ein neues Sheet
3. Benenne es **"MS Tips Library"**
4. Lasse den Tab offen

#### Schritt 2: Service Account erstellen (einmalig, kostenlos!)
1. Gehe zu [Google Cloud Console](https://console.cloud.google.com/)
2. Klicke "Create Project" → Name: "MS Tips" → Create
3. Oben in der Suchleiste: "Google Sheets API" eingeben → Enable klicken
4. Oben in der Suchleiste: "Google Drive API" eingeben → Enable klicken
5. Navigation (linkes Menü): **IAM & Admin** → **Service Accounts**
6. Klicke **"Create Service Account"**
   - Name: `ms-tips-manager`
   - Create and Continue
   - Role: **Editor**
   - Continue → Done
7. Klicke auf den erstellten Service Account
8. Tab **"Keys"** → Add Key → Create new key → **JSON** → Create
9. JSON-Datei wird heruntergeladen (sichere sie gut!)

#### Schritt 3: Sheet mit Service Account teilen
1. Öffne die heruntergeladene JSON-Datei
2. Kopiere die **`client_email`** (sieht aus wie: `xyz@abc.iam.gserviceaccount.com`)
3. Gehe zurück zu deinem Google Sheet "MS Tips Library"
4. Klicke **Teilen** (Share) oben rechts
5. Füge die `client_email` ein
6. Wähle **Editor** Rechte
7. ✅ Fertig!

### 4. Streamlit Secrets konfigurieren

Erstelle `.streamlit/secrets.toml` mit folgendem Inhalt:

```toml
# Name deines Google Sheets
spreadsheet_name = "MS Tips Library"

# xAI API key for Grok tip improvement (optional)
# Get your key from: https://console.x.ai/
xai_api_key = "xai-YOUR_API_KEY_HERE"

[gcp_service_account]
type = "service_account"
project_id = "dein-project-id"
private_key_id = "..."
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "dein-service-account@....iam.gserviceaccount.com"
# ... weitere Felder aus der JSON-Datei
```

**Wichtig**:
1. Root-level Konfiguration (`spreadsheet_name`, `xai_api_key`) MUSS vor `[gcp_service_account]` stehen
2. Grok API Key ist optional - ohne ihn funktioniert alles außer der AI-Verbesserung
3. Kopiere alle Felder aus der heruntergeladenen Service Account JSON-Datei

**💡 Kosten?** Google Sheets API ist kostenlos. Grok API ist optional und wird nur bei Nutzung berechnet.

### 5. Daten migrieren (optional)

Falls du bereits Tips in `Einheitung.json` hast:

```python
# Erst CREDENTIALS_FILE in der Datei anpassen!
python migrate_json_to_sheets.py
```

### 6. App starten

```bash
streamlit run app.py
```

Die App öffnet sich automatisch im Browser unter `http://localhost:8501`

## Projekt-Struktur

```
.
├── app.py                      # Haupt-Streamlit App
├── utils/
│   ├── __init__.py
│   ├── sheets.py              # Google Sheets Integration
│   ├── grok_client.py         # Grok AI Client
│   └── tip_improver.py        # Tip-Verbesserungs-Logik
├── .streamlit/
│   ├── config.toml            # Streamlit Konfiguration
│   └── secrets.toml           # Credentials (nicht in Git!)
├── requirements.txt           # Python Dependencies
├── Einheitung.json           # Original Seed-Daten
├── CLAUDE.md                 # Projekt-Dokumentation für Claude
└── README.md                 # Diese Datei
```

## Deployment auf Streamlit Cloud

1. Pushe dein Repository zu GitHub
2. Gehe zu [Streamlit Cloud](https://share.streamlit.io/)
3. Verbinde dein GitHub Repository
4. Füge Secrets in den Streamlit Cloud Settings hinzu:
   - Kopiere Inhalt von `.streamlit/secrets.toml`
   - Füge ihn in den Secrets Editor ein

## Google Sheets Spalten-Schema

| Spalte | Typ | Beschreibung |
|--------|-----|--------------|
| id | number | Eindeutige ID |
| tool | string | Microsoft Tool (Teams, Outlook, etc.) |
| titel | string | Tip-Titel |
| level | string | Schwierigkeitsgrad (Einsteiger/Fortgeschritten/Experte) |
| problem | string | Problembeschreibung (1-2 Sätze) |
| anleitung | string | Schritt-für-Schritt Anleitung (max. 7 Sätze) |
| review_rating | string | Bewertung (1-5) |
| review_note | string | Review-Notizen |

## Verwendung

### Tips durchsuchen
- Nutze die Sidebar zum Filtern nach Tool und Level
- Suchfunktion für Titel und Inhalt
- Jeder Tip zeigt drei Aktions-Buttons: ✏️ Bearbeiten | ✨ Grok verbessern | 🗑️ Löschen

### Tips mit Grok AI verbessern
1. Klicke auf ✨ Button neben einem Tip
2. Optional: Gib spezifische Verbesserungswünsche ein
3. Warte auf Grok's Analyse (~5 Sekunden)
4. Prüfe Vorher/Nachher-Vergleich für Titel, Problem, Anleitung und Level
5. Klicke "✅ Änderungen übernehmen" oder "❌ Verwerfen"

### Neue Tip-Ideen mit Grok AI generieren
1. Wechsle zum Tab "✨ Ideen generieren"
2. Wähle Tool, Level (oder "Zufällig") und Anzahl (1-3)
3. Klicke "✨ Ideen generieren"
4. Prüfe die generierten Tip-Karten (Grok vermeidet automatisch Duplikate)
5. Klicke bei jedem Tip "✅ Übernehmen" oder "❌ Verwerfen"

### Neuen Tip manuell erstellen
1. Wechsle zum Tab "➕ Neuer Tip"
2. Fülle alle Felder aus (max. 7 Sätze gesamt)
3. Klicke "Tip speichern"

## Support

Bei Fragen oder Problemen siehe `CLAUDE.md` für detaillierte Projektdokumentation.

## Lizenz

Privates Projekt für interne Nutzung.
