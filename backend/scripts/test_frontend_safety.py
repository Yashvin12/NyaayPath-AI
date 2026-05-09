import asyncio
import uuid
import sys
import os

# Ensure backend root is in PYTHONPATH
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_chat_response_schema():
    print("\n============================================================")
    print("Testing Frontend Contract Safety")
    print("============================================================")
    
    session_id = str(uuid.uuid4())
    
    # 1. Intake turn
    print("\n[Turn 1] INTAKE Phase")
    resp1 = client.post("/api/chat", json={
        "message": "I bought a TV from Amazon and it broke in 2 days. They refuse to refund me.",
        "session_id": session_id
    })
    
    data1 = resp1.json()
    assert resp1.status_code == 200, f"Turn 1 failed: {data1}"
    assert data1["state"] == "INTAKE", "Expected INTAKE state"
    assert "reply" in data1
    assert "ui_hint" in data1
    assert data1["ui_hint"] == "ask_input"
    assert isinstance(data1["confidence"], float)
    assert isinstance(data1["sources"], list)
    assert isinstance(data1["collected_data"], dict)
    print("✅ INTAKE response is fully contract-compliant")

    # 2. Complete Intake to trigger Analysis
    print("\n[Turn 2] ANALYSIS Phase Trigger")
    resp2 = client.post("/api/chat", json={
        "message": "The amount was Rs 55,000. It happened on Jan 15th. I live in Mumbai. I want a full refund. I have the invoice and screenshots.",
        "session_id": session_id
    })
    
    data2 = resp2.json()
    assert resp2.status_code == 200, f"Turn 2 failed: {data2}"
    assert data2["state"] in ["INTAKE", "GUIDANCE", "ANALYSIS"], f"Invalid state: {data2['state']}"
    assert "reply" in data2
    assert "ui_hint" in data2
    assert "meta" in data2
    print(f"✅ Turn 2 response is fully contract-compliant (State: {data2['state']})")

    # 3. Guidance Turn
    print("\n[Turn 3] GUIDANCE Phase Check")
    resp3 = client.post("/api/chat", json={
        "message": "Can you explain the limitation period part again?",
        "session_id": session_id
    })
    
    data3 = resp3.json()
    assert resp3.status_code == 200, f"Turn 3 failed: {data3}"
    assert data3["state"] in ["INTAKE", "GUIDANCE", "ANALYSIS"], "Invalid state"
    assert "ui_hint" in data3
    print(f"✅ Turn 3 response is fully contract-compliant (State: {data3['state']})")
    
    # 4. Error Fallback Testing
    print("\n[Turn 4] Error Fallback Testing")
    # Simulate a malformed input that might break internal logic if not caught by Pydantic
    # (Pydantic catches type errors at endpoint level, but let's test a very long string)
    resp4 = client.post("/api/chat", json={
        "message": "A" * 5000, # Too long, should trigger validation error
        "session_id": session_id
    })
    
    if resp4.status_code == 422:
        print("✅ FastAPI correctly rejected oversized message")
    else:
        # If it somehow gets through, it should still be handled gracefully by backend/LLM
        data4 = resp4.json()
        assert "reply" in data4
        print("✅ Backend gracefully handled oversized message")

    print("\n============================================================")
    print("ALL FRONTEND INTEGRATION TESTS PASSED.")
    print("============================================================")

if __name__ == "__main__":
    test_chat_response_schema()
