"""
NyaayPath — Offline Agent Testing Script (Multi-turn & Edge Cases)

This script uses FastAPI's `TestClient` to test the LangGraph agent offline.
It simulates a multi-turn conversation with vague inputs to test the
new confidence scoring and error recovery mechanisms.
"""

from fastapi.testclient import TestClient
from app.main import app
import json

client = TestClient(app)
session_id = None

# A robust test sequence that includes a vague input to test error recovery
messages = [
    "Hi, I bought a phone from Flipkart.",                 # Turn 1: Partial valid info
    "I don't really know, maybe it's broken?",            # Turn 2: Vague input (should trigger low confidence/recovery)
    "The screen stopped working after 2 days.",           # Turn 3: Valid info
    "It cost Rs 15,000. It happened on 15 March 2025.",   # Turn 4: Multiple valid info
    "I live in Maharashtra and want a full refund.",      # Turn 5: Completing intake
    "I have the invoice and photos.",                     # Turn 6: Finishing up
]

def run_test():
    global session_id
    print("=" * 60)
    print("🚀 STARTING OFFLINE AGENT TEST (via TestClient)")
    print("=" * 60)

    for i, msg in enumerate(messages, 1):
        print(f"\n\n{'='*60}")
        print(f"TURN {i} — User: {msg}")
        print(f"{'='*60}")

        payload = {"message": msg}
        if session_id:
            payload["session_id"] = session_id

        # Execute request directly
        r = client.post("/api/chat", json=payload)

        if r.status_code != 200:
            print(f"❌ REQUEST FAILED (Status {r.status_code})")
            print(r.text)
            break

        data = r.json()
        session_id = data["session_id"]

        print(f"Conversation ID: {data.get('conversation_id')}")
        print(f"State         : {data.get('state')}")
        print(f"Confidence    : {data.get('confidence')}")
        print(f"Next Step     : {data.get('next_step')}")
        print(f"Model Used    : {data.get('model_used')}")
        print(f"Meta Info     : {data.get('meta')}")
        
        # Safely print the LLM response to avoid UnicodeEncodeError
        safe_response = data.get("reply", "").encode('utf-8', errors='replace').decode('utf-8')
        print(f"\n🤖 NyaayPath  : {safe_response}")

        # Check if we moved to analysis/guidance
        if data.get("analysis_result"):
            print(f"\n⚖️  Analysis Completed: {json.dumps(data['analysis_result'], indent=2)}")

        if data.get("sources"):
            print(f"\n📚 Sources Cited ({len(data['sources'])}):")
            for s in data['sources'][:2]:
                print(f"   - {s.get('title')} Sec {s.get('section')} (Score: {s.get('score', 0):.2f})")
                print(f"     Snippet: {s.get('snippet', '')}")

    print(f"\n{'='*60}")
    print("TEST COMPLETE")
    print(f"{'='*60}")

if __name__ == "__main__":
    run_test()
