import os
import base64
import re
from io import BytesIO
from datetime import datetime
from jinja2 import Environment, FileSystemLoader
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER

# Setup Jinja2 environment
TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "templates")
env = Environment(loader=FileSystemLoader(TEMPLATES_DIR))

def _detect_domain(category: str, description: str) -> str:
    """Infer the case domain based on keywords in category and description."""
    text = f"{category} {description}".lower()
    
    if any(k in text for k in ["rent", "tenant", "landlord", "lease", "apartment", "deposit", "broker"]):
        return "rental"
    if any(k in text for k in ["service", "flight", "bank", "insurance", "hospital", "telecom"]):
        return "service"
    if any(k in text for k in ["product", "buy", "purchase", "delivery", "defect", "amazon", "flipkart", "shop"]):
        return "product"
        
    return "general"

def _get_domain_phrasing(domain: str) -> dict:
    """Return domain-specific legal phrasing for the template."""
    if domain == "rental":
        return {
            "action_verb": "entered into a tenancy/rental agreement",
            "subject_matter": "the rented premises and security deposit",
            "violation": "unfair trade practice and deficiency in service by unlawfully retaining the security deposit or violating tenancy terms",
            "impact": "causing severe financial hardship, housing insecurity, and mental agony"
        }
    elif domain == "product":
        return {
            "action_verb": "purchased the product",
            "subject_matter": "the defective goods",
            "violation": "manufacturing defect, deficiency in service, and unfair trade practice",
            "impact": "resulting in financial loss, deprivation of product utility, and significant mental distress"
        }
    elif domain == "service":
        return {
            "action_verb": "availed the services",
            "subject_matter": "the aforementioned services",
            "violation": "severe deficiency in service and unfair trade practice",
            "impact": "causing disruption of essential services, financial loss, and mental harassment"
        }
    else:
        return {
            "action_verb": "engaged in a transaction",
            "subject_matter": "the subject matter in dispute",
            "violation": "deficiency in service and unfair trade practice",
            "impact": "causing unjust financial loss and severe inconvenience"
        }

def _evaluate_case_strength(data: dict) -> str:
    """
    Evaluates case strength based on presence of critical elements.
    Strong: Has problem description, evidence, and date/amount.
    Moderate: Missing evidence but has clear issue and amount.
    Weak: Missing key details like amount, date, or problem description.
    """
    score = 0
    if data.get("problem_description"): score += 2
    if data.get("evidence"): score += 2
    if data.get("amount"): score += 1
    if data.get("date_of_incident"): score += 1
    if data.get("company_name"): score += 1
    
    if score >= 6:
        return "Strong"
    elif score >= 4:
        return "Moderate"
    else:
        return "Weak"

