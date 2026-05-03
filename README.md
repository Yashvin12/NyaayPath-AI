<div align="center">
  <img src="https://img.icons8.com/color/96/000000/law.png" alt="NyaayPath Logo" />
  
  # ⚖️ NyaayPath AI
  
  **Your Agentic AI Legal Navigator for the Indian Justice System**
  
  <p align="center">
    <a href="https://reactjs.org/"><img src="https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB" alt="React"></a>
    <a href="https://vitejs.dev/"><img src="https://img.shields.io/badge/Vite-B73BFE?style=for-the-badge&logo=vite&logoColor=FFD62E" alt="Vite"></a>
    <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI"></a>
    <a href="https://www.postgresql.org/"><img src="https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL"></a>
    <a href="https://langchain.com/"><img src="https://img.shields.io/badge/LangChain-121212?style=for-the-badge&logo=chainlink&logoColor=white" alt="LangChain"></a>
  </p>
  
  <p align="center">
    <i>Bridging the gap between complex legal jargon and the common citizen through advanced LLM agents and glassmorphic UI design.</i>
  </p>
</div>

---

## 🌟 Overview

**NyaayPath AI** is an end-to-end, production-grade legal technology platform designed to democratize access to justice. By leveraging LangGraph, PostgreSQL vector embeddings, and a highly responsive React frontend, NyaayPath translates natural language complaints into actionable legal procedures, instantly generating formal legal documents like Consumer Complaints and Legal Notices.

<br />

## ✨ Key Features

| Feature | Description | Status |
| :--- | :--- | :---: |
| 🤖 **Agentic Chat** | LangGraph-powered conversational agent that extracts facts and identifies legal merit automatically. | 🟢 |
| 📄 **Document Generation** | Instant, court-ready PDF generation for Legal Notices and Consumer Complaints via ReportLab. | 🟢 |
| 🛡️ **Secure Authentication** | JWT-based, multi-tenant Auth system with a strict freemium usage gate (1 free case). | 🟢 |
| 🧭 **Legal GPS** | Step-by-step interactive roadmap guiding users through the bureaucratic litigation process. | 🟢 |
| 🎨 **Premium UI/UX** | Dark-mode, glassmorphic "Bento Box" dashboard powered by TailwindCSS and Framer Motion. | 🟢 |

<br />

## 🏗️ Architecture

NyaayPath utilizes a decoupled microservices-like architecture separating the AI processing backend from the dynamic frontend presentation layer.

```mermaid
graph TD
    %% Styling
    classDef frontend fill:#313338,stroke:#6366F1,stroke-width:2px,color:#fff
    classDef backend fill:#1E1E1E,stroke:#10B981,stroke-width:2px,color:#fff
    classDef db fill:#0D1117,stroke:#3B82F6,stroke-width:2px,color:#fff
    classDef llm fill:#2C061F,stroke:#F59E0B,stroke-width:2px,color:#fff

    subgraph Client [Client Tier]
        UI[Vite + React SPA]:::frontend
        UI -- HTTP / JSON --> AuthModal[Auth Modal & JWT State]:::frontend
    end

    subgraph API [API Tier - FastAPI]
        Router[FastAPI Routers]:::backend
        Deps[Deps & JWT Verifier]:::backend
        AuthModal -- POST /api/auth --> Router
        UI -- POST /api/chat --> Router
        Router --> Deps
    end

    subgraph AI [LangGraph Agent Tier]
        Orchestrator[StateGraph Orchestrator]:::llm
        Tools[RAG / Retriever Tools]:::llm
        Generator[ReportLab Doc Generator]:::llm
        Router -- Stream Async --> Orchestrator
        Orchestrator --> Tools
        Orchestrator --> Generator
    end

    subgraph Data [Data Tier]
        PGDB[(PostgreSQL + pgvector)]:::db
        Tools -- Vector Similarity --> PGDB
        Deps -- CRUD --> PGDB
    end
```

<br />

## 🚀 Getting Started

Follow these steps to run NyaayPath locally on your machine.

### 1. Clone the Repository
```bash
git clone https://github.com/your-username/NyaayPath-AI.git
cd NyaayPath-AI
```

### 2. Backend Setup (FastAPI)
The backend requires Python 3.12+ and PostgreSQL.

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# Mac/Linux
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run migrations to setup PostgreSQL schema
alembic upgrade head

# Start the server
uvicorn app.main:app --reload --port 8000
```
> **Note**: You must have a `.env` file in the `backend/` directory containing your `DATABASE_URL`, `JWT_SECRET_KEY`, and LLM API keys (e.g., `GOOGLE_API_KEY`, `GROQ_API_KEY`).

### 3. Frontend Setup (React/Vite)
The frontend requires Node.js v18+.

```bash
cd frontend
npm install

# Start the dev server
npm run dev
```
> **Note**: Ensure you have a `.env` file in the `frontend/` directory with `VITE_API_URL=http://localhost:8000`.

<br />

## 🔒 Authentication Flow (Freemium Model)

NyaayPath employs a "try-before-you-buy" onboarding pipeline:
1. **Anonymous Session**: A user arrives and interacts with the AI agent. A `session_id` is created locally.
2. **Freemium Gate**: The user completes their first case intake. If they attempt a second query, the `api.js` interceptor blocks the request and triggers the `AuthModal`.
3. **Data Handoff**: Upon registration (`POST /api/auth/register`), the backend queries the DB for any cases matching the `session_id` and permanently links them to the newly generated `user_id`.

<br />

## 🎨 UI Design System

* **Vibe**: Futuristic, Trustworthy, "Startup-Grade".
* **Color Palette**: Dark `zinc-950` backgrounds, `orange-500` accents for CTAs and highlights, and subtle `white/10` borders for structure.
* **Typography**: Clean sans-serif utilizing Inter/DM Sans for maximum readability of dense legal texts.
* **Micro-interactions**: Framer Motion is utilized heavily for page transitions, chat bubble animations, and modal popups.

<br />

---
<div align="center">
  <p>Built with ❤️ for the Hackathon</p>
</div>
