import os
import base64
import re
from io import BytesIO
from datetime import datetime
from jinja2 import Environment, FileSystemLoader
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, HRFlowable, KeepTogether, PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib import colors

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
    """
    Generate a PDF from plain text and return it as a Base64 string.

    Handles the court-document plain-text format produced by both:
      - render_document_text() (Jinja2 templates, for legal notices etc.)
      - assemble_ai_draft_text() (AI draft faithful assembler)

    Formatting rules:
      - Fully UPPERCASE short lines → centred bold title
      - Lines matching numbered section pattern → bold left-aligned heading
      - Separator lines (---) → thin HR
      - Signature/place/date blocks → right-aligned
      - LEGAL DISCLAIMER → small italic justified
      - Everything else → justified body text
    """
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    # ── Font registration ────────────────────────────────────────────────────
    font_path = os.path.join(os.path.dirname(__file__), "fonts", "DejaVuSans.ttf")
    font_bold_path = os.path.join(os.path.dirname(__file__), "fonts", "DejaVuSans-Bold.ttf")
    if os.path.exists(font_path):
        pdfmetrics.registerFont(TTFont("DejaVu", font_path))
        font_family = "DejaVu"
    else:
        font_family = "Helvetica"
    if os.path.exists(font_bold_path):
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", font_bold_path))
        font_bold = "DejaVu-Bold"
    else:
        font_bold = "Helvetica-Bold"

    # ── Page number footer callback ───────────────────────────────────────────
    def _add_footer(canvas, doc):
        canvas.saveState()
        canvas.setFont(font_family, 8)
        canvas.setFillColorRGB(0.5, 0.5, 0.5)
        page_text = f"Page {doc.page}"
        canvas.drawCentredString(A4[0] / 2, 1.5 * cm, page_text)
        canvas.drawString(2 * cm, 1.5 * cm, "NyaayPath AI — For review purposes only")
        canvas.restoreState()

    # ── Document setup ────────────────────────────────────────────────────────
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2.2 * cm,
        leftMargin=2.2 * cm,
        topMargin=2.0 * cm,
        bottomMargin=2.2 * cm,
    )

    # ── Styles ────────────────────────────────────────────────────────────────
    normal_style = ParagraphStyle(
        'CustomNormal',
        fontName=font_family,
        fontSize=10.5,
        leading=17,
        alignment=TA_JUSTIFY,
        spaceAfter=7,
        spaceBefore=0,
    )
    center_style = ParagraphStyle(
        'CustomCenter',
        fontName=font_bold,
        fontSize=11,
        leading=16,
        alignment=TA_CENTER,
        spaceAfter=4,
        spaceBefore=4,
    )
    heading_style = ParagraphStyle(
        'CustomHeading',
        fontName=font_bold,
        fontSize=10.5,
        leading=16,
        alignment=TA_LEFT,
        spaceAfter=5,
        spaceBefore=12,
    )
    right_style = ParagraphStyle(
        'CustomRight',
        fontName=font_family,
        fontSize=10.5,
        leading=16,
        alignment=TA_RIGHT,
        spaceAfter=4,
    )
    disclaimer_style = ParagraphStyle(
        'Disclaimer',
        fontName=font_family,
        fontSize=8.5,
        leading=13,
        alignment=TA_JUSTIFY,
        spaceAfter=4,
        textColor=colors.HexColor('#666666'),
    )
    subheading_style = ParagraphStyle(
        'SubHeading',
        fontName=font_bold,
        fontSize=10,
        leading=15,
        alignment=TA_LEFT,
        spaceAfter=4,
        spaceBefore=6,
    )

    # ── Build flowables ───────────────────────────────────────────────────────
    flowables = []
    paragraphs = re.split(r'\n\s*\n', text_content)

    for p in paragraphs:
        p = p.strip()
        if not p:
            continue

        # Separator line → thin HR
        if re.match(r'^-{5,}$', p) or re.match(r'^={5,}$', p):
            flowables.append(Spacer(1, 4))
            flowables.append(HRFlowable(
                width="100%", thickness=0.5,
                color=colors.HexColor('#cccccc'), spaceAfter=4
            ))
            continue

        # Legal Disclaimer block → small grey text
        if p.startswith('LEGAL DISCLAIMER') or p.startswith('NOTE:'):
            flowables.append(Spacer(1, 8))
            flowables.append(HRFlowable(
                width="100%", thickness=0.4,
                color=colors.HexColor('#dddddd'), spaceAfter=6
            ))
            safe = p.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            safe = safe.replace('\n', '<br/>')
            flowables.append(Paragraph(safe, disclaimer_style))
            continue

        # Right-aligned signature/place/date block
        first_stripped = p.split('\n')[0].strip()
        if (
            '______' in p
            or first_stripped.startswith('(Signature')
            or first_stripped.startswith('Place:')
            or first_stripped.startswith('Date:')
        ):
            safe = p.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            safe = safe.replace('\n', '<br/>')
            flowables.append(Paragraph(safe, right_style))
            continue

        # Numbered section headings: "1. FACTS OF THE CASE:"  or "1.1  The..."
        # Main section heading (e.g. "1. FACTS OF THE CASE:")
        if re.match(r'^\d+\.\s+[A-Z][A-Z\s/():,—–-]{5,}', first_stripped):
            lines = p.split('\n')
            heading_text = lines[0].replace('&', '&amp;').replace('<', '&lt;')
            body_lines = lines[1:]
            block = [Paragraph(heading_text, heading_style)]
            if body_lines:
                body = ' '.join(l.strip() for l in body_lines if l.strip())
                safe_body = body.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                block.append(Paragraph(safe_body, normal_style))
            flowables.append(KeepTogether(block))
            continue

        # Sub-numbered lines: "1.1  The Complainant..."
        if re.match(r'^\d+\.\d+\s+', first_stripped):
            safe = p.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            safe = safe.replace('\n', ' ')
            flowables.append(Paragraph(safe, normal_style))
            continue

        # Fully uppercase short lines → centered bold title
        if first_stripped.isupper() and len(first_stripped) < 100 and '\n' not in p:
            safe = p.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            flowables.append(KeepTogether([
                Spacer(1, 4),
                Paragraph(safe, center_style),
                Spacer(1, 2),
            ]))
            continue

        # VERIFICATION heading (standalone word)
        if p.strip().upper() in ('VERIFICATION', 'PRAYER', 'ANNEXURES'):
            flowables.append(Paragraph(p.strip(), heading_style))
            continue

        # Lettered sub-items: "(a) ...", "(b) ..."
        if re.match(r'^\s*\([a-z]\)\s+', first_stripped):
            safe = p.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            safe = safe.replace('\n', ' ')
            flowables.append(Paragraph(safe, normal_style))
            continue

        # Normal paragraph
        safe = p.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        safe = safe.replace('\n', '<br/>')
        flowables.append(Paragraph(safe, normal_style))
        flowables.append(Spacer(1, 2))

    # ── Build PDF ─────────────────────────────────────────────────────────────
    doc.build(flowables, onFirstPage=_add_footer, onLaterPages=_add_footer)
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
    Main entry point for NON-AI template document generation.
    Returns both raw text and base64 encoded PDF.
    Accepts any template registered in VALID_TEMPLATES.

    NOTE: This function is for Jinja2-template-based documents ONLY:
    legal notices, eviction notices, police complaints, etc.
    For AI-drafted consumer complaints, use generate_ai_complaint_pdf() instead.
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


