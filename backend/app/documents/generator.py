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


def _format_amount(amount_str: str) -> str:
    """
    Convert a raw amount string to Indian legal format.
    e.g. '45000' -> 'Rs. 45,000/- (Rupees Forty-Five Thousand only)'
    """
    try:
        amount_int = int(float(amount_str.replace(',', '').strip()))
    except (ValueError, AttributeError):
        return f"Rs. {amount_str}/-"

    # Format with Indian comma grouping
    def _indian_commas(n: int) -> str:
        s = str(n)
        if len(s) <= 3:
            return s
        last3 = s[-3:]
        rest = s[:-3]
        parts = []
        while len(rest) > 2:
            parts.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            parts.append(rest)
        return ','.join(reversed(parts)) + ',' + last3

    # Word conversion for common ranges
    def _to_words(n: int) -> str:
        ones = ['', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven',
                'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve', 'Thirteen',
                'Fourteen', 'Fifteen', 'Sixteen', 'Seventeen', 'Eighteen', 'Nineteen']
        tens = ['', '', 'Twenty', 'Thirty', 'Forty', 'Fifty',
                'Sixty', 'Seventy', 'Eighty', 'Ninety']

        def _below_thousand(num):
            if num == 0:
                return ''
            elif num < 20:
                return ones[num]
            elif num < 100:
                return tens[num // 10] + (('-' + ones[num % 10]) if num % 10 else '')
            else:
                rest = _below_thousand(num % 100)
                return ones[num // 100] + ' Hundred' + (' and ' + rest if rest else '')

        if n == 0:
            return 'Zero'
        parts = []
        crore = n // 10000000
        n %= 10000000
        lakh = n // 100000
        n %= 100000
        thousand = n // 1000
        n %= 1000
        remainder = n
        if crore:
            parts.append(_below_thousand(crore) + ' Crore')
        if lakh:
            parts.append(_below_thousand(lakh) + ' Lakh')
        if thousand:
            parts.append(_below_thousand(thousand) + ' Thousand')
        if remainder:
            parts.append(_below_thousand(remainder))
        return ' '.join(parts)

    words = _to_words(amount_int)
    formatted_num = _indian_commas(amount_int)
    return f"\u20b9{formatted_num}/- (Rupees {words} only)"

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
            "action_verb": "entered into a tenancy/rental agreement with",
            "subject_matter": "",
            "violation": "deficiency in service and unfair trade practice by unlawfully retaining the security deposit and/or violating the agreed tenancy terms",
            "impact": "causing financial loss and inconvenience to the Complainant"
        }
    elif domain == "product":
        return {
            "action_verb": "purchased goods/product from",
            "subject_matter": "",
            "violation": "manufacturing defect and deficiency in service",
            "impact": "causing financial loss and loss of utility of the product to the Complainant"
        }
    elif domain == "service":
        return {
            "action_verb": "availed the services of",
            "subject_matter": "",
            "violation": "deficiency in service and unfair trade practice",
            "impact": "causing disruption of services and financial loss to the Complainant"
        }
    else:
        return {
            "action_verb": "engaged in a transaction with",
            "subject_matter": "",
            "violation": "deficiency in service and unfair trade practice",
            "impact": "causing financial loss and inconvenience to the Complainant"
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
        # Clean up vague single-word inputs — expand them into proper structured relief
        vague = {'refund', 'full refund', 'compensation', 'money back', 'replace', 'replacement'}
        if user_relief.strip().lower() in vague and amount_str:
            relief_items.append(f"Direct the Opposite Party to refund/pay the disputed amount of {_format_amount(amount_str)} to the Complainant.")
            relief_items.append("Award compensation for the inconvenience and financial loss suffered by the Complainant, as this Hon'ble Commission deems appropriate.")
            relief_items.append("Award the cost of litigation to the Complainant.")
            relief_items.append("Award interest at the rate of 12% per annum on the disputed amount from the date of cause of action till realization.")
        else:
            relief_items.append(user_relief)
    else:
        # Contextual default — clean, realistic legal language
        if amount_str:
            relief_items.append(f"Direct the Opposite Party to refund/pay the disputed amount of {_format_amount(amount_str)} to the Complainant.")
            relief_items.append("Award compensation for the inconvenience and financial loss suffered by the Complainant, as this Hon'ble Commission deems appropriate.")
            relief_items.append("Award the cost of litigation to the Complainant.")
            relief_items.append("Award interest at the rate of 12% per annum on the disputed amount from the date of cause of action till realization.")
        else:
            relief_items.append("Direct the Opposite Party to resolve the grievance and provide appropriate redressal to the Complainant.")
            relief_items.append("Award compensation for the inconvenience and financial loss suffered, as deemed appropriate by this Hon'ble Commission.")
            relief_items.append("Award the cost of litigation to the Complainant.")

    relief_items.append("Pass such other and further orders as this Hon'ble Commission may deem fit and proper in the interest of justice.")

    # 4. Evidence Processing
    evidence_str = data.get("evidence", "").strip()
    evidence_list = []
    if evidence_str:
        # Simple split by comma or newline
        raw_evidence = re.split(r",|\n", evidence_str)
        evidence_list = [e.strip() for e in raw_evidence if e.strip() and e.strip().lower() != "none of these"]

    # 5. Derive city — prevent city == state duplication
    complainant_address = data.get("complainant_address", "").strip()
    company_address = data.get("company_address", "").strip()
    state_val = data.get("state", "").strip().upper()

    def _extract_city(address: str, state: str) -> str:
        if not address:
            return state.title() if state else ""
        parts = [p.strip() for p in address.replace("\n", ",").split(",") if p.strip()]
        # Walk backwards: skip parts that contain any digits (pin codes, house numbers at end)
        # and skip parts that match the state name
        for part in reversed(parts):
            if any(ch.isdigit() for ch in part):  # skip pin codes like '411005'
                continue
            if part.upper() == state.upper():  # skip state name itself
                continue
            return part.title()
        # Last resort: return state
        return state.title() if state else ""

    city = _extract_city(complainant_address, state_val)
    # If city == state (e.g., both are "Mumbai"), just show city once
    display_state = state_val if state_val.upper() != city.upper() else ""

    prayer_number = 7 if evidence_list else 6

    # 6. Build final context — all values are clean strings, no blanks
    context = {
        "today_date": datetime.now().strftime("%d %B %Y"),
        "year": datetime.now().strftime("%Y"),
        "case_strength": case_strength,

        # Location
        "city": city if city else (state_val.title() if state_val else "[City]"),
        "state": display_state,

        # User Data — fallback to bracketed placeholder rather than underscores
        "complainant_name": data.get("complainant_name", "").strip() or "[Complainant Name]",
        "complainant_address": complainant_address,   # empty string -> template hides the line
        "company_name": data.get("company_name", "").strip() or "[Opposite Party Name]",
        "company_address": company_address,           # empty string -> template hides the line

        # Facts
        "date_of_incident": data.get("date_of_incident", "").strip(),
        "problem_description": data.get("problem_description", "").strip()
            or "The details of the dispute are supported by annexed documents and shall be elaborated at the time of hearing.",
        "amount": amount_str,
        "amount_formatted": _format_amount(amount_str) if amount_str else "",

        # Domain specifics
        "action_verb": phrases["action_verb"],
        "subject_matter": phrases["subject_matter"],
        "violation": phrases["violation"],
        "impact": phrases["impact"],

        # Structure elements
        "relief_items": relief_items,
        "evidence_list": evidence_list,
        "prayer_number": prayer_number,

        # Jurisdiction
        "jurisdiction": data.get("jurisdiction", "DISTRICT"),
    }

    rendered_text = template.render(context)
    rendered_text = re.sub(r'\n{3,}', '\n\n', rendered_text).strip()
    return rendered_text, case_strength


def generate_pdf_base64(text_content: str) -> str:
    """Generate a PDF from plain text and return it as a Base64 string."""
    from reportlab.lib.enums import TA_RIGHT, TA_LEFT
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    
    # Register Unicode font
    font_path = os.path.join(os.path.dirname(__file__), "fonts", "DejaVuSans.ttf")
    if os.path.exists(font_path):
        pdfmetrics.registerFont(TTFont("DejaVu", font_path))
        font_family = "DejaVu"
    else:
        font_family = "Helvetica"
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=60,
        leftMargin=60,
        topMargin=60,
        bottomMargin=60
    )

    styles = getSampleStyleSheet()

    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontName=font_family,
        fontSize=10.5,
        leading=16,
        alignment=TA_JUSTIFY,
        spaceAfter=6
    )

    center_style = ParagraphStyle(
        'CustomCenter',
        parent=normal_style,
        alignment=TA_CENTER,
        fontName=font_family,
        fontSize=10.5,
        spaceAfter=4
    )

    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=normal_style,
        fontName=font_family,
        fontSize=10.5,
        alignment=TA_LEFT,
        spaceAfter=4,
        spaceBefore=8
    )

    right_style = ParagraphStyle(
        'CustomRight',
        parent=normal_style,
        alignment=TA_RIGHT,
        fontName=font_family,
        fontSize=10.5,
        spaceAfter=2
    )

    disclaimer_style = ParagraphStyle(
        'Disclaimer',
        parent=normal_style,
        fontName=font_family,
        fontSize=9,
        alignment=TA_JUSTIFY,
        spaceAfter=4
    )

    flowables = []

    paragraphs = re.split(r'\n\s*\n', text_content)

    for p in paragraphs:
        p = p.strip()
        if not p:
            continue

        # Separator line -> thin spacer
        if re.match(r'^-{10,}$', p):
            flowables.append(Spacer(1, 6))
            continue

        # Disclaimer block
        if p.startswith('LEGAL DISCLAIMER'):
            p = p.replace('\n', '<br/>')
            flowables.append(Paragraph(p, disclaimer_style))
            continue

        # Right-aligned signature block (lines with underscores or "Signature of")
        if '______' in p or p.strip().startswith('(Signature') or p.strip().startswith('Place:') or p.strip().startswith('Date:'):
            p = p.replace('\n', '<br/>')
            flowables.append(Paragraph(p, right_style))
            continue

        # Numbered section headings like "1. FACTS OF THE CASE:"
        if re.match(r'^\d+\.\s+[A-Z][A-Z\s/]+:', p.split('\n')[0]):
            lines = p.split('\n')
            heading_line = lines[0].replace('\n', '<br/>')
            flowables.append(Paragraph(heading_line, heading_style))
            if len(lines) > 1:
                body = '<br/>'.join(lines[1:])
                flowables.append(Paragraph(body, normal_style))
            continue

        # Fully uppercase short lines = centered titles
        first_line = p.split('\n')[0].strip()
        if first_line.isupper() and len(first_line) < 80:
            p = p.replace('\n', '<br/>')
            flowables.append(Paragraph(p, center_style))
            continue

        # VERIFICATION heading
        if p.strip() == 'VERIFICATION':
            flowables.append(Paragraph(p, center_style))
            continue

        # Normal paragraph
        p = p.replace('\n', '<br/>')
        flowables.append(Paragraph(p, normal_style))
        flowables.append(Spacer(1, 2))

    doc.build(flowables)

    pdf_bytes = buffer.getvalue()
    buffer.close()

    return base64.b64encode(pdf_bytes).decode('utf-8')


