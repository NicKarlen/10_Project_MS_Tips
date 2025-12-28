"""
Google Sheets integration for MS Tips Manager
Handles reading and writing tips data to/from Google Sheets
"""

import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
import streamlit as st
from typing import List, Dict, Optional


class SheetsManager:
    """Manages Google Sheets operations for tips data"""

    SCOPES = [
        'https://www.googleapis.com/auth/spreadsheets',
        'https://www.googleapis.com/auth/drive'
    ]

    def __init__(self):
        """Initialize the Sheets Manager"""
        self.client = None
        self.spreadsheet = None
        self.worksheet = None

    def connect(self, credentials_dict: dict, spreadsheet_name: str) -> bool:
        """
        Connect to Google Sheets using service account credentials

        Args:
            credentials_dict: Service account credentials dictionary
            spreadsheet_name: Name of the spreadsheet to open

        Returns:
            bool: True if connection successful
        """
        try:
            creds = Credentials.from_service_account_info(
                credentials_dict,
                scopes=self.SCOPES
            )
            self.client = gspread.authorize(creds)
            self.spreadsheet = self.client.open(spreadsheet_name)
            self.worksheet = self.spreadsheet.sheet1  # Use first sheet by default
            return True
        except Exception as e:
            st.error(f"Fehler bei der Verbindung zu Google Sheets: {str(e)}")
            return False

    def get_all_tips(self) -> pd.DataFrame:
        """
        Get all tips from the sheet

        Returns:
            DataFrame with all tips
        """
        if not self.worksheet:
            st.error("Nicht mit Google Sheets verbunden!")
            return pd.DataFrame()

        try:
            # Get all records as list of dictionaries
            records = self.worksheet.get_all_records()
            df = pd.DataFrame(records)
            return df
        except Exception as e:
            st.error(f"Fehler beim Laden der Tipps: {str(e)}")
            return pd.DataFrame()

    def add_tip(self, tip_data: Dict) -> bool:
        """
        Add a new tip to the sheet

        Args:
            tip_data: Dictionary containing tip fields

        Returns:
            bool: True if successful
        """
        if not self.worksheet:
            st.error("Nicht mit Google Sheets verbunden!")
            return False

        try:
            # Convert dict to row (maintain column order)
            row = [
                tip_data.get('id', ''),
                tip_data.get('tool', ''),
                tip_data.get('titel', ''),
                tip_data.get('level', ''),
                tip_data.get('problem', ''),
                tip_data.get('anleitung', ''),
                tip_data.get('review_rating', ''),
                tip_data.get('review_note', '')
            ]

            self.worksheet.append_row(row)
            return True
        except Exception as e:
            st.error(f"Fehler beim Hinzufügen des Tips: {str(e)}")
            return False

    def update_tip(self, tip_id: int, tip_data: Dict) -> bool:
        """
        Update an existing tip by ID

        Args:
            tip_id: ID of the tip to update
            tip_data: Dictionary containing tip fields

        Returns:
            bool: True if successful
        """
        if not self.worksheet:
            st.error("Nicht mit Google Sheets verbunden!")
            return False

        try:
            # Find the row with this ID
            all_values = self.worksheet.get_all_values()
            row_index = None

            for i, row in enumerate(all_values):
                if i == 0:  # Skip header
                    continue
                if row and str(row[0]) == str(tip_id):
                    row_index = i + 1  # 1-indexed for sheets
                    break

            if row_index is None:
                st.error(f"Tip mit ID {tip_id} nicht gefunden!")
                return False

            # Update the row
            row = [
                tip_data.get('id', ''),
                tip_data.get('tool', ''),
                tip_data.get('titel', ''),
                tip_data.get('level', ''),
                tip_data.get('problem', ''),
                tip_data.get('anleitung', ''),
                tip_data.get('review_rating', ''),
                tip_data.get('review_note', '')
            ]

            self.worksheet.update(f'A{row_index}:H{row_index}', [row])
            return True
        except Exception as e:
            st.error(f"Fehler beim Aktualisieren des Tips: {str(e)}")
            return False

    def delete_tip(self, tip_id: int) -> bool:
        """
        Delete a tip from the sheet by ID

        Args:
            tip_id: ID of the tip to delete

        Returns:
            bool: True if successful
        """
        if not self.worksheet:
            st.error("Nicht mit Google Sheets verbunden!")
            return False

        try:
            # Find the row with this ID
            all_values = self.worksheet.get_all_values()
            row_index = None

            for i, row in enumerate(all_values):
                if i == 0:  # Skip header
                    continue
                if row and str(row[0]) == str(tip_id):
                    row_index = i + 1  # 1-indexed for sheets
                    break

            if row_index is None:
                st.error(f"Tip mit ID {tip_id} nicht gefunden!")
                return False

            self.worksheet.delete_rows(row_index)
            return True
        except Exception as e:
            st.error(f"Fehler beim Löschen des Tips: {str(e)}")
            return False

    def get_next_id(self) -> int:
        """
        Get the next available ID for a new tip

        Returns:
            int: Next ID number
        """
        if not self.worksheet:
            return 1

        try:
            records = self.worksheet.get_all_records()
            if not records:
                return 1

            # Get maximum ID and add 1
            ids = [int(record.get('id', 0)) for record in records if record.get('id')]
            return max(ids) + 1 if ids else 1
        except Exception as e:
            st.error(f"Fehler beim Ermitteln der nächsten ID: {str(e)}")
            return 1

    def initialize_sheet(self) -> bool:
        """
        Initialize the sheet with headers if empty

        Returns:
            bool: True if successful
        """
        if not self.worksheet:
            st.error("Nicht mit Google Sheets verbunden!")
            return False

        try:
            # Check if sheet is empty
            if self.worksheet.row_count == 0 or not self.worksheet.get_all_values():
                headers = ['id', 'tool', 'titel', 'level', 'problem',
                          'anleitung', 'review_rating', 'review_note']
                self.worksheet.append_row(headers)
                return True
            return True
        except Exception as e:
            st.error(f"Fehler beim Initialisieren des Sheets: {str(e)}")
            return False


@st.cache_resource
def get_sheets_manager():
    """
    Get or create a cached SheetsManager instance

    Returns:
        SheetsManager instance
    """
    return SheetsManager()