# ---------------------------------------------------------------------------
# AI Draft — Faithful Plain-Text Assembler
# ---------------------------------------------------------------------------
def assemble_ai_draft_text(draft_sections: dict) -> str:
    """
    Convert the 8-section AI draft dict into a formal court-document plain text.

    CRITICAL RULES:
    - NO template re-rendering
    - NO domain detection (_detect_domain is NOT called)
    - NO domain phrasing (_get_domain_phrasing is NOT called)
    - NO boilerplate injection
    - NO fallback clause insertion
    - The output is a FAITHFUL text representation of exactly what is in draft_sections

    This is the ONLY function that should be called when producing a PDF
    from an AI-generated complaint draft (draft_sections from Case DB).

    Args:
        draft_sections: The 8-section dict from the AI drafting pipeline.
                        Must contain: title, jurisdiction, parties, facts_of_case,
                        details_of_dispute, pre_litigation_efforts, cause_of_action,
                        jurisdiction_note, annexures, prayer, verification.

    Returns:
        str: A plain text string suitable for generate_pdf_base64().
    """
    today = datetime.now().strftime("%d %B %Y")
    year = datetime.now().strftime("%Y")

    # ── Extract all sections ──────────────────────────────────────────────────
    title = draft_sections.get("title", "Consumer Complaint")
    jurisdiction = draft_sections.get("jurisdiction", "District Consumer Disputes Redressal Commission")
    parties = draft_sections.get("parties", {})
    complainant = parties.get("complainant", "[Complainant]")
    opposite_party = parties.get("opposite_party", "[Opposite Party]")

    facts_of_case = (draft_sections.get("facts_of_case") or "").strip()
    details_of_dispute = (draft_sections.get("details_of_dispute") or "").strip()
    pre_litigation = (draft_sections.get("pre_litigation_efforts") or "").strip()
    cause_of_action = (draft_sections.get("cause_of_action") or "").strip()
    jurisdiction_note = (draft_sections.get("jurisdiction_note") or "").strip()
    verification = (draft_sections.get("verification") or "").strip()

    annexures = draft_sections.get("annexures", [])
    if not isinstance(annexures, list):
        annexures = [str(annexures)] if annexures else []

    prayer = draft_sections.get("prayer", [])
    if not isinstance(prayer, list):
        prayer = [str(prayer)] if prayer else []

    # ── Annexures block ───────────────────────────────────────────────────────
    annexure_lines = ""
    if annexures:
        items = "\n".join(f"   {ann}" for ann in annexures)
        annexure_lines = f"\n\nLIST OF ANNEXURES\n\n{items}"

    # ── Prayer block ─────────────────────────────────────────────────────────
    prayer_lines = ""
    if prayer:
        numbered = "\n".join(f"   {i+1}. {item}" for i, item in enumerate(prayer))
        prayer_lines = f"\n\nPRAYER\n\nIt is therefore most respectfully prayed that this Hon'ble Commission may be pleased to:\n\n{numbered}\n\n   Pass such other and further order(s) as this Hon'ble Commission may deem fit and proper in the facts and circumstances of the case."

    # ── Assemble full document ────────────────────────────────────────────────
    lines = [
        f"IN THE HON'BLE {jurisdiction.upper()}",
        "",
        f"CONSUMER COMPLAINT NO. _________ OF {year}",
        "",
        "IN THE MATTER OF:",
        "",
        f"{complainant}",
        "                                              ...COMPLAINANT",
        "",
        "      VERSUS",
        "",
        f"{opposite_party}",
        "                                              ...OPPOSITE PARTY",
        "",
        "---",
        "",
        title.upper(),
        "",
        "---",
        "",
        "1. FACTS OF THE CASE:",
        "",
        facts_of_case,
        "",
        "2. DETAILS OF DISPUTE / DEFICIENCY IN SERVICE:",
        "",
        details_of_dispute,
        "",
    ]

    if pre_litigation:
        lines += [
            "3. PRE-LITIGATION EFFORTS:",
            "",
            pre_litigation,
            "",
        ]
        section_num = 4
    else:
        section_num = 3

    if cause_of_action:
        lines += [
            f"{section_num}. CAUSE OF ACTION:",
            "",
            cause_of_action,
            "",
        ]
        section_num += 1

    if jurisdiction_note:
        lines += [
            f"{section_num}. JURISDICTION:",
            "",
            jurisdiction_note,
            "",
        ]
        section_num += 1

    if annexures:
        lines += [
            f"{section_num}. LIST OF ANNEXURES:",
            "",
        ]
        for ann in annexures:
            lines.append(f"   {ann}")
        lines.append("")
        section_num += 1

    if prayer:
        lines += [
            f"{section_num}. PRAYER:",
            "",
            "It is therefore most respectfully prayed that this Hon'ble Commission may be pleased to:",
            "",
        ]
        for i, item in enumerate(prayer):
            lines.append(f"   ({chr(97+i)}) {item}")
        lines.append("")
        section_num += 1

    lines += [
        "---",
        "",
        f"PLACE: {_extract_location_from_jurisdiction(jurisdiction)}",
        f"DATE:  {today}",
        "",
        "___________________________",
        "(Signature of Complainant)",
        f"{complainant}",
        "",
        "---",
        "",
        "VERIFICATION",
        "",
        verification or (
            f"I, {complainant}, the Complainant above named, do hereby solemnly verify that "
            f"the contents of the above complaint are true and correct to the best of my knowledge "
            f"and belief, that no part of it is false and nothing material has been concealed therefrom. "
            f"Verified on {today}."
        ),
        "",
        "___________________________",
        "(Signature of Complainant)",
        "",
        "---",
        "",
        "LEGAL DISCLAIMER: This document was generated by NyaayPath AI for drafting assistance "
        "purposes only. It does not constitute legal advice. Please review all sections with a "
        "qualified advocate before filing. NyaayPath is not responsible for the outcome of any "
        "legal proceedings.",
    ]

    text = "\n".join(lines)
    # Normalise excessive blank lines
    text = re.sub(r'\n{4,}', '\n\n\n', text).strip()
    return text


