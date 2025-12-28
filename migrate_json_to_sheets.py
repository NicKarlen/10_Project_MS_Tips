"""
Migration script to transfer tips from Einheitung.json to Google Sheets
Run this once to populate your Google Sheet with existing data
"""

import json
import gspread
from google.oauth2.service_account import Credentials
import sys


def migrate_json_to_sheets(json_file: str, credentials_file: str, spreadsheet_name: str):
    """
    Migrate tips from JSON to Google Sheets

    Args:
        json_file: Path to Einheitung.json
        credentials_file: Path to Google service account JSON
        spreadsheet_name: Name of the Google Sheet
    """

    # Load JSON data
    print(f"📖 Lade Daten aus {json_file}...")
    with open(json_file, 'r', encoding='utf-8') as f:
        tips = json.load(f)

    print(f"✅ {len(tips)} Tips gefunden")

    # Connect to Google Sheets
    print(f"\n🔗 Verbinde mit Google Sheets...")
    SCOPES = [
        'https://www.googleapis.com/auth/spreadsheets',
        'https://www.googleapis.com/auth/drive'
    ]

    creds = Credentials.from_service_account_file(credentials_file, scopes=SCOPES)
    client = gspread.authorize(creds)

    # Open or create spreadsheet
    try:
        spreadsheet = client.open(spreadsheet_name)
        print(f"✅ Spreadsheet '{spreadsheet_name}' gefunden")
    except gspread.SpreadsheetNotFound:
        print(f"❌ Spreadsheet '{spreadsheet_name}' nicht gefunden!")
        print("Bitte erstelle das Sheet manuell und teile es mit der Service Account Email.")
        sys.exit(1)

    worksheet = spreadsheet.sheet1

    # Clear existing data (optional - comment out if you want to keep existing data)
    print("\n🧹 Lösche vorhandene Daten...")
    worksheet.clear()

    # Write headers
    print("📝 Schreibe Headers...")
    headers = ['id', 'tool', 'titel', 'level', 'problem', 'anleitung', 'review_rating', 'review_note']
    worksheet.append_row(headers)

    # Migrate each tip
    print("\n🚀 Migriere Tips...")
    for i, tip in enumerate(tips, 1):
        # Extract nested body fields
        body = tip.get('body', {})
        problem = body.get('problem', '')
        anleitung = body.get('anleitung', '')

        # Create row with flattened structure
        row = [
            tip.get('id', i),
            tip.get('tool', ''),
            tip.get('titel', ''),
            tip.get('level', 'Einsteiger'),  # Default to Einsteiger if not specified
            problem,
            anleitung,
            tip.get('review_rating', ''),
            tip.get('review_note', '')
        ]

        worksheet.append_row(row)
        print(f"  ✓ Tip {i}/{len(tips)}: {tip.get('titel', 'Ohne Titel')}")

    print(f"\n🎉 Migration abgeschlossen!")
    print(f"📊 {len(tips)} Tips erfolgreich nach Google Sheets übertragen")
    print(f"\n🔗 Öffne dein Sheet: {spreadsheet.url}")


if __name__ == "__main__":
    # Configuration
    JSON_FILE = "Einheitung.json"
    CREDENTIALS_FILE = "super_save/ms-tips-482416-7b8d088e766d.json"  # UPDATE THIS!
    SPREADSHEET_NAME = "MS Tips"

    print("=" * 60)
    print("  Migration: JSON → Google Sheets")
    print("=" * 60)

    # Check if user updated the credentials path
    if "path/to/your" in CREDENTIALS_FILE:
        print("\n❌ FEHLER: Bitte aktualisiere CREDENTIALS_FILE mit dem Pfad zu deiner JSON-Datei!")
        print("   Bearbeite migrate_json_to_sheets.py und setze CREDENTIALS_FILE")
        sys.exit(1)

    try:
        migrate_json_to_sheets(JSON_FILE, CREDENTIALS_FILE, SPREADSHEET_NAME)
    except FileNotFoundError as e:
        print(f"\n❌ FEHLER: Datei nicht gefunden: {e}")
        print("   Stelle sicher, dass sowohl Einheitung.json als auch die Credentials-Datei existieren.")
    except Exception as e:
        print(f"\n❌ FEHLER: {e}")
        import traceback
        traceback.print_exc()
