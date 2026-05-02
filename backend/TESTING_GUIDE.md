# NyaayPath Testing Guide

This guide explains how to properly test the NyaayPath FastAPI backend, including the LangGraph agent and RAG pipeline.

## 1. The Offline Agent Test (Recommended)
You no longer need to start the live `uvicorn` server to test the AI. Instead, use the `TestClient` script. This is highly recommended because it is faster and completely immune to "address already in use" port conflicts.

**How to run it:**
1. Open a terminal inside the `backend` folder.
2. Ensure your virtual environment is active.
3. Run the following command:
```bash
python -m scripts.test_chat
```
This script will bypass network sockets, load the FastAPI app directly into memory, simulate a user asking about a defective product, and print the resulting LangGraph phase and LLM response.

## 2. Resolving Port 8000 Conflicts (The "Zombie" Killer)
If you are developing the React frontend and actually *need* the live server running, you must run:
```bash
uvicorn app.main:app --reload
```
Sometimes, when you stop the server, Windows keeps a hidden "zombie" process running on port 8000. When you try to restart the server, you will see `[Errno 10048] address already in use`.

**How to fix it:**
Run the custom port-killer utility we built:
```bash
python scripts/kill_port.py
```
*(You can also specify a custom port: `python scripts/kill_port.py 8080`)*

The script will scan `netstat`, find the hidden process holding port 8000, and forcefully terminate it using `taskkill`. You can then immediately start your server again.

## 3. Best Practices
- **Developing the LangGraph logic?** Use `scripts/test_chat.py`. You can edit `test_chat.py` to change the `payload` to test different conversational flows (e.g., answering follow-up questions or providing amounts).
- **Developing the Frontend?** Run the live server (`uvicorn`) and leave it running. If it crashes, run `kill_port.py` before restarting it.