def render_document_text(doc_type: str, data: dict) -> str:
    """Render a document template to plain text using Jinja2."""
    template_name = f"{doc_type}.j2"
    
    try:
        template = env.get_template(template_name)
    except Exception as e:
        raise ValueError(f"Template '{template_name}' not found: {str(e)}")

    # 1. Detect Domain & Phrasing
    domain = _detect_domain(data.get("product_category", ""), data.get("problem_description", ""))
    phrases = _get_domain_phrasing(domain)

    # 2. Case Strength Evaluation
    case_strength = _evaluate_case_strength(data)

    # 3. Build Smart Relief Logic
    user_relief = data.get("relief_sought", "").strip()
    amount_str = data.get("amount", "").strip()
    
    relief_items = []
    if user_relief:
        # If user explicitly asked for something, use it directly
        relief_items.append(user_relief)
    else:
        # Contextual default computation
        if amount_str:
            relief_items.append(f"Direct the Opposite Party to refund/pay the disputed amount of ₹{amount_str}.")
            relief_items.append("Award appropriate compensation towards mental agony, harassment, and financial loss. (Suggested)")
            relief_items.append("Award reasonable cost of litigation. (Suggested)")
            relief_items.append("Award interest on the disputed amount as deemed appropriate. (Suggested)")
        else:
            relief_items.append("Direct the Opposite Party to resolve the grievance and issue appropriate refunds.")
            relief_items.append("Award compensation for mental agony and harassment. (Suggested)")
            relief_items.append("Award cost of litigation. (Suggested)")

    relief_items.append("Pass any other orders as this Hon'ble Commission may deem fit and proper in the interest of justice.")

    # 4. Evidence Processing
    evidence_str = data.get("evidence", "").strip()
    evidence_list = []
    if evidence_str:
        # Simple split by comma or newline
        raw_evidence = re.split(r",|\n", evidence_str)
        evidence_list = [e.strip() for e in raw_evidence if e.strip() and e.strip().lower() != "none of these"]

    # 5. Clean Context
    context = {
        "today_date": datetime.now().strftime("%d %B %Y"),
        "year": datetime.now().strftime("%Y"),
        "case_strength": case_strength,
        
        # User Data
        "complainant_name": data.get("complainant_name", "").strip(),
        "complainant_address": data.get("complainant_address", "").strip(),
        "company_name": data.get("company_name", "").strip(),
        "company_address": data.get("company_address", "").strip(),
        
        # Facts
        "date_of_incident": data.get("date_of_incident", "").strip(),
        "problem_description": data.get("problem_description", "").strip(),
        "amount": amount_str,
        
        # Domain specifics
        "action_verb": phrases["action_verb"],
        "subject_matter": phrases["subject_matter"],
        "violation": phrases["violation"],
        "impact": phrases["impact"],
        
        # Structure elements
        "relief_items": relief_items,
        "evidence_list": evidence_list,
        
        # Jurisdiction
        "jurisdiction": data.get("jurisdiction", "DISTRICT"),
        "state": data.get("state", "").strip().upper(),
    }

    rendered_text = template.render(context)
    
    # Post-render Validation is now done in generate_legal_document to halt process
    return rendered_text, case_strength


def generate_pdf_base64(text_content: str) -> str:
    """Generate a PDF from plain text and return it as a Base64 string."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=50,
        leftMargin=50,
        topMargin=50,
        bottomMargin=50
    )

    styles = getSampleStyleSheet()
    
    # Custom styles
    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=11,
        leading=16,
        alignment=TA_JUSTIFY,
        spaceAfter=10
    )
    
    center_style = ParagraphStyle(
        'CustomCenter',
        parent=normal_style,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    flowables = []
    
    # Process text into paragraphs using double newlines
    # This prevents single newlines from creating massive gaps
    paragraphs = re.split(r'\n\s*\n', text_content)
    
    for p in paragraphs:
        p = p.strip()
        if not p:
            continue
            
        # Center titles
        if p.isupper() and len(p) < 60 and not p.startswith("1.") and not p.startswith("2.") and not p.startswith("3.") and not p.startswith("4.") and not p.startswith("5.") and not p.startswith("6."):
            # Replace any internal newlines just in case
            p = p.replace('\n', '<br/>')
            flowables.append(Paragraph(p, center_style))
        else:
            # For normal text, convert single newlines to ReportLab line breaks
            p = p.replace('\n', '<br/>')
            flowables.append(Paragraph(p, normal_style))

    doc.build(flowables)
    
    pdf_bytes = buffer.getvalue()
    buffer.close()
    
    return base64.b64encode(pdf_bytes).decode('utf-8')


def generate_legal_document(doc_type: str, data: dict) -> dict:
    """
    Main entry point for document generation.
    Returns both raw text and base64 encoded PDF.
    """
    if doc_type not in ["complaint", "legal_notice"]:
        raise ValueError("Invalid doc_type. Must be 'complaint' or 'legal_notice'.")
        
    text_content, case_strength = render_document_text(doc_type, data)
    
    # Strict Output Validation
    if not text_content.strip():
        raise ValueError("Generated document is empty.")
    if re.search(r"\[[A-Z][a-z\s]+\]", text_content) or "{{" in text_content or "}}" in text_content:
        raise ValueError("Generated document contains unresolved template placeholders.")
    if "[SYSTEM]" in text_content:
        raise ValueError("Generated document contains system debug text.")
        
    pdf_b64 = generate_pdf_base64(text_content)
    
    return {
        "text": text_content,
        "pdf_base64": pdf_b64,
        "case_strength": case_strength
    }
