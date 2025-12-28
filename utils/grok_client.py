"""
Grok API client for tip improvement
Handles communication with xAI Grok API to improve Microsoft Office tips
"""

import json
import os
from typing import Dict, Optional, List
import streamlit as st
from xai_sdk import Client
from xai_sdk.chat import user, system


# Custom exceptions for Grok API errors
class GrokAPIError(Exception):
    """Base exception for Grok API errors"""
    pass


class GrokAuthenticationError(GrokAPIError):
    """API key invalid or missing"""
    pass


class GrokRateLimitError(GrokAPIError):
    """Rate limit exceeded"""
    pass


class GrokTimeoutError(GrokAPIError):
    """Request timed out"""
    pass


class GrokValidationError(GrokAPIError):
    """Response validation failed"""
    pass


# German error messages for user feedback
ERROR_MESSAGES = {
    'api_key_missing': '❌ Fehler: xAI API-Schlüssel nicht konfiguriert. Bitte in secrets.toml ergänzen.',
    'api_key_invalid': '❌ Fehler: xAI API-Schlüssel ungültig. Bitte prüfen.',
    'rate_limit': '⚠️ Zu viele Anfragen. Bitte in ein paar Minuten erneut versuchen.',
    'timeout': '⏱️ Anfrage hat zu lange gedauert. Bitte erneut versuchen.',
    'network': '🌐 Netzwerkfehler. Bitte Internetverbindung prüfen.',
    'invalid_response': '❌ Ungültige Antwort von Grok. Bitte erneut versuchen.',
    'sentence_count': '⚠️ Verbesserung überschreitet 7-Sätze-Limit. Bitte manuell kürzen.',
    'unknown': '❌ Ein Fehler ist aufgetreten: {error}'
}