def _extract_location_from_jurisdiction(jurisdiction: str) -> str:
    """Extract a city/state hint from the commission name for the PLACE field."""
    # e.g. "District Consumer Disputes Redressal Commission, Mumbai"
    if "," in jurisdiction:
        return jurisdiction.split(",")[-1].strip()
    return "[City / State]"


def generate_ai_complaint_pdf(draft_sections: dict) -> dict:
    """
    Generate a faithful PDF from an AI-drafted complaint (draft_sections dict).

    This is the ONLY function the download route should call for doc_type='complaint'
    when draft_sections exists in the Case DB record.

    GUARANTEES:
    - No Jinja2 template rendering
    - No domain detection / boilerplate injection
    - Output identical to the UI preview in DocumentPreview.jsx
    - ₹ rendered correctly via DejaVu Unicode font
    - Page numbers in footer

    Args:
        draft_sections: The 8-section dict persisted in Case.draft_sections.

    Returns:
        dict with keys: text (str), pdf_base64 (str)

    Raises:
        ValueError: If draft_sections is empty or None.
    """
    if not draft_sections:
        raise ValueError("draft_sections is empty — cannot generate faithful PDF.")

    text = assemble_ai_draft_text(draft_sections)

    if not text.strip():
        raise ValueError("assemble_ai_draft_text() produced empty output.")

    pdf_b64 = generate_pdf_base64(text)

    return {
        "text": text,
        "pdf_base64": pdf_b64,
    }

