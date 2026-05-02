"""Quick test for the /api/search endpoint."""
import requests
import json

query = "Under what section can I complain about a defective phone?"
payload = {"query": query, "top_k": 3}

print(f"Query: {query}\n")

r = requests.post("http://127.0.0.1:8000/api/search", json=payload)
data = r.json()

print(f"Status: {r.status_code}")
print(f"Total results: {data['total_results']}\n")

for i, chunk in enumerate(data["results"], 1):
    print(f"--- Result {i} (relevance: {chunk['relevance_score']}) ---")
    print(f"Act: {chunk['act_name']}")
    print(f"Section: {chunk['section']}")
    print(f"Text preview: {chunk['chunk_text'][:250]}...")
    print()

print("=== Formatted Context (what the LLM would see) ===")
print(data["formatted_context"][:1000])