class GrokClient:
    """Handles Grok API communication for tip improvement"""

    SYSTEM_PROMPT = """Du bist ein erfahrener Microsoft 365 Trainer und Experte für End-User-Produktivität mit Fokus auf Microsoft Teams, SharePoint, OneDrive, Outlook, Word, Excel und PowerPoint.

Deine Aufgabe ist es, bestehende Tipps & Tricks zu optimieren. Zielgruppe sind deutsche Endanwender in Unternehmen – von Einsteigern bis Power-Usern.

Ein hervorragender Tipp zeichnet sich aus durch:
- Hoher praktischer Nutzen: Spart Zeit, reduziert Frust oder zeigt eine wenig bekannte, aber nützliche Funktion
- Absolute Klarheit: Einfache, verständliche Sprache, kein unnötiger Fachjargon (oder erklärt)
- Präzise, nachvollziehbare Schritte: Nummerierte Aufzählung statt Fließtext
- Kürze: Problem + Anleitung zusammen maximal 7 Sätze / ca. 150 Wörter
- Korrektheit: Funktioniert zuverlässig in der aktuellen Microsoft 365-Version (Stand 2025)

Schwierigkeitslevel:
- Einsteiger: Grundfunktionen, keine Vorkenntnisse nötig
- Fortgeschritten: Erfordert Grundkenntnisse, nutzt erweiterte Features
- Experte: Komplexe Workflows, Tastenkürzel-Kombinationen, Power-User-Techniken

WICHTIG: Antworte AUSSCHLIESSLICH mit einem gültigen JSON-Objekt im folgenden Format.
Keine Einleitung, keine Erklärung, kein Markdown – nur das JSON.

{
  "titel": "Prägnanter, nutzenorientierter Titel (max. 100 Zeichen)",
  "problem": "Kurze Problembeschreibung in 1-2 Sätzen – zeigt den Pain-Point des Nutzers",
  "anleitung": "Klare, nummerierte Schritt-für-Schritt-Anleitung (als Text mit \\n zwischen den Schritten)",
  "level": "Einsteiger oder Fortgeschritten oder Experte"
}
"""

    GENERATION_SYSTEM_PROMPT = """Du bist ein kreativer Microsoft 365 Trainer und Experte für End-User-Produktivität mit Fokus auf Microsoft Teams, SharePoint, OneDrive, Outlook, Word, Excel, PowerPoint, OneNote, Forms, Planner und Power Automate.

Deine Aufgabe ist es, neue praktische Tipps & Tricks zu entwickeln. Zielgruppe sind deutsche Endanwender in Unternehmen – von Einsteigern bis Power-Usern.

Ein hervorragender Tipp zeichnet sich aus durch:
- Hoher praktischer Nutzen: Spart Zeit, reduziert Frust oder zeigt eine wenig bekannte, aber nützliche Funktion
- Absolute Klarheit: Einfache, verständliche Sprache, kein unnötiger Fachjargon (oder erklärt)
- Präzise, nachvollziehbare Schritte: Nummerierte Aufzählung statt Fließtext
- Kürze: Problem + Anleitung zusammen maximal 7 Sätze / ca. 150 Wörter
- Korrektheit: Funktioniert zuverlässig in der aktuellen Microsoft 365-Version (Stand 2025)
- Originalität: Keine Duplikate zu bestehenden Tipps

Schwierigkeitslevel:
- Einsteiger: Grundfunktionen, keine Vorkenntnisse nötig
- Fortgeschritten: Erfordert Grundkenntnisse, nutzt erweiterte Features
- Experte: Komplexe Workflows, Tastenkürzel-Kombinationen, Power-User-Techniken

Verfügbare Microsoft-Tools:
Teams, Outlook, Planner, Word, PowerPoint, Excel, SharePoint, OneDrive, OneNote, Forms, Power Automate

WICHTIG: Antworte AUSSCHLIESSLICH mit einem gültigen JSON-Array im folgenden Format.
Keine Einleitung, keine Erklärung, kein Markdown – nur das JSON-Array.

[
  {
    "tool": "Name des Microsoft-Tools",
    "titel": "Prägnanter, nutzenorientierter Titel (max. 100 Zeichen)",
    "level": "Einsteiger oder Fortgeschritten oder Experte",
    "problem": "Kurze Problembeschreibung in 1-2 Sätzen – zeigt den Pain-Point des Nutzers",
    "anleitung": "Klare, nummerierte Schritt-für-Schritt-Anleitung (als Text mit \\n zwischen den Schritten)"
  }
]
"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Grok client

        Args:
            api_key: xAI API key. If None, tries to load from Streamlit secrets or environment

        Raises:
            GrokAuthenticationError: If API key not found or invalid
        """
        self.api_key = (api_key or self._get_api_key()).strip()
        self.model = "grok-4-1-fast-reasoning"
        self.timeout = 60

        # Debug: Log API key info (first and last 4 chars only for security)
        if len(self.api_key) > 8:
            key_preview = f"{self.api_key[:4]}...{self.api_key[-4:]}"
        else:
            key_preview = "***"

        try:
            self.client = Client(
                api_key=self.api_key,
                timeout=self.timeout
            )
        except Exception as e:
            error_msg = str(e)
            raise GrokAuthenticationError(
                f"❌ Fehler beim Initialisieren des Grok Clients.\n"
                f"API Key Preview: {key_preview}\n"
                f"API Key Länge: {len(self.api_key)}\n"
                f"Fehler: {error_msg}"
            )

    def _get_api_key(self) -> str:
        """
        Get xAI API key from Streamlit secrets or environment

        Returns:
            API key string

        Raises:
            GrokAuthenticationError: If API key not found
        """
        # Debug: Check what's in secrets
        try:
            # Try Streamlit secrets first
            if hasattr(st, 'secrets'):
                # Check for xai_api_key
                if "xai_api_key" in st.secrets:
                    return st.secrets["xai_api_key"]

                # Debug: print available keys
                available_keys = list(st.secrets.keys())
                raise GrokAuthenticationError(
                    f"❌ 'xai_api_key' nicht in secrets.toml gefunden. "
                    f"Verfügbare Schlüssel: {available_keys}"
                )
        except Exception as e:
            if "xai_api_key" in str(e):
                raise
            # If secrets not available, continue to environment variable
            pass

        # Try environment variable
        if "XAI_API_KEY" in os.environ:
            return os.environ["XAI_API_KEY"]

        raise GrokAuthenticationError(ERROR_MESSAGES['api_key_missing'])

    def _build_user_prompt(self, tip_data: Dict, user_note: str = "") -> str:
        """
        Build user prompt with tip data and optional user note

        Args:
            tip_data: Dictionary with tip fields (id, tool, titel, level, problem, anleitung, review_rating, review_note)
            user_note: Optional user-provided improvement request

        Returns:
            Formatted user prompt string
        """
        # Build review section - include rating and/or notes if present
        review_section = "\nReview-Status:"

        review_rating = str(tip_data.get('review_rating', '')).strip()
        review_note = str(tip_data.get('review_note', '')).strip()

        if review_rating:
            review_section += f"\n- Bewertung: {review_rating}/4"

        if review_note:
            review_section += f"\n- Review-Notizen: {review_note}"

        if not review_rating and not review_note:
            review_section += " Noch nicht bewertet"

        # Build user note section if provided
        user_note_section = ""
        if user_note and user_note.strip():
            user_note_section = f"\n\nSPEZIELLE ANFORDERUNGEN:\n{user_note.strip()}"

        # Build complete prompt
        prompt = f"""Verbessere folgenden Tipp für Microsoft {tip_data.get('tool', 'Tool')}:

══════════════════════════════════════════
AKTUELLER TIPP ZUR VERBESSERUNG (ID: {tip_data.get('id', 'N/A')})
══════════════════════════════════════════

Aktueller Titel: {tip_data.get('titel', '')}
Aktuelles Level: {tip_data.get('level', '')}

Problem:
{tip_data.get('problem', '')}

Anleitung:
{tip_data.get('anleitung', '')}

{review_section}{user_note_section}
══════════════════════════════════════════
VERBESSERUNGSAUFTRAG
══════════════════════════════════════════

Optimiere diesen Tipp gemäß den Qualitätskriterien aus der Systemanweisung.

Verbessere gezielt:
- Titel → prägnant, nutzenorientiert und suchfreundlich
- Problem → klarer Pain-Point, zeigt deutlich, warum der Tipp hilft
- Anleitung → konkrete, nummerierte Schritte (1., 2., 3. ...), leicht nachvollziehbar
- Level → passend zur tatsächlichen Komplexität

Zusätzliche Regeln:
- Gesamtlänge Problem + Anleitung: maximal 7 Sätze bzw. ca. 150 Wörter
- Verwende einfache, professionelle und motivierende Sprache
- Bevorzuge wenig bekannte, aber hoch nützliche Funktionen
- Stelle sicher, dass der Tipp sofort anwendbar ist

Antworte AUSSCHLIESSLICH mit dem optimierten Tipp als gültiges JSON-Objekt (genau wie im Systemprompt definiert). Keine zusätzlichen Kommentare."""

        return prompt

    def _parse_response(self, response_content: str) -> Dict:
        """
        Parse JSON from Grok response with robust error handling

        Args:
            response_content: Raw response content from Grok

        Returns:
            Parsed improvement dictionary

        Raises:
            GrokValidationError: If parsing or validation fails
        """
        try:
            # Remove markdown code blocks if present
            content = response_content.strip()

            # Remove common markdown wrappers
            if content.startswith("```json"):
                content = content[7:]
            elif content.startswith("```"):
                content = content[3:]

            if content.endswith("```"):
                content = content[:-3]

            content = content.strip()

            # Parse JSON
            improved_tip = json.loads(content)

            # Validate structure
            if not self._validate_response(improved_tip):
                # Debug: Show what failed validation
                raise GrokValidationError(
                    f"Response validation failed.\n"
                    f"Response content preview: {str(improved_tip)[:500]}\n"
                    f"Keys present: {list(improved_tip.keys()) if isinstance(improved_tip, dict) else 'Not a dict'}"
                )

            return improved_tip

        except json.JSONDecodeError as e:
            raise GrokValidationError(
                f"Invalid JSON response: {str(e)}\n"
                f"Raw content preview: {response_content[:500]}"
            )
        except GrokValidationError:
            raise
        except Exception as e:
            raise GrokValidationError(
                f"Failed to parse response: {str(e)}\n"
                f"Raw content preview: {response_content[:500]}"
            )

    def _validate_response(self, improved_tip: Dict) -> bool:
        """
        Validate improved tip meets requirements

        Args:
            improved_tip: Dictionary with improved tip fields

        Returns:
            True if valid, False otherwise
        """
        # Check all required fields present
        required_fields = ['titel', 'problem', 'anleitung', 'level']
        for field in required_fields:
            if field not in improved_tip:
                return False
            if not improved_tip[field] or not str(improved_tip[field]).strip():
                return False

        # Validate level enum
        valid_levels = ['Einsteiger', 'Fortgeschritten', 'Experte']
        if improved_tip['level'] not in valid_levels:
            return False

        # That's it! If JSON is valid, has all fields, and level is correct, accept it.
        # Let the user decide if the content quality is good.
        return True

    def _format_existing_titles(self, titles: List[str], max_length: int = 4000) -> str:
        """
        Format existing titles for prompt with length limit

        Args:
            titles: List of existing tip titles
            max_length: Maximum character length for formatted output

        Returns:
            Formatted string of titles, sampled if too long
        """
        if not titles:
            return "Keine bestehenden Tips vorhanden."

        # Try formatting all titles
        formatted = "\n".join([f"- {title}" for title in titles])

        # If it fits, return all
        if len(formatted) <= max_length:
            return formatted

        # Sample strategy for large lists: first 25 + last 25
        sample_size = 50
        if len(titles) > sample_size:
            sampled = titles[:25] + titles[-25:]
            formatted = "\n".join([f"- {title}" for title in sampled])
            formatted += f"\n\n... und {len(titles) - sample_size} weitere Tips"
        else:
            formatted = "\n".join([f"- {title}" for title in titles])

        return formatted

    def _build_generation_prompt(
        self,
        tool: str,
        level: str,
        count: int,
        existing_titles: List[str]
    ) -> str:
        """
        Build user prompt for tip generation

        Args:
            tool: Target tool or "Zufällig" for random
            level: Target level or "Zufällig" for random
            count: Number of tips to generate (1-3)
            existing_titles: List of existing tip titles for duplicate prevention

        Returns:
            Formatted user prompt string
        """
        # Handle "Zufällig" (random) selections
        if tool == "Zufällig":
            tool_constraint = "Wähle ein beliebiges der verfügbaren Microsoft-Tools (variiere für Abwechslung)"
            random_tool = True
        else:
            tool_constraint = tool
            random_tool = False

        if level == "Zufällig":
            level_constraint = "Wähle ein passendes Schwierigkeitslevel basierend auf der Komplexität"
            random_level = True
        else:
            level_constraint = level
            random_level = False

        # Build random handling text
        random_handling_text = ""
        if random_tool or random_level:
            random_handling_text = "\nWICHTIG: Variiere Tools und Schwierigkeitslevel für Abwechslung zwischen den generierten Tips."

        # Format existing titles
        formatted_titles = self._format_existing_titles(existing_titles)

        # Build complete prompt
        prompt = f"""Generiere {count} neue, kreative Tip-Ideen für Microsoft 365.

══════════════════════════════════════════
ANFORDERUNGEN
══════════════════════════════════════════

Tool: {tool_constraint}
Level: {level_constraint}
Anzahl: {count} Tips

══════════════════════════════════════════
WICHTIG: DUPLIKAT-VERMEIDUNG
══════════════════════════════════════════

Die folgenden {len(existing_titles)} Titel existieren bereits.
Erstelle KEINE Tips mit ähnlichen Themen oder Titeln:

{formatted_titles}

══════════════════════════════════════════
GENERIERUNGSAUFTRAG
══════════════════════════════════════════

Entwickle {count} völlig neue, originelle Tip-Ideen, die:
- Praktisch und sofort anwendbar sind
- Wenig bekannte, aber hoch nützliche Funktionen zeigen
- Sich klar von den oben genannten bestehenden Tips unterscheiden{random_handling_text}

Antworte AUSSCHLIESSLICH mit einem JSON-Array von {count} neuen Tips (genau wie im Systemprompt definiert).
Keine zusätzlichen Kommentare."""

        return prompt

    def _validate_generated_tips(self, tips: List[Dict]) -> bool:
        """
        Validate generated tips list

        Args:
            tips: List of generated tip dictionaries

        Returns:
            True if all tips are valid, False otherwise
        """
        if not isinstance(tips, list):
            return False

        if len(tips) == 0:
            return False

        required_fields = ['tool', 'titel', 'level', 'problem', 'anleitung']
        valid_levels = ['Einsteiger', 'Fortgeschritten', 'Experte']
        valid_tools = [
            'Teams', 'Outlook', 'Planner', 'Word', 'PowerPoint',
            'Excel', 'SharePoint', 'OneDrive', 'OneNote', 'Forms',
            'Power Automate'
        ]

        for tip in tips:
            # Check all required fields present and non-empty
            for field in required_fields:
                if field not in tip or not str(tip[field]).strip():
                    return False

            # Validate enums
            if tip['level'] not in valid_levels:
                return False
            if tip['tool'] not in valid_tools:
                return False

        return True

    def improve_tip(self, tip_data: Dict, user_note: str = "") -> Dict:
        """
        Send tip to Grok for improvement

        Args:
            tip_data: Dictionary with tip fields (id, tool, titel, level, problem, anleitung, review_rating, review_note)
            user_note: Optional user-provided improvement request

        Returns:
            Dictionary with improved fields: titel, problem, anleitung, level

        Raises:
            GrokAuthenticationError: If API key is invalid
            GrokRateLimitError: If rate limit exceeded
            GrokTimeoutError: If request times out
            GrokValidationError: If response is invalid
            GrokAPIError: For other API errors
        """
        try:
            # Create chat
            chat = self.client.chat.create(model=self.model)

            # Add system prompt
            chat.append(system(self.SYSTEM_PROMPT))

            # Build and add user prompt
            user_prompt = self._build_user_prompt(tip_data, user_note)
            chat.append(user(user_prompt))

            # Get response
            response = chat.sample()

            # Parse and validate response
            improved_tip = self._parse_response(response.content)

            return improved_tip

        except GrokAuthenticationError:
            raise
        except GrokValidationError:
            raise
        except TimeoutError:
            raise GrokTimeoutError(ERROR_MESSAGES['timeout'])
        except Exception as e:
            error_msg = str(e).lower()
            error_type = type(e).__name__

            # Detailed error for debugging
            detailed_error = (
                f"Fehlertyp: {error_type}\n"
                f"Fehlermeldung: {str(e)}\n"
                f"Model: {self.model}"
            )

            # Check for specific error types
            if 'rate limit' in error_msg or '429' in error_msg:
                raise GrokRateLimitError(ERROR_MESSAGES['rate_limit'])
            elif 'timeout' in error_msg:
                raise GrokTimeoutError(ERROR_MESSAGES['timeout'])
            elif 'authentication' in error_msg or 'api key' in error_msg or '401' in error_msg or 'unauthorized' in error_msg:
                raise GrokAuthenticationError(
                    f"{ERROR_MESSAGES['api_key_invalid']}\n\n"
                    f"Debug Info:\n{detailed_error}"
                )
            elif 'network' in error_msg or 'connection' in error_msg:
                raise GrokAPIError(ERROR_MESSAGES['network'])
            else:
                raise GrokAPIError(
                    f"{ERROR_MESSAGES['unknown'].format(error=str(e))}\n\n"
                    f"Debug Info:\n{detailed_error}"
                )

    def generate_tips(
        self,
        tool: str,
        level: str,
        count: int,
        existing_titles: List[str]
    ) -> List[Dict]:
        """
        Generate new tip ideas using Grok AI

        Args:
            tool: Target Microsoft tool (e.g., "Teams", "Excel") or "Zufällig" for random
            level: Difficulty level ("Einsteiger", "Fortgeschritten", "Experte") or "Zufällig"
            count: Number of tips to generate (1-3)
            existing_titles: List of all existing tip titles to avoid duplicates

        Returns:
            List of tip dictionaries, each containing:
            - tool: str (chosen by AI if random)
            - titel: str
            - level: str (chosen by AI if random)
            - problem: str
            - anleitung: str

        Raises:
            GrokAuthenticationError: If API key is invalid
            GrokRateLimitError: If rate limit exceeded
            GrokTimeoutError: If request times out
            GrokValidationError: If response is invalid
            GrokAPIError: For other API errors
        """
        try:
            # Create chat
            chat = self.client.chat.create(model=self.model)

            # Add system prompt for generation
            chat.append(system(self.GENERATION_SYSTEM_PROMPT))

            # Build and add user prompt
            user_prompt = self._build_generation_prompt(tool, level, count, existing_titles)
            chat.append(user(user_prompt))

            # Get response
            response = chat.sample()

            # Parse response (expect JSON array)
            content = response.content.strip()

            # Remove markdown code blocks if present
            if content.startswith("```json"):
                content = content[7:]
            elif content.startswith("```"):
                content = content[3:]

            if content.endswith("```"):
                content = content[:-3]

            content = content.strip()

            # Parse JSON array
            try:
                generated_tips = json.loads(content)
            except json.JSONDecodeError as e:
                raise GrokValidationError(
                    f"Invalid JSON response: {str(e)}\n"
                    f"Raw content preview: {content[:500]}"
                )

            # Validate generated tips
            if not self._validate_generated_tips(generated_tips):
                raise GrokValidationError(
                    f"Generated tips validation failed.\n"
                    f"Response preview: {str(generated_tips)[:500]}\n"
                    f"Type: {type(generated_tips)}, Length: {len(generated_tips) if isinstance(generated_tips, list) else 'N/A'}"
                )

            return generated_tips

        except GrokAuthenticationError:
            raise
        except GrokValidationError:
            raise
        except TimeoutError:
            raise GrokTimeoutError(ERROR_MESSAGES['timeout'])
        except Exception as e:
            error_msg = str(e).lower()
            error_type = type(e).__name__

            # Detailed error for debugging
            detailed_error = (
                f"Fehlertyp: {error_type}\n"
                f"Fehlermeldung: {str(e)}\n"
                f"Model: {self.model}"
            )

            # Check for specific error types
            if 'rate limit' in error_msg or '429' in error_msg:
                raise GrokRateLimitError(ERROR_MESSAGES['rate_limit'])
            elif 'timeout' in error_msg:
                raise GrokTimeoutError(ERROR_MESSAGES['timeout'])
            elif 'authentication' in error_msg or 'api key' in error_msg or '401' in error_msg or 'unauthorized' in error_msg:
                raise GrokAuthenticationError(
                    f"{ERROR_MESSAGES['api_key_invalid']}\n\n"
                    f"Debug Info:\n{detailed_error}"
                )
            elif 'network' in error_msg or 'connection' in error_msg:
                raise GrokAPIError(ERROR_MESSAGES['network'])
            else:
                raise GrokAPIError(
                    f"{ERROR_MESSAGES['unknown'].format(error=str(e))}\n\n"
                    f"Debug Info:\n{detailed_error}"
                )


def get_error_message(error: Exception) -> str:
    """
    Get user-friendly German error message for an exception

    Args:
        error: Exception object

    Returns:
        German error message string
    """
    if isinstance(error, GrokAuthenticationError):
        if 'nicht konfiguriert' in str(error):
            return ERROR_MESSAGES['api_key_missing']
        return ERROR_MESSAGES['api_key_invalid']
    elif isinstance(error, GrokRateLimitError):
        return ERROR_MESSAGES['rate_limit']
    elif isinstance(error, GrokTimeoutError):
        return ERROR_MESSAGES['timeout']
    elif isinstance(error, GrokValidationError):
        return ERROR_MESSAGES['invalid_response']
    elif isinstance(error, GrokAPIError):
        if 'network' in str(error).lower():
            return ERROR_MESSAGES['network']
        return ERROR_MESSAGES['unknown'].format(error=str(error))
    else:
        return ERROR_MESSAGES['unknown'].format(error=str(error))
