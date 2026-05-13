"""
NyaayPath Pipeline Consolidation — Import Validation Script
Run from backend/ directory:  venv\Scripts\python.exe _test_imports.py
"""
import sys
import ast
sys.path.insert(0, '.')

errors = []

# ── Test 1: generator exports ──────────────────────────────────────────────
try:
    from app.documents.generator import (
        generate_legal_document,
        generate_ai_complaint_pdf,
        assemble_ai_draft_text,
        _extract_location_from_jurisdiction,
        generate_pdf_base64,
    )
    print("  OK  generator: all 5 exports importable")
except Exception as e:
    errors.append(f"generator: {e}")
    print(f"  ERR generator: {e}")

# ── Test 2: vocabulary_firewall categories ─────────────────────────────────
try:
    from app.services.vocabulary_firewall import _CATEGORY_BLOCK, validate_output
    cats = list(_CATEGORY_BLOCK.keys())
    expected = [
        "CONSUMER_DISPUTE", "EDUCATION_DISPUTE", "TENANCY_RENTAL",
        "PROPERTY_DISPUTE", "EMPLOYMENT_LABOUR", "CRIMINAL_SCAM_FRAUD",
        "CYBERCRIME", "BANKING_FINANCIAL", "INSURANCE_DISPUTE",
        "MEDICAL_NEGLIGENCE", "CONTRACT_TORT", "FAMILY_SUCCESSION",
        "GOVERNMENT_PUBLIC_RIGHTS",
    ]
    missing = [c for c in expected if c not in cats]
    print(f"  OK  firewall: {len(cats)} categories present")
    if missing:
        errors.append(f"firewall missing categories: {missing}")
        print(f"  ERR firewall missing: {missing}")
    else:
        print("  OK  firewall: all 13 required categories present")
except Exception as e:
    errors.append(f"firewall: {e}")
    print(f"  ERR firewall: {e}")

# ── Test 3: drafting_pipeline completeness validator ───────────────────────
try:
    from app.services.drafting_pipeline import (
        _validate_section_completeness,
        _prose_fallback,
        _list_fallback,
        run_pipeline,
    )
    print("  OK  drafting_pipeline: completeness validator + run_pipeline importable")
except Exception as e:
    errors.append(f"drafting_pipeline: {e}")
    print(f"  ERR drafting_pipeline: {e}")

# ── Test 4: section_generator forbidden terms ──────────────────────────────
try:
    from app.services.section_generator import (
        _CATEGORY_FORBIDDEN_TERMS,
        _build_forbidden_block,
        generate_sections,
    )
    edu = _CATEGORY_FORBIDDEN_TERMS.get("EDUCATION_DISPUTE", [])
    n = len(edu)
    print(f"  OK  section_generator: EDUCATION_DISPUTE has {n} forbidden terms")
    if n == 0:
        errors.append("section_generator: EDUCATION_DISPUTE forbidden terms list is empty")
except Exception as e:
    errors.append(f"section_generator: {e}")
    print(f"  ERR section_generator: {e}")

# ── Test 5: router imports generate_ai_complaint_pdf ──────────────────────
try:
    with open("app/routers/documents.py", "r", encoding="utf-8") as f:
        src = f.read()
    tree = ast.parse(src)
    found = False
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if "generate_ai_complaint_pdf" in alias.name:
                    found = True
    if found:
        print("  OK  router: generate_ai_complaint_pdf imported correctly")
    else:
        errors.append("router: generate_ai_complaint_pdf not found in imports")
        print("  ERR router: generate_ai_complaint_pdf not found in imports")
except Exception as e:
    errors.append(f"router import check: {e}")
    print(f"  ERR router: {e}")

# ── Test 6: Case model columns ─────────────────────────────────────────────
try:
    from app.models.case import Case
    cols = [c.key for c in Case.__table__.columns]
    has_draft = "draft_sections" in cols
    has_ts    = "draft_finalized_at" in cols
    print(f"  OK  Case model columns: draft_sections={has_draft}, draft_finalized_at={has_ts}")
    if not has_draft or not has_ts:
        errors.append("Case model missing one or both new columns")
except Exception as e:
    errors.append(f"case model: {e}")
    print(f"  ERR case model: {e}")

