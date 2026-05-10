"""
NyaayPath v2 — Drafting Engine

The main entry point for the new deterministic document generation pipeline.
Orchestrates Classification -> Section Pipeline -> Validation -> Template Rendering.
"""

import os
import uuid
from datetime import datetime
from jinja2 import Environment, FileSystemLoader

from app.drafting.classifier import classify_for_drafting
from app.drafting.section_pipeline import generate_draft_data
from app.drafting.validation_engine import ValidationEngine
import logging
import time

log = logging.getLogger("audit_logger")

class AuditLogger:
    def __init__(self, trace_id: str):
        self.trace_id = trace_id
        self.start_time = time.time()
        self.logs = []
        
    def log_event(self, event_name: str, details: dict = None):
        entry = {
            "trace_id": self.trace_id,
            "event": event_name,
            "details": details or {},
            "timestamp": time.time() - self.start_time
        }
        self.logs.append(entry)
        log.info(f"[Audit] {self.trace_id} | {event_name} | {details}")
        
    def finalize(self):
        duration = time.time() - self.start_time
        self.log_event("DraftingComplete", {"duration_seconds": round(duration, 2)})
        return self.logs

# Base path for templates
TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "..", "documents", "templates")
# Make sure we load the v2 template dir specifically, but base gives us access to both
jinja_env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))

def generate_document_v2(case_data: dict) -> dict:
    """
    Main generator for v2 architecture.
    Returns:
        {
            "content": "<rendered string>",
            "metadata": {...},
            "audit": [...]
        }
    """
    trace_id = str(uuid.uuid4())
    logger = AuditLogger(trace_id)
    
    try:
        # Phase 1: Classification
        logger.log_event("ClassificationStarted", {"input_amount": case_data.get("claim_amount")})
        category_context = classify_for_drafting(case_data)
        logger.log_event("ClassificationCompleted", {
            "locked": category_context["locked"],
            "category": category_context["category"],
            "subcategory": category_context["subcategory"]
        })
        
        # Phase 2-7: Section Pipeline (AI + Deterministic)
        logger.log_event("SectionPipelineStarted")
        draft_data = generate_draft_data(case_data, category_context)
        logger.log_event("SectionPipelineCompleted", {"model": draft_data.get("_model")})
        
        # Phase 8: Validation
        logger.log_event("ValidationStarted")
        validator = ValidationEngine(category_context)
        validator.validate_draft(draft_data)
        logger.log_event("ValidationCompleted")
        
        # Phase 9 & 10: Template Rendering
        logger.log_event("TemplateRenderingStarted", {"template_path": category_context["template_path"]})
        
        # We need today's date for templates
        draft_data["today_date"] = datetime.now().strftime("%d %B %Y")
        
        template = jinja_env.get_template(category_context["template_path"])
        rendered_content = template.render(**draft_data)
        
        logger.log_event("TemplateRenderingCompleted")
        
        return {
            "content": rendered_content,
            "metadata": {
                "trace_id": trace_id,
                "category": category_context["category"],
                "subcategory": category_context["subcategory"],
                "legal_theory": category_context["legal_theory"],
                "model_used": draft_data.get("_model")
            },
            "audit_logs": logger.finalize()
        }
        
    except Exception as e:
        logger.log_event("GenerationFailed", {"error": str(e)})
        raise RuntimeError(f"Drafting Engine v2 failed: {str(e)}")