# ---------------------------------------------------------------------------
# All registered templates (maps doc_type key → human label)
# ---------------------------------------------------------------------------
VALID_TEMPLATES: dict[str, str] = {
    "complaint":                  "Consumer Complaint",
    "legal_notice":               "Legal Notice (Consumer)",
    "police_complaint":           "Police Complaint / FIR",
    "cybercrime_complaint":       "Cyber Crime Complaint",
    "property_legal_notice":      "Property Legal Notice",
    "tenant_notice":              "Tenant Legal Notice",
    "eviction_notice":            "Eviction Notice",
    "salary_recovery_notice":     "Salary Recovery Legal Notice",
    "wrongful_termination_notice":"Wrongful Termination Legal Notice",
    "general_legal_notice":       "General Legal Notice",
}


def generate_legal_document(doc_type: str, data: dict) -> dict:
    """
    Main entry point for document generation.
    Returns both raw text and base64 encoded PDF.
    Accepts any template registered in VALID_TEMPLATES.
    """
    if doc_type not in VALID_TEMPLATES:
        raise ValueError(
            f"Invalid doc_type '{doc_type}'. "
            f"Must be one of: {list(VALID_TEMPLATES.keys())}"
        )
        
    text_content, case_strength = render_document_text(doc_type, data)
    
    # Strict Output Validation
    if not text_content.strip():
        raise ValueError("Generated document is empty.")
    if "{{" in text_content or "}}" in text_content:
        raise ValueError("Generated document contains unresolved Jinja2 template placeholders.")
    if "[SYSTEM]" in text_content:
        raise ValueError("Generated document contains system debug text.")
        
    pdf_b64 = generate_pdf_base64(text_content)
    
    return {
        "text": text_content,
        "pdf_base64": pdf_b64,
        "case_strength": case_strength
    }


