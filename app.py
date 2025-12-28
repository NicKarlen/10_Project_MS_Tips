"""
Microsoft Tips & Tricks Manager
Streamlit app for managing and generating Microsoft Office tips
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from utils.sheets import get_sheets_manager
from utils.grok_client import GrokClient, get_error_message
from utils.tip_improver import (
    create_improvement_comparison,
    merge_improvement,
    get_field_label,
    has_any_changes
)

# Page config
st.set_page_config(
    page_title="MS Tips Manager",
    page_icon="💡",
    layout="centered",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    /* Main content centering */
    .block-container {
        max-width: 1200px;
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    /* Tip card styling */
    .tip-card {
        background-color: #ffffff;
        padding: 1.5rem;
        border-radius: 8px;
        border: 1px solid #e1e4e8;
        margin-bottom: 1.5rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
        transition: box-shadow 0.2s;
    }

    .tip-card:hover {
        box-shadow: 0 4px 12px rgba(0,0,0,0.12);
    }

    /* Header styling */
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #0078D4;
        margin-bottom: 0.5rem;
    }

    /* Level badge */
    .level-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 12px;
        font-size: 0.85rem;
        font-weight: 500;
        color: white;
    }

    /* Content width optimization */
    .tip-content {
        max-width: 100%;
        line-height: 1.6;
        word-wrap: break-word;
        overflow-wrap: break-word;
    }

    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 1rem;
        border-bottom: 2px solid #e1e4e8;
    }

    .stTabs [data-baseweb="tab"] {
        padding: 0.5rem 1rem;
    }

    /* Button improvements */
    .stButton button {
        border-radius: 6px;
    }

    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'tips_data' not in st.session_state:
    st.session_state.tips_data = None
if 'sheets_connected' not in st.session_state:
    st.session_state.sheets_connected = False
if 'sheets_manager' not in st.session_state:
    st.session_state.sheets_manager = get_sheets_manager()
if 'delete_confirm_id' not in st.session_state:
    st.session_state.delete_confirm_id = None
if 'generated_tips' not in st.session_state:
    st.session_state.generated_tips = []
if 'accepted_tip_ids' not in st.session_state:
    st.session_state.accepted_tip_ids = set()

# Auto-connect to Google Sheets on startup
if not st.session_state.sheets_connected:
    try:
        # Check if secrets are configured
        if "gcp_service_account" in st.secrets:
            # Get spreadsheet name with fallback
            sheet_name = st.secrets.get("spreadsheet_name", "MS Tips")
            success = st.session_state.sheets_manager.connect(
                st.secrets["gcp_service_account"],
                sheet_name
            )
            if success:
                st.session_state.sheets_connected = True
                # Load tips data
                st.session_state.tips_data = st.session_state.sheets_manager.get_all_tips()
    except Exception as e:
        pass  # Silently fail on startup, show connection button instead

# Delete confirmation dialog
@st.dialog("⚠️ Tip löschen")
def confirm_delete_dialog(tip_id, tip_titel):
    st.markdown(f"**Sind Sie sicher, dass Sie diesen Tip dauerhaft löschen möchten?**")
    st.markdown(f"")
    st.markdown(f"**Tip #{tip_id}: {tip_titel}**")
    st.markdown(f"")
    st.warning("⚠️ Dieser Tip kann nicht wiederhergestellt werden!")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ Ja, löschen", type="primary", use_container_width=True):
            # Perform delete
            if st.session_state.sheets_manager.delete_tip(int(tip_id)):
                st.session_state.tips_data = st.session_state.sheets_manager.get_all_tips()
                st.session_state.delete_confirm_id = None
                st.success("✅ Tip gelöscht!")
                st.rerun()
            else:
                st.error("❌ Fehler beim Löschen")
    with col2:
        if st.button("❌ Abbrechen", use_container_width=True):
            st.session_state.delete_confirm_id = None
            st.rerun()

# Header
st.markdown('<div class="main-header">💡 Microsoft Tips Manager</div>', unsafe_allow_html=True)
st.markdown("Verwalte und generiere Tipps & Tricks für Microsoft Tools")

# Sidebar
with st.sidebar:
    st.header("⚙️ Einstellungen")

    # Connection status
    if st.session_state.sheets_connected:
        st.success("✅ Mit Google Sheets verbunden")
    else:
        st.warning("⚠️ Nicht verbunden")
        if st.button("Zu Google Sheets verbinden"):
            try:
                if "gcp_service_account" not in st.secrets:
                    st.error("❌ Keine Credentials konfiguriert! Siehe README.md")
                else:
                    sheet_name = st.secrets.get("spreadsheet_name", "MS Tips")
                    success = st.session_state.sheets_manager.connect(
                        st.secrets["gcp_service_account"],
                        sheet_name
                    )
                    if success:
                        st.session_state.sheets_connected = True
                        st.session_state.tips_data = st.session_state.sheets_manager.get_all_tips()
                        st.rerun()
            except Exception as e:
                st.error(f"Verbindungsfehler: {str(e)}")

    st.divider()

    # Statistics
    st.subheader("📊 Statistik")
    col1, col2 = st.columns(2)
    with col1:
        if st.session_state.tips_data is not None and not st.session_state.tips_data.empty:
            st.metric("Gesamt Tips", len(st.session_state.tips_data))
        else:
            st.metric("Gesamt Tips", "0")
    with col2:
        if st.session_state.tips_data is not None and not st.session_state.tips_data.empty:
            unique_tools = st.session_state.tips_data['tool'].nunique()
            st.metric("Tools", unique_tools)
        else:
            st.metric("Tools", "0")

    # Rating statistics with progress bar
    if st.session_state.tips_data is not None and not st.session_state.tips_data.empty:
        # Count rated vs unrated tips
        rated_tips = st.session_state.tips_data[
            (st.session_state.tips_data['review_rating'].notna()) &
            (st.session_state.tips_data['review_rating'] != '') &
            (st.session_state.tips_data['review_rating'] != '0')
        ]
        unrated_tips = st.session_state.tips_data[
            (st.session_state.tips_data['review_rating'].isna()) |
            (st.session_state.tips_data['review_rating'] == '') |
            (st.session_state.tips_data['review_rating'] == '0')
        ]

        rated_count = len(rated_tips)
        unrated_count = len(unrated_tips)
        total_count = len(st.session_state.tips_data)
        rating_progress = rated_count / total_count if total_count > 0 else 0

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("**⭐ Bewertungsfortschritt**")
        st.progress(rating_progress, text=f"{rated_count} von {total_count} bewertet ({int(rating_progress * 100)}%)")

        # Small stats below progress bar
        stat_col1, stat_col2 = st.columns(2)
        with stat_col1:
            st.markdown(f"<div style='font-size: 0.85rem; color: #28a745;'>✅ Bewertet: {rated_count}</div>", unsafe_allow_html=True)
        with stat_col2:
            st.markdown(f"<div style='font-size: 0.85rem; color: #6c757d;'>⏳ Offen: {unrated_count}</div>", unsafe_allow_html=True)

    st.divider()

    # Tools filter
    st.subheader("🔧 Tools")
    tools = ["Alle", "Teams", "Outlook", "Planner", "Word", "PowerPoint",
             "Excel", "SharePoint", "OneDrive", "OneNote", "Forms"]
    selected_tool = st.selectbox("Tool filtern", tools)

    # Level filter
    st.subheader("📈 Level")
    levels = ["Alle", "Einsteiger", "Fortgeschritten", "Experte"]
    selected_level = st.selectbox("Level filtern", levels)

    st.divider()

    # Rating filter
    st.subheader("⭐ Bewertung")
    rating_filter = st.radio(
        "Bewertungsstatus",
        ["Alle", "Nur bewertete", "Nur unbewertete"],
        label_visibility="collapsed"
    )

# Main content - Tabs
tab1, tab2, tab3 = st.tabs(["📚 Durchsuchen", "➕ Neuer Tip", "✨ Ideen generieren"])

# Tab 1: Browse Tips
with tab1:
    # Top bar with search and view options
    st.markdown("### 🔍 Suche & Filter")
    search_col, sort_col = st.columns([2, 1])
    with search_col:
        search = st.text_input("Suche", placeholder="Durchsuche Titel, Problem oder Anleitung...", label_visibility="collapsed")
    with sort_col:
        sort_by = st.selectbox("Sortieren", ["Neueste", "Älteste", "Rating"], label_visibility="collapsed")

    st.markdown("---")

    if st.session_state.tips_data is None or st.session_state.tips_data.empty:
        st.info("📭 Keine Tips gefunden. Verbinde dich mit Google Sheets oder erstelle neue Tips.")
    else:
        # Filter data
        filtered_data = st.session_state.tips_data.copy()

        # Apply tool filter
        if selected_tool != "Alle":
            filtered_data = filtered_data[filtered_data['tool'] == selected_tool]

        # Apply level filter
        if selected_level != "Alle":
            filtered_data = filtered_data[filtered_data['level'] == selected_level]

        # Apply rating filter
        if rating_filter == "Nur bewertete":
            filtered_data = filtered_data[
                (filtered_data['review_rating'].notna()) &
                (filtered_data['review_rating'] != '') &
                (filtered_data['review_rating'] != '0')
            ]
        elif rating_filter == "Nur unbewertete":
            filtered_data = filtered_data[
                (filtered_data['review_rating'].isna()) |
                (filtered_data['review_rating'] == '') |
                (filtered_data['review_rating'] == '0')
            ]

        # Apply search filter
        if search:
            mask = (
                filtered_data['titel'].str.contains(search, case=False, na=False) |
                filtered_data['problem'].str.contains(search, case=False, na=False) |
                filtered_data['anleitung'].str.contains(search, case=False, na=False)
            )
            filtered_data = filtered_data[mask]

        # Sort
        if sort_by == "Neueste":
            filtered_data = filtered_data.sort_values('id', ascending=False)
        elif sort_by == "Älteste":
            filtered_data = filtered_data.sort_values('id', ascending=True)
        elif sort_by == "Rating":
            filtered_data['review_rating_num'] = pd.to_numeric(filtered_data['review_rating'], errors='coerce').fillna(0)
            filtered_data = filtered_data.sort_values('review_rating_num', ascending=False)

        # Results header
        result_col1, result_col2 = st.columns([3, 1])
        with result_col1:
            st.markdown(f"**{len(filtered_data)} Tips gefunden**")
        with result_col2:
            pass  # Reserved for future actions

        st.markdown("<br>", unsafe_allow_html=True)

        # Level color mapping
        level_colors = {
            "Einsteiger": "#28a745",  # Green
            "Fortgeschritten": "#fd7e14",  # Orange
            "Experte": "#dc3545"  # Red
        }

        # Display tips as cards
        for idx, row in filtered_data.iterrows():
            # Initialize edit mode state
            edit_key = f"edit_mode_{row['id']}"
            if edit_key not in st.session_state:
                st.session_state[edit_key] = False

            # Card container with border
            with st.container(border=True):
                # Header row with title and actions
                header_col, actions_col = st.columns([5, 1])

                with header_col:
                    level_color = level_colors.get(row['level'], "#6c757d")
                    st.markdown(f"""
                    <div style='margin-bottom: 0.8rem;'>
                        <div style='margin-bottom: 0.5rem;'>
                            <span style='font-size: 1.2rem; font-weight: 600; color: #24292e;'>{row['titel']}</span>
                            <span style='margin-left: 0.75rem; color: #959da5; font-size: 1.2rem; font-weight: 600; font-family: monospace;'>#{row['id']}</span>
                        </div>
                        <div>
                            <span class='level-badge' style='background-color: {level_color};'>{row['level']}</span>
                            <span style='margin-left: 0.75rem; color: #586069; font-size: 0.9rem;'>📦 {row['tool']}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                with actions_col:
                    # Action buttons in a compact layout
                    btn_row1, btn_row2, btn_row3 = st.columns(3)
                    with btn_row1:
                        if st.button("✏️", key=f"edit_btn_{row['id']}", help="Bearbeiten", use_container_width=True):
                            st.session_state[edit_key] = not st.session_state[edit_key]
                    with btn_row2:
                        grok_key = f"grok_improve_{row['id']}"
                        if st.button("✨", key=f"grok_btn_{row['id']}", help="Mit Grok verbessern", use_container_width=True):
                            st.session_state[grok_key] = True
                    with btn_row3:
                        if st.button("🗑️", key=f"delete_btn_{row['id']}", help="Löschen", use_container_width=True):
                            # Show delete confirmation dialog
                            st.session_state.delete_confirm_id = row['id']
                            st.rerun()

                # Grok improvement mode
                grok_key = f"grok_improve_{row['id']}"
                grok_result_key = f"grok_result_{row['id']}"

                # Check if Grok improvement UI should be shown
                if st.session_state.get(grok_key, False) and grok_result_key not in st.session_state:
                    st.markdown("---")
                    st.markdown("### 🤖 Grok Tip-Verbesserung")

                    # Optional user note for specific improvement requests
                    user_note = st.text_area(
                        "Optionale Verbesserungswünsche:",
                        placeholder="z.B. 'Vereinfachen für Anfänger' oder 'Mehr Details zu Schritt 3 hinzufügen'",
                        key=f"grok_note_{row['id']}",
                        height=80
                    )

                    # Action buttons
                    col1, col2 = st.columns([1, 3])
                    with col1:
                        if st.button("🤖 Jetzt verbessern", key=f"grok_submit_{row['id']}", type="primary"):
                            # Call Grok API
                            try:
                                with st.spinner("Grok analysiert und verbessert den Tip..."):
                                    # Initialize Grok client
                                    grok_client = GrokClient()

                                    # Prepare tip data
                                    tip_data = {
                                        'id': row['id'],
                                        'tool': row['tool'],
                                        'titel': row['titel'],
                                        'level': row['level'],
                                        'problem': row['problem'],
                                        'anleitung': row['anleitung'],
                                        'review_rating': row.get('review_rating', ''),
                                        'review_note': row.get('review_note', '')
                                    }

                                    # Call Grok API
                                    improved_tip = grok_client.improve_tip(tip_data, user_note)

                                    # Store result in session state
                                    st.session_state[grok_result_key] = improved_tip

                                    st.rerun()

                            except Exception as e:
                                error_msg = get_error_message(e)
                                st.error(error_msg)
                                # Show full exception for debugging
                                st.exception(e)

                    with col2:
                        if st.button("❌ Abbrechen", key=f"grok_cancel_{row['id']}"):
                            # Clear Grok session state
                            if grok_key in st.session_state:
                                del st.session_state[grok_key]
                            if grok_result_key in st.session_state:
                                del st.session_state[grok_result_key]
                            st.rerun()

                # Grok comparison/review UI
                elif grok_result_key in st.session_state:
                    st.markdown("---")
                    st.markdown("### ✨ Grok Verbesserungsvorschlag")

                    # Get comparison data
                    improved_tip = st.session_state[grok_result_key]
                    comparison = create_improvement_comparison(row, improved_tip)

                    # Check if there are any changes
                    if not has_any_changes(comparison):
                        st.info("ℹ️ Grok hat keine Änderungen vorgeschlagen. Der Tip ist bereits optimal!")

                    # Display comparison for each field
                    for field in ['titel', 'problem', 'anleitung', 'level']:
                        if comparison[field]['changed']:
                            st.markdown(f"**{get_field_label(field)}:**")

                            col_before, col_after = st.columns(2)

                            # Calculate dynamic height based on text length
                            # Use the longer of the two texts to determine height
                            original_text = comparison[field]['original']
                            improved_text = comparison[field]['improved']
                            max_length = max(len(original_text), len(improved_text))

                            # Calculate height: ~40px per line, assuming ~60 chars per line
                            # Add some padding and minimum height
                            if field == 'titel':
                                # Titles are usually short
                                calculated_height = max(60, min(100, (max_length // 40) * 40 + 60))
                            elif field == 'level':
                                # Level is very short
                                calculated_height = 60
                            else:
                                # Problem and Anleitung can be longer
                                lines = max_length // 60 + 1  # Estimate lines
                                calculated_height = max(120, min(400, lines * 25 + 40))

                            with col_before:
                                st.text_area(
                                    "VORHER:",
                                    value=original_text,
                                    disabled=True,
                                    key=f"before_{field}_{row['id']}",
                                    height=calculated_height
                                )

                            with col_after:
                                st.text_area(
                                    "NACHHER: ✨",
                                    value=improved_text,
                                    disabled=True,
                                    key=f"after_{field}_{row['id']}",
                                    height=calculated_height
                                )

                    # Accept/Reject buttons
                    st.markdown("---")
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("✅ Änderungen übernehmen", key=f"grok_accept_{row['id']}", type="primary"):
                            # Merge improved tip with original
                            merged_tip = merge_improvement(row, improved_tip)

                            # Update in Google Sheets
                            try:
                                if st.session_state.sheets_manager.update_tip(int(row['id']), merged_tip):
                                    st.success("✅ Tip erfolgreich mit Grok-Verbesserungen aktualisiert!")

                                    # Clear Grok session state
                                    if grok_key in st.session_state:
                                        del st.session_state[grok_key]
                                    if grok_result_key in st.session_state:
                                        del st.session_state[grok_result_key]

                                    # Refresh tips data
                                    st.session_state.tips_data = st.session_state.sheets_manager.get_all_tips()
                                    st.rerun()
                                else:
                                    st.error("❌ Fehler beim Speichern der Änderungen.")
                            except Exception as e:
                                st.error(f"❌ Fehler beim Speichern: {str(e)}")

                    with col2:
                        if st.button("❌ Verwerfen", key=f"grok_reject_{row['id']}"):
                            # Clear Grok session state
                            if grok_key in st.session_state:
                                del st.session_state[grok_key]
                            if grok_result_key in st.session_state:
                                del st.session_state[grok_result_key]
                            st.rerun()

                # Edit mode
                if st.session_state[edit_key]:
                    st.markdown("---")

                    # Show ID (non-editable)
                    st.markdown(f"<div style='background-color: #f6f8fa; padding: 0.5rem 0.75rem; border-radius: 4px; margin-bottom: 1rem;'><span style='color: #586069; font-size: 0.9rem;'>Tip ID:</span> <span style='font-family: monospace; font-weight: 600; color: #24292e;'>#{row['id']}</span></div>", unsafe_allow_html=True)

                    # Basic information
                    st.markdown("**📝 Grundinformationen**")
                    edit_col1, edit_col2 = st.columns([1, 1])

                    with edit_col1:
                        tools_list = ["Teams", "Outlook", "Planner", "Word", "PowerPoint",
                                     "Excel", "SharePoint", "OneDrive", "OneNote", "Forms"]
                        # Safe index lookup
                        try:
                            tool_idx = tools_list.index(row['tool'])
                        except (ValueError, KeyError):
                            tool_idx = 0

                        new_tool = st.selectbox("Tool", tools_list, index=tool_idx, key=f"edit_tool_{row['id']}")

                    with edit_col2:
                        levels_list = ["Einsteiger", "Fortgeschritten", "Experte"]
                        try:
                            level_idx = levels_list.index(row['level'])
                        except (ValueError, KeyError):
                            level_idx = 0

                        new_level = st.selectbox("Level", levels_list, index=level_idx, key=f"edit_level_{row['id']}")

                    new_titel = st.text_input("Titel", value=str(row.get('titel', '')), key=f"edit_titel_{row['id']}")

                    # Content
                    st.markdown("**📄 Inhalt**")
                    new_problem = st.text_area("Problem", value=str(row.get('problem', '')), height=80, key=f"edit_problem_{row['id']}")
                    new_anleitung = st.text_area("Anleitung", value=str(row.get('anleitung', '')), height=120, key=f"edit_anleitung_{row['id']}")

                    # Review section
                    st.markdown("**⭐ Review & Bewertung**")

                    # Rating in a constrained column
                    rating_col, spacer_col = st.columns([1, 2])
                    with rating_col:
                        # Safe rating value
                        current_rating = str(row.get('review_rating', '2')).strip()
                        if current_rating not in ["1", "2", "3", "4"]:
                            current_rating = "2"

                        new_rating = st.select_slider("Rating", options=["1", "2", "3", "4"],
                                                     value=current_rating,
                                                     key=f"edit_rating_{row['id']}")

                    new_note = st.text_area("Review Notiz", value=str(row.get('review_note', '')), height=80,
                                           placeholder="Notizen zum Tip, Verbesserungsvorschläge, etc.",
                                           key=f"edit_note_{row['id']}")

                    save_col1, save_col2 = st.columns([1, 4])
                    with save_col1:
                        if st.button("💾 Speichern", key=f"save_{row['id']}", type="primary"):
                            updated_tip = {
                                'id': row['id'],
                                'tool': new_tool,
                                'titel': new_titel,
                                'level': new_level,
                                'problem': new_problem,
                                'anleitung': new_anleitung,
                                'review_rating': new_rating,
                                'review_note': new_note
                            }
                            if st.session_state.sheets_manager.update_tip(int(row['id']), updated_tip):
                                st.success("✅ Gespeichert!")
                                st.session_state[edit_key] = False
                                st.session_state.tips_data = st.session_state.sheets_manager.get_all_tips()
                                st.rerun()
                    with save_col2:
                        if st.button("❌ Abbrechen", key=f"cancel_{row['id']}"):
                            st.session_state[edit_key] = False
                            st.rerun()

                # View mode (default)
                else:
                    # Content area with constrained width
                    st.markdown(f"""
                    <div class='tip-content'>
                        <div style='margin-bottom: 1rem;'>
                            <strong style='color: #24292e;'>Problem:</strong>
                            <p style='margin: 0.25rem 0 0 0; color: #24292e; white-space: pre-line;'>{row['problem']}</p>
                        </div>
                        <div style='margin-bottom: 1rem;'>
                            <strong style='color: #24292e;'>Anleitung:</strong>
                            <p style='margin: 0.25rem 0 0 0; color: #24292e; white-space: pre-line;'>{row['anleitung']}</p>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    # Footer section with rating and notes
                    st.markdown("<div style='margin-top: 1rem; padding-top: 0.75rem; border-top: 1px solid #e1e4e8;'>", unsafe_allow_html=True)

                    current_rating = int(row.get('review_rating', 0)) if row.get('review_rating') else 0
                    review_note = row.get('review_note', '')

                    # Rating display
                    if current_rating > 0:
                        stars = "⭐" * current_rating + "☆" * (4 - current_rating)
                        st.markdown(f"""
                        <div style='display: flex; align-items: center; margin-bottom: 0.75rem;'>
                            <span style='font-size: 1.1rem; margin-right: 0.5rem;'>{stars}</span>
                            <span style='color: #586069; font-size: 0.9rem;'>({current_rating}/4)</span>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.markdown("""
                        <div style='display: flex; align-items: center; margin-bottom: 0.75rem;'>
                            <span style='font-size: 1.1rem; margin-right: 0.5rem; opacity: 0.4;'>☆☆☆☆</span>
                            <span style='color: #959da5; font-size: 0.9rem; font-style: italic;'>Noch nicht bewertet</span>
                        </div>
                        """, unsafe_allow_html=True)

                    # Review note display
                    if review_note:
                        st.markdown(f"""
                        <div style='background-color: #f6f8fa; padding: 0.75rem; border-radius: 6px; border-left: 3px solid #0078D4; margin-bottom: 1rem;'>
                            <div style='color: #586069; font-size: 0.85rem; margin-bottom: 0.25rem;'>💬 Review Notiz:</div>
                            <div style='color: #24292e; font-size: 0.95rem; white-space: pre-line;'>{review_note}</div>
                        </div>
                        """, unsafe_allow_html=True)

                    st.markdown("</div>", unsafe_allow_html=True)

        # Show delete confirmation dialog if a tip is marked for deletion
        if st.session_state.delete_confirm_id is not None:
            # Find the tip to get its title
            tip_to_delete = filtered_data[filtered_data['id'] == st.session_state.delete_confirm_id]
            if not tip_to_delete.empty:
                confirm_delete_dialog(
                    st.session_state.delete_confirm_id,
                    tip_to_delete.iloc[0]['titel']
                )

# Tab 2: Add New Tip
with tab2:
    st.markdown("### ➕ Neuen Tip erstellen")
    st.markdown("---")

    # Form container
    with st.form("new_tip_form", clear_on_submit=True):
        # Basic info
        st.markdown("**📝 Grundinformationen**")
        col1, col2 = st.columns(2)

        with col1:
            tool = st.selectbox("Tool", ["Teams", "Outlook", "Planner", "Word", "PowerPoint",
                                          "Excel", "SharePoint", "OneDrive", "OneNote", "Forms"])

        with col2:
            level = st.selectbox("Level", ["Einsteiger", "Fortgeschritten", "Experte"])

        titel = st.text_input("Titel *", placeholder="Kurzer, beschreibender Titel")

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("**📄 Inhalt**")
        problem = st.text_area("Problem (1-2 Sätze) *", height=100, placeholder="Welches Problem löst dieser Tip?")
        anleitung = st.text_area("Anleitung (max. 7 Sätze) *", height=150, placeholder="Schritt-für-Schritt Anleitung...")

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("💡 *Tipp: Rating und Review-Notizen können später beim Bearbeiten hinzugefügt werden.*")

        # Submit button inside form
        submitted = st.form_submit_button("💾 Tip erstellen", type="primary", use_container_width=True)

    if submitted:
        if not st.session_state.sheets_connected:
            st.error("❌ Nicht mit Google Sheets verbunden!")
        elif not titel:
            st.warning("⚠️ Bitte einen Titel eingeben")
        elif not problem:
            st.warning("⚠️ Bitte eine Problembeschreibung eingeben")
        elif not anleitung:
            st.warning("⚠️ Bitte eine Anleitung eingeben")
        else:
            # Get next ID
            next_id = st.session_state.sheets_manager.get_next_id()

            # Create tip data (rating and note will be added later during review)
            tip_data = {
                'id': next_id,
                'tool': tool,
                'titel': titel,
                'level': level,
                'problem': problem,
                'anleitung': anleitung,
                'review_rating': '',  # Empty, will be added during review
                'review_note': ''     # Empty, will be added during review
            }

            # Add to sheet
            success = st.session_state.sheets_manager.add_tip(tip_data)

            if success:
                st.success("✅ Tip erfolgreich gespeichert!")
                # Reload data
                st.session_state.tips_data = st.session_state.sheets_manager.get_all_tips()
                st.balloons()
            else:
                st.error("❌ Fehler beim Speichern")

# Tab 3: Generate Ideas
with tab3:
    st.header("KI-gestützte Ideen generieren")

    st.markdown("""
    Nutze KI, um neue Tip-Ideen zu generieren. Das System lernt aus deinem Feedback,
    welche Ideen dir gefallen.
    """)

    col1, col2 = st.columns(2)
    with col1:
        gen_tool = st.selectbox("Tool für Idee", ["Zufällig", "Teams", "Outlook", "Planner",
                                                   "Word", "PowerPoint", "Excel", "SharePoint",
                                                   "OneDrive", "OneNote", "Forms"], key="gen_tool")
        gen_level = st.selectbox("Level für Idee", ["Zufällig", "Einsteiger", "Fortgeschritten",
                                                     "Experte"], key="gen_level")

    with col2:
        num_ideas = st.number_input("Anzahl Ideen", min_value=1, max_value=3, value=3)

    if st.button("✨ Ideen generieren", type="primary"):
        if not st.session_state.sheets_connected:
            st.error("❌ Nicht mit Google Sheets verbunden!")
        elif st.session_state.tips_data is None or st.session_state.tips_data.empty:
            st.warning("⚠️ Keine bestehenden Tips gefunden. Verbinde dich mit Google Sheets.")
        else:
            try:
                with st.spinner(f"Grok generiert {num_ideas} neue Tip-Ideen..."):
                    grok_client = GrokClient()

                    # Get all existing titles for duplicate prevention
                    existing_titles = st.session_state.tips_data['titel'].tolist()

                    # Generate tips
                    generated_tips = grok_client.generate_tips(
                        tool=gen_tool,
                        level=gen_level,
                        count=num_ideas,
                        existing_titles=existing_titles
                    )

                    # Store in session state
                    st.session_state.generated_tips = generated_tips
                    st.session_state.accepted_tip_ids = set()
                    st.rerun()

            except Exception as e:
                error_msg = get_error_message(e)
                st.error(error_msg)
                st.exception(e)

    # Display generated tips
    if st.session_state.generated_tips:
        st.markdown("---")
        st.markdown("### 🎯 Generierte Ideen")
        st.markdown(f"**{len(st.session_state.generated_tips)} Tip-Ideen wurden generiert. Wähle aus, welche du übernehmen möchtest:**")
        st.markdown("")

        # Level colors for badges
        level_colors = {
            "Einsteiger": "#28a745",
            "Fortgeschritten": "#fd7e14",
            "Experte": "#dc3545"
        }

        # Display each generated tip as a card
        for idx, tip in enumerate(st.session_state.generated_tips):
            temp_id = f"gen_{idx}"

            with st.container(border=True):
                # Header with title, level badge, and tool (same styling as "Durchsuchen")
                level_color = level_colors.get(tip['level'], "#6c757d")
                st.markdown(f"""
                <div style='margin-bottom: 0.8rem;'>
                    <div style='margin-bottom: 0.5rem;'>
                        <span style='font-size: 1.2rem; font-weight: 600; color: #24292e;'>{tip['titel']}</span>
                    </div>
                    <div>
                        <span class='level-badge' style='background-color: {level_color};'>{tip['level']}</span>
                        <span style='margin-left: 0.75rem; color: #586069; font-size: 0.9rem;'>📦 {tip['tool']}</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                # Content
                st.markdown("**Problem:**")
                st.markdown(tip['problem'])
                st.markdown("")
                st.markdown("**Anleitung:**")
                st.markdown(tip['anleitung'])

                # Accept/Reject buttons or "accepted" message
                if temp_id not in st.session_state.accepted_tip_ids:
                    st.markdown("---")
                    col1, col2 = st.columns(2)

                    with col1:
                        if st.button("✅ Übernehmen", key=f"accept_{temp_id}", type="primary", use_container_width=True):
                            try:
                                # Get next ID
                                next_id = st.session_state.sheets_manager.get_next_id()

                                # Prepare complete tip data
                                tip_to_save = {
                                    'id': next_id,
                                    'tool': tip['tool'],
                                    'titel': tip['titel'],
                                    'level': tip['level'],
                                    'problem': tip['problem'],
                                    'anleitung': tip['anleitung'],
                                    'review_rating': '',
                                    'review_note': ''
                                }

                                # Save to Google Sheets
                                if st.session_state.sheets_manager.add_tip(tip_to_save):
                                    st.success(f"✅ Tip #{next_id} gespeichert!")

                                    # Mark as accepted
                                    st.session_state.accepted_tip_ids.add(temp_id)

                                    # Refresh tips data
                                    st.session_state.tips_data = st.session_state.sheets_manager.get_all_tips()

                                    st.rerun()
                                else:
                                    st.error("❌ Fehler beim Speichern")

                            except Exception as e:
                                st.error(f"❌ Fehler: {str(e)}")

                    with col2:
                        if st.button("❌ Verwerfen", key=f"reject_{temp_id}", use_container_width=True):
                            # Remove from generated tips list
                            st.session_state.generated_tips = [
                                t for i, t in enumerate(st.session_state.generated_tips)
                                if i != idx
                            ]
                            st.rerun()
                else:
                    st.success("✅ Tip wurde übernommen und ist jetzt im Tab 'Durchsuchen' verfügbar!")

# Footer
st.divider()
st.markdown("""
<div style='text-align: center; color: #666; padding: 1rem;'>
    Microsoft Tips Manager | Entwickelt mit Streamlit
</div>
""", unsafe_allow_html=True)
