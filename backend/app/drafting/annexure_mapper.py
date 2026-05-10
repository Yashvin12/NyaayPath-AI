"""
NyaayPath v2 — Annexure Intelligence Mapper

Automatically structures uploaded evidence or raw evidence strings
into formal Annexure items (Annexure-A, Annexure-B, etc.).
"""

import re

def map_annexures(evidence_raw: str) -> list[dict]:
    """
    Takes a raw comma/newline separated evidence string and returns structured annexures.
    
    Returns a list of dicts:
    [
        {"label": "Annexure-A", "description": "Invoice dated 14 April 2026"},
        {"label": "Annexure-B", "description": "Email correspondence"},
    ]
    """
    if not evidence_raw or evidence_raw.strip().lower() == "none":
        return []
        
    # Split by comma or newline, clean up empty strings
    raw_items = [e.strip() for e in re.split(r",|\n", evidence_raw) if e.strip() and e.strip().lower() != "none of these"]
    
    annexures = []
    for i, item in enumerate(raw_items):
        # A, B, C, D...
        label = f"Annexure-{chr(65 + i)}"
        annexures.append({
            "label": label,
            "description": item.capitalize()
        })
        
    return annexures

def generate_annexures_text(annexures: list[dict]) -> str:
    """
    Format annexures for insertion into the LLM prompt or document.
    """
    if not annexures:
        return ""
        
    lines = []
    for ann in annexures:
        lines.append(f"{ann['label']}: {ann['description']}")
    return "\n".join(lines)