def extract_case_data(case) -> dict:
    """
    Extracts raw case data into a normalized dictionary for template variables.
    Used by both v1 and v2 generation pipelines.
    """
    import json
    
    if case.raw_data:
        try:
            raw = case.raw_data if isinstance(case.raw_data, dict) else json.loads(case.raw_data)
            return {
                "complainant_name": raw.get("complainant_name", case.complainant_name or "").strip(),
                "complainant_address": raw.get("complainant_address", "").strip(),
                "company_name": raw.get("company_name", case.company_name or "").strip(),
                "company_address": raw.get("company_address", "").strip(),
                "product_category": raw.get("product_category", raw.get("product", case.category or "")).strip(),
                "category": raw.get("product_category", raw.get("product", case.category or "")).strip(), # For v2 compat
                "amount": str(raw.get("amount", case.claim_amount or "")).strip(),
                "claim_amount": str(raw.get("amount", case.claim_amount or "")).strip(), # For v2 compat
                "date_of_incident": raw.get("date_of_incident", case.incident_date or "").strip(),
                "incident_date": raw.get("date_of_incident", case.incident_date or "").strip(), # For v2 compat
                "problem_description": raw.get("problem_description", case.description or "").strip(),
                "description": case.description or "",
                "evidence": raw.get("evidence", case.evidence or "").strip(),
                "relief_sought": raw.get("relief_sought", case.relief_sought or "").strip(),
                "jurisdiction": raw.get("jurisdiction", "DISTRICT").strip(),
                "state": raw.get("state_location", raw.get("state", case.location or "")).strip(),
                "location": raw.get("state_location", raw.get("state", case.location or "")).strip(), # For v2 compat
            }
        except (json.JSONDecodeError, AttributeError):
            pass

    return {
        "complainant_name": (case.complainant_name or "").strip(),
        "complainant_address": "",
        "company_name": (case.company_name or "").strip(),
        "company_address": "",
        "product_category": (case.category or "").strip(),
        "category": (case.category or "").strip(), # For v2 compat
        "amount": str(case.claim_amount) if case.claim_amount else "",
        "claim_amount": str(case.claim_amount) if case.claim_amount else "", # For v2 compat
        "date_of_incident": (case.incident_date or "").strip(),
        "incident_date": (case.incident_date or "").strip(), # For v2 compat
        "problem_description": (case.description or "").strip(),
        "description": case.description or "",
        "evidence": (case.evidence or "").strip(),
        "relief_sought": (case.relief_sought or "").strip(),
        "jurisdiction": "DISTRICT",
        "state": (case.location or "").strip(),
        "location": (case.location or "").strip(), # For v2 compat
    }