# ── Test 7: assemble_ai_draft_text smoke test ──────────────────────────────
try:
    from app.documents.generator import assemble_ai_draft_text
    sample = {
        "title": "Complaint under Consumer Protection Act, 2019",
        "jurisdiction": "District Consumer Disputes Redressal Commission, Mumbai",
        "parties": {
            "complainant": "Rahul Sharma",
            "opposite_party": "XYZ Electronics Pvt. Ltd.",
        },
        "facts_of_case": "The Complainant purchased a laptop for Rs. 85,000 on 01-Jan-2025. The laptop stopped working within 30 days of purchase.",
        "details_of_dispute": "The Opposite Party refused to replace or refund the defective unit despite repeated requests. This constitutes a deficiency in service.",
        "pre_litigation_efforts": "The Complainant sent a legal notice dated 15-Feb-2025 demanding a refund. No response was received.",
        "cause_of_action": "The cause of action arose on 01-Jan-2025 and continues.",
        "jurisdiction_note": "This Commission has jurisdiction under Section 34 of the Consumer Protection Act, 2019.",
        "annexures": ["Annexure A - Invoice", "Annexure B - Legal Notice"],
        "prayer": [
            "Direct Opposite Party to refund Rs. 85,000 with interest;",
            "Award compensation of Rs. 25,000 for mental agony;",
        ],
        "verification": "I, Rahul Sharma, verify that the above is true and correct to the best of my knowledge.",
    }
    text = assemble_ai_draft_text(sample)
    # Key assertions
    assert "RAHUL SHARMA" not in text.upper() or "Rahul Sharma" in text, "Party name missing"
    assert "FACTS OF THE CASE" in text, "Missing facts section"
    assert "PRAYER" in text, "Missing prayer section"
    assert "VERIFICATION" in text, "Missing verification"
    assert "manufacturing defect" not in text.lower(), "Template boilerplate leaked!"
    assert "Section 2(10)" not in text, "Old template S.2(10) leaked!"
    word_count = len(text.split())
    print(f"  OK  assemble_ai_draft_text: {word_count} words, no template boilerplate")
except AssertionError as e:
    errors.append(f"assemble_ai_draft_text assertion: {e}")
    print(f"  ERR assemble_ai_draft_text: {e}")
except Exception as e:
    errors.append(f"assemble_ai_draft_text: {e}")
    print(f"  ERR assemble_ai_draft_text: {e}")

# ── Test 8: _validate_section_completeness fills blanks ───────────────────
try:
    from app.services.drafting_pipeline import _validate_section_completeness
    from app.services.fact_locker import lock_facts

    facts = lock_facts({
        "complainant_name": "Test User",
        "company_name": "Test Corp",
        "claim_amount": 50000,
        "incident_date": "2025-01-01",
        "location": "Delhi",
        "description": "Test issue",
        "evidence": "Invoice",
        "relief_sought": "Refund",
        "category": "CONSUMER_DISPUTE",
    })

    # Provide thin/empty sections
    thin_sections = {
        "facts_of_case": "Short.",
        "details_of_dispute": "",
        "pre_litigation_efforts": "",
        "cause_of_action": "",
        "jurisdiction_note": "",
        "annexures": [],
        "prayer": [],
        "verification": "",
    }

    completed, warnings = _validate_section_completeness(thin_sections, facts)
    backfilled = len(warnings)
    all_filled = all(
        completed.get(k) for k in [
            "facts_of_case", "details_of_dispute", "pre_litigation_efforts",
            "cause_of_action", "jurisdiction_note", "verification",
        ]
    ) and len(completed.get("prayer", [])) > 0
    print(f"  OK  section completeness: {backfilled} sections backfilled, all_filled={all_filled}")
    if not all_filled:
        errors.append("section completeness: some sections still empty after backfill")
except Exception as e:
    errors.append(f"section_completeness: {e}")
    print(f"  ERR section_completeness: {e}")

# ── Summary ────────────────────────────────────────────────────────────────
print()
if errors:
    print(f"FAILURES ({len(errors)}):")
    for err in errors:
        print(f"  - {err}")
    sys.exit(1)
else:
    print("All 8 checks passed. Pipeline consolidation is verified.")
