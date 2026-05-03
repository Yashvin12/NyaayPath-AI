import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))

from app.documents.generator import render_document_text

data = {
    "product_category": "",
    "problem_description": "",
    "relief_sought": "",
    "amount": "",
    "date_of_incident": "",
    "company_name": "",
    "complainant_name": "",
    "complainant_address": "",
    "company_address": ""
}

text, strength = render_document_text("complaint", data)

with open("test_output.txt", "w", encoding="utf-8") as f:
    f.write(text)

print("Wrote to test_output.txt")
