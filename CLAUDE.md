# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Communication Language

**IMPORTANT**: Communicate with the user in **English**, even though all project content (tips, UI, documentation) is in German. The user prefers English for technical discussions and development work.

## Code Quality Preferences

**CRITICAL**: The user strongly prefers **clean and simple code**. This is very important.

- Avoid over-engineering and unnecessary abstractions
- Remove dead code and unused functions proactively
- Keep functions focused and minimal
- Prefer readability over cleverness
- Refactor when code becomes cluttered
- Don't add features or complexity that aren't needed

## Project Overview

Personal library for Microsoft Office tips, tricks, and end-user training content. Currently used for personal organization with potential future use in MS Teams channels or learning platforms.

**Language**: German (all content must be in German)

**Target Microsoft Tools**:
Teams, Outlook (classic), Planner, Word, PowerPoint, Excel, SharePoint, OneDrive, OneNote, Forms, (Power Automate)

## Tech Stack

**Streamlit** - Python-based web framework for building the tip management interface

**Google Sheets** - Data storage for tips

**Grok AI (xAI)** - AI-powered tip improvement and generation with context-aware suggestions

Benefits of this stack:
- Simple Python-only development (no separate frontend/backend)
- Easy UI for browsing, editing, and AI-improving/generating tips
- Google Sheets provides free, reliable storage with built-in version history
- Non-technical users can edit tips directly in Sheets
- Grok AI analyzes existing tips, suggests improvements, and generates new ideas
- Easy to deploy on Streamlit Cloud (free tier)

## Data Structure

Tips are stored in Google Sheets with the following columns:

| Column | Type | Description |
|--------|------|-------------|
| id | number | Sequential ID (1, 2, 3...) |
| tool | string | One of the 8 Microsoft tools |
| titel | string | Tip title |
| level | string | "Einsteiger", "Fortgeschritten", or "Experte" |
| problem | string | Problem description (1-2 sentences) |
| anleitung | string | Step-by-step instructions (max 7 sentences total with problem) |
| review_rating | string | Quality rating from review process |
| review_note | string | Notes from review process |

**Content rules**:
- Maximum 7 sentences total (problem + anleitung)
- Practical, immediately applicable tips
- Three difficulty levels: "Einsteiger" (beginners), "Fortgeschritten" (advanced), "Experte" (expert)
- Review fields for rating and notes to track quality

## Files

- **app.py**: Main Streamlit application with browse, edit, and Grok improvement features
- **utils/sheets.py**: Google Sheets integration for CRUD operations
- **utils/grok_client.py**: Grok API client for AI-powered tip improvement
- **utils/tip_improver.py**: Utilities for comparing and validating improved tips
- **Einheitung.json**: Original seed data with 30 initial tips (IDs 1-30)
- **Google Sheets**: Live data storage (configured via Streamlit app)

## Working with Tips

**Adding new tips**:
- Manually via "Neuer Tip" tab in Streamlit app
- AI-generated via "✨ Ideen generieren" tab (1-3 tips at once)
- Direct editing in Google Sheets for quick fixes

**Improving tips with Grok AI**:
- Click ✨ button next to any tip to request AI improvement
- Optionally add specific improvement requests (e.g., "Simplify for beginners")
- Review side-by-side comparison before accepting changes
- Grok considers existing review ratings and notes for context-aware improvements
- Maintains 7-sentence limit and professional German quality

**Generating tips with Grok AI**:
- Select tool, level, and quantity (1-3) in "✨ Ideen generieren" tab
- Use "Zufällig" for random tool/level selection
- Grok avoids duplicates by analyzing all existing tip titles
- Review generated tips and accept/reject individually
- Accepted tips appear immediately in "Durchsuchen" tab

**Data access**:
- Streamlit app uses `gspread` library for Google Sheets CRUD operations
- Google Sheets provides automatic version history

**Publishing**: Tips may be shared via MS Teams or learning platforms, so maintain professional quality.

## Potential Future Features

**Ideas for enhancement** (not yet implemented):
- Export tips to PDF or Word format for sharing
- Bulk tip generation with category-specific focus
- Search with fuzzy matching and synonyms
- Analytics dashboard (most viewed tools, difficulty distribution)
- Tip versioning with rollback capability
- User feedback collection integration
- Multi-language support (English translations)
