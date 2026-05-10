"""
NyaayPath v2 — Vocabulary Firewall

Prevents cross-category contamination by scanning generated text against
blocked terminology for the locked category.
"""

import re
import logging
from typing import List, Dict, Any

log = logging.getLogger("vocabulary_firewall")

class ContaminationError(Exception):
    """Raised when critical contamination is detected in the draft."""
    def __init__(self, violations: List[Dict[str, Any]]):
        super().__init__("Critical category contamination detected.")
        self.violations = violations


class VocabularyFirewall:
    def __init__(self, category_config: dict):
        self.category_config = category_config
        self.blocked_terms = [t.lower() for t in category_config.get("blocked_terms", [])]
        
    def scan(self, text: str, section_name: str) -> dict:
        """
        Scans text for blocked terms.
        Returns {"passed": bool, "violations": [...]}
        """
        if not text or not self.blocked_terms:
            return {"passed": True, "violations": []}
            
        text_lower = text.lower()
        violations = []
        
        # Fast substring check
        for term in self.blocked_terms:
            # Look for word boundaries to avoid partial matches (e.g., 'rent' in 'parent')
            pattern = r'\b' + re.escape(term) + r'\b'
            matches = list(re.finditer(pattern, text_lower))
            
            for m in matches:
                # Get some context around the violation
                start = max(0, m.start() - 30)
                end = min(len(text), m.end() + 30)
                context = text[start:end].strip()
                
                violations.append({
                    "term": term,
                    "section": section_name,
                    "context": f"...{context}..."
                })
                
        passed = len(violations) == 0
        return {"passed": passed, "violations": violations}
        
    def fail_if_contaminated(self, text: str, section_name: str):
        """Runs the scan and raises ContaminationError on failure."""
        result = self.scan(text, section_name)
        if not result["passed"]:
            log.error(f"[Firewall] Blocked terms detected in section '{section_name}': {result['violations']}")
            raise ContaminationError(result["violations"])
