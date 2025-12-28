"""
Tip improvement utilities
Provides functions for comparing, validating, and merging improved tips
"""

from typing import Dict


def create_improvement_comparison(original: Dict, improved: Dict) -> Dict:
    """
    Create side-by-side comparison data structure

    Args:
        original: Original tip dictionary
        improved: Improved tip dictionary from Grok

    Returns:
        Dictionary with comparison structure:
        {
            'titel': {'original': '...', 'improved': '...', 'changed': bool},
            'problem': {'original': '...', 'improved': '...', 'changed': bool},
            'anleitung': {'original': '...', 'improved': '...', 'changed': bool},
            'level': {'original': '...', 'improved': '...', 'changed': bool}
        }
    """
    comparison = {}

    # Fields that can be improved
    fields = ['titel', 'problem', 'anleitung', 'level']

    for field in fields:
        original_value = str(original.get(field, '')).strip()
        improved_value = str(improved.get(field, '')).strip()

        comparison[field] = {
            'original': original_value,
            'improved': improved_value,
            'changed': original_value != improved_value
        }

    return comparison


def has_any_changes(comparison: Dict) -> bool:
    """
    Check if any fields were changed in the comparison

    Args:
        comparison: Comparison dictionary from create_improvement_comparison()

    Returns:
        True if at least one field changed, False otherwise
    """
    return any(field_data.get('changed', False) for field_data in comparison.values())


def merge_improvement(original: Dict, improved: Dict) -> Dict:
    """
    Merge improved fields back into original tip structure

    This preserves the original ID and tool, updates the improved fields,
    clears the review rating (requires re-review), and updates the review note
    with an improvement timestamp.

    Args:
        original: Original tip dictionary with all fields
        improved: Improved tip dictionary from Grok (only titel, problem, anleitung, level)

    Returns:
        Complete tip dictionary ready for saving to Google Sheets:
        - id: unchanged
        - tool: unchanged
        - titel, problem, anleitung, level: from improved
        - review_rating: cleared (empty string)
        - review_note: cleared (empty string, needs re-review)
    """
    # Start with original tip
    merged = original.copy()

    # Update improved fields
    merged['titel'] = improved.get('titel', original.get('titel', ''))
    merged['problem'] = improved.get('problem', original.get('problem', ''))
    merged['anleitung'] = improved.get('anleitung', original.get('anleitung', ''))
    merged['level'] = improved.get('level', original.get('level', ''))

    # Clear review rating and note (needs re-review after improvement)
    merged['review_rating'] = ''
    merged['review_note'] = ''

    return merged


def get_field_label(field: str) -> str:
    """
    Get German display label for a field name

    Args:
        field: Field name (titel, problem, anleitung, level)

    Returns:
        German display label
    """
    labels = {
        'titel': 'Titel',
        'problem': 'Problem',
        'anleitung': 'Anleitung',
        'level': 'Level'
    }
    return labels.get(field, field.capitalize())
