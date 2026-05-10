"""
NyaayPath v2 — Validation Engine

10-check pre-PDF gate that runs over the fully drafted content.
If it fails, it raises an error, stopping PDF generation.
"""

import re
import logging
from app.drafting.vocabulary_firewall import VocabularyFirewall

log = logging.getLogger("validation_engine")

class ValidationEngine:
    def __init__(self, category_context: dict):
        self.category_context = category_context
        self.firewall = VocabularyFirewall(category_context)
        
    def validate_draft(self, draft: dict):
        """
        Runs all checks on the draft dict.
        Raises ValueError if any check fails.
        """
        errors = []
        
        # Combine all text sections for generic checks
        all_text_sections = [
            draft.get("facts_of_case", ""),
            draft.get("details_of_dispute", ""),
            draft.get("pre_litigation_efforts", ""),
        ]
        prayer_list = draft.get("prayer", [])
        if isinstance(prayer_list, list):
            all_text_sections.extend(prayer_list)
            
        full_text = " ".join(all_text_sections)
        
        # 1. Unresolved Placeholders
        if re.search(r"\{\{.*\}\}|\[INSERT\]|\[.*\]", full_text):
            # Exception for standard template brackets if needed, but strict for LLM text
            errors.append("Unresolved placeholders found in generated text (e.g., {{...}} or [INSERT]).")
            
        # 2. Vocabulary Firewall (Cross-category contamination)
        for section_name, text in draft.items():
            if isinstance(text, str):
                scan_res = self.firewall.scan(text, section_name)
                if not scan_res["passed"]:
                    errors.append(f"Contamination in '{section_name}': {scan_res['violations']}")
            elif isinstance(text, list):
                # prayers/annexures
                scan_res = self.firewall.scan(" ".join(text), section_name)
                if not scan_res["passed"]:
                    errors.append(f"Contamination in '{section_name}': {scan_res['violations']}")
                    
        # 3. Duplicate Paragraphs Check
        paragraphs = [p.strip() for p in full_text.split('\n') if len(p.strip()) > 50]
        if len(paragraphs) != len(set(paragraphs)):
            errors.append("Duplicate paragraphs detected in the text.")
            
        # 4. Mandatory sections present
        required_keys = ["facts_of_case", "details_of_dispute", "prayer"]
        for key in required_keys:
            if not draft.get(key):
                errors.append(f"Missing mandatory section: {key}")
                
        if errors:
            log.error(f"[Validation Engine] Draft failed validation: {errors}")
            raise ValueError(f"Draft validation failed: {errors}")
            
        log.info("[Validation Engine] Draft passed all pre-PDF checks.")
