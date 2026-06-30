<div align="center">

  # ⚖️ NyaayPath AI

  **Your Agentic AI Legal Navigator for the Indian Justice System**

  <p align="center">
    <a href="https://reactjs.org/"><img src="https://img.shields.io/badge/React_18-20232A?style=for-the-badge&logo=react&logoColor=61DAFB" alt="React"></a>
    <a href="https://vitejs.dev/"><img src="https://img.shields.io/badge/Vite-B73BFE?style=for-the-badge&logo=vite&logoColor=FFD62E" alt="Vite"></a>
    <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI"></a>
    <a href="https://www.postgresql.org/"><img src="https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL"></a>
    <a href="https://langchain.com/"><img src="https://img.shields.io/badge/LangGraph-121212?style=for-the-badge&logo=chainlink&logoColor=white" alt="LangGraph"></a>
    <a href="https://ai.google.dev/"><img src="https://img.shields.io/badge/Gemini-4285F4?style=for-the-badge&logo=google&logoColor=white" alt="Gemini"></a>
  </p>

  <p align="center">
    <i>Bridging the gap between complex legal jargon and the common citizen through advanced LLM agents, multi-provider AI routing, and a premium glassmorphic UI.</i>
  </p>

</div>

---

## 🌟 Overview

**NyaayPath AI** is an end-to-end, production-grade legal technology platform built to democratize access to justice in India. It transforms natural language complaints into fully structured legal procedures — automatically classifying case types, generating court-ready documents (Legal Notices, Consumer Complaints), and guiding users step-by-step through the Indian litigation process via an interactive Legal GPS.

The platform uses a **multi-LLM agent architecture** (Google Gemini as primary, Groq/LLaMA as speed fallback) orchestrated by **LangGraph**, backed by **PostgreSQL + pgvector** for semantic search over Indian legal data, and presented through a **premium dark-mode, glassmorphic React UI** powered by Framer Motion.

<br />

## ✨ Key Features

| Feature | Description | Status |
| :--- | :--- | :---: |
| 🤖 **Agentic Chat** | LangGraph-powered conversational agent that extracts facts, identifies legal merit, and streams responses in real-time. | 🟢 Live |
| 🧠 **AI Intake Classifier** | Automatically classifies the case type and legal forum from free-text description with confidence scoring and field auto-fill. | 🟢 Live |
| 📄 **Document Generation** | Instant, court-ready PDF generation for Legal Notices and Consumer Complaints via ReportLab + Jinja2 templates. | 🟢 Live |
| 🛡️ **Secure Authentication** | JWT-based auth with bcrypt password hashing, rate limiting (SlowAPI), and a freemium usage model. | 🟢 Live |
| 🧭 **Legal GPS** | Step-by-step interactive roadmap with persistent procedure tracking, guiding users through the litigation process. | 🟢 Live |
| 👤 **User Profile** | Full account management with case statistics, activity overview, and account settings. | 🟢 Live |
| 🗂️ **Case Management** | Glassmorphic bento-grid dashboard to track, open, draft documents for, and delete legal cases. | 🟢 Live |
| 📑 **Document Preview** | Rich in-browser document viewer with live preview and PDF download capability. | 🟢 Live |
| ⚡ **Redis Caching** | Redis-backed caching layer for LLM responses and session management. | 🟢 Live |
| 🌐 **i18n Ready** | Locale-based internationalization scaffolding for future multi-language support. | 🟡 Beta |

<br />

## 🏗️ Architecture

NyaayPath uses a decoupled architecture separating the AI processing backend from the dynamic frontend presentation layer.

```mermaid
graph TD
    classDef frontend fill:#313338,stroke:#6366F1,stroke-width:2px,color:#fff
    classDef backend fill:#1E1E1E,stroke:#10B981,stroke-width:2px,color:#fff
    classDef db fill:#0D1117,stroke:#3B82F6,stroke-width:2px,color:#fff
    classDef llm fill:#2C061F,stroke:#F59E0B,stroke-width:2px,color:#fff
    classDef cache fill:#1a1a2e,stroke:#EF4444,stroke-width:2px,color:#fff

    subgraph Client ["Client Tier (Vite + React 18)"]
        UI[React SPA]:::frontend
        Pages["Pages: Landing · Dashboard · Chat · Intake · LegalGPS · DocumentPreview · Profile"]:::frontend
    end

    subgraph API ["API Tier (FastAPI)"]
        Router[FastAPI Routers]:::backend
        Auth["Auth · Cases · Documents · Intake · Procedure · Tracking"]:::backend
        Middleware[JWT Verifier · SlowAPI Rate Limiter]:::backend
        UI -- HTTP/JSON --> Router
        Router --> Auth
        Router --> Middleware
    end

    subgraph AI ["Agent Tier (LangGraph)"]
        Orchestrator[StateGraph Orchestrator]:::llm
        Classifier[AI Case Classifier]:::llm
        Tools[pgvector RAG Retriever]:::llm
        DocGen[ReportLab + Jinja2 Doc Generator]:::llm
        Router -- Stream Async --> Orchestrator
        Router -- POST /classify --> Classifier
        Orchestrator --> Tools
        Orchestrator --> DocGen
    end

    subgraph LLMs ["LLM Providers"]
        Gemini[Google Gemini — Primary]:::llm
        Groq[Groq / LLaMA — Fallback]:::llm
        Orchestrator --> Gemini
        Orchestrator --> Groq
    end

    subgraph Data ["Data Tier"]
        PGDB[(PostgreSQL + pgvector)]:::db
        Cache[(Redis Cache)]:::cache
        Tools -- Vector Similarity --> PGDB
        Middleware -- CRUD --> PGDB
        Orchestrator -- Cache --> Cache
    end
```

<br />

## 📂 Project Structure

```
NyaayPath/
├── backend/
│   ├── app/
│   │   ├── agent/           # LangGraph agent nodes & state graph
│   │   ├── db/              # SQLAlchemy models & session management
│   │   ├── documents/       # ReportLab + Jinja2 document templates
│   │   ├── middleware/      # CORS, auth & rate-limit middleware
│   │   ├── models/          # ORM models
│   │   ├── routers/         # API route handlers
│   │   │   ├── auth.py               # Registration & login
│   │   │   ├── cases.py              # Case CRUD
│   │   │   ├── documents.py          # Document generation & preview
│   │   │   ├── intake_classifier.py  # AI case classification
│   │   │   ├── procedure.py          # Legal roadmap data
│   │   │   └── procedure_tracking.py # Step completion tracking
│   │   ├── schemas/         # Pydantic request/response schemas
│   │   ├── services/        # Business logic layer
│   │   ├── utils/           # Helpers & utilities
│   │   ├── workflows/       # LangGraph workflow definitions
│   │   └── main.py          # FastAPI app entrypoint
│   ├── legal_data/          # Indian legal corpus for RAG (pgvector)
│   ├── migrations/          # Alembic DB migrations
│   └── requirements.txt
│
└── frontend/
    ├── src/
    │   ├── components/
    │   │   ├── auth/        # AuthModal, login/signup forms
    │   │   ├── case/        # EditCaseModal, case card components
    │   │   ├── layout/      # Navbar, page layout wrappers
    │   │   ├── legalgps/    # Legal GPS step & tracker components
    │   │   └── ui/          # Shared UI primitives (IntakeSubmitter, etc.)
    │   ├── context/         # React context providers (auth, state)
    │   ├── hooks/           # Custom React hooks
    │   ├── locales/         # i18n locale files
    │   ├── pages/
    │   │   ├── Landing.jsx         # Marketing & hero page
    │   │   ├── Dashboard.jsx       # Case management bento grid
    │   │   ├── Intake.jsx          # AI-assisted case intake & classifier
    │   │   ├── Chat.jsx            # LangGraph streaming chat interface
    │   │   ├── LegalGPS.jsx        # Step-by-step legal roadmap
    │   │   ├── DocumentPreview.jsx # Document viewer & PDF download
    │   │   └── Profile.jsx         # User profile & account settings
    │   └── services/
    │       └── api.js              # Axios API client with JWT interceptors
    └── package.json
```

<br />

## 🚀 Getting Started

### Prerequisites
- **Python** 3.12+
- **Node.js** v18+
- **PostgreSQL** 14+ with the `pgvector` extension enabled
- **Redis** (for caching)
- API keys for **Google Gemini** and/or **Groq**

### 1. Clone the Repository
```bash
git clone https://github.com/Yashvin12/NyaayPath-AI.git
cd NyaayPath-AI
```

### 2. Backend Setup (FastAPI)

```bash
cd backend

# Create and activate a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate
# Mac / Linux
source venv/bin/activate

# Install all dependencies
pip install -r requirements.txt

# Apply database migrations
alembic upgrade head

# Start the development server
uvicorn app.main:app --reload --port 8000
```

> **Required:** Create a `.env` file in the `backend/` directory:
> ```env
> DATABASE_URL=postgresql://user:password@localhost:5432/nyaaypath
> JWT_SECRET_KEY=your-super-secret-key
> GOOGLE_API_KEY=your-gemini-api-key
> GROQ_API_KEY=your-groq-api-key
> REDIS_URL=redis://localhost:6379
> ```

### 3. Frontend Setup (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

> **Required:** Create a `.env` file in the `frontend/` directory:
> ```env
> VITE_API_URL=http://localhost:8000
> ```

The app will be available at **`http://localhost:5173`**.

<br />

## 🔒 Authentication & Freemium Model

NyaayPath uses **JWT-based authentication** with a freemium access gate:

1. **Register / Login** — Users create an account or sign in. A signed JWT is issued and stored client-side.
2. **Freemium Gate** — New users get **1 free case**. The `api.js` interceptor detects quota exhaustion and triggers the upgrade `AuthModal`.
3. **Secure Endpoints** — All case, document, and chat API endpoints require a valid `Authorization: Bearer <token>` header, verified by the FastAPI dependency injector.
4. **Rate Limiting** — SlowAPI enforces per-IP and per-user request limits to prevent abuse.

<br />

## 🎯 Supported Case Categories

### ✅ Fully Supported
| Category | Key Forums / Bodies |
| :--- | :--- |
| 🛒 Consumer Dispute | District Consumer Commission, State Commission, NCDRC |
| 🏠 Property Dispute | RERA Authority, Civil Court, High Court |
| ⚠️ Scam / Fraud | Police (FIR), Economic Offences Wing, Cybercrime Portal |
| 🖥️ Cybercrime | cybercrime.gov.in, Local Police, IT Act provisions |
| 🔑 Tenancy / Rental | Rent Control Court, Civil Court |

### 🟡 Beta — Coming Soon
`Employment / Labour` · `Banking / Financial` · `Insurance Claims` · `Medical Negligence` · `Education Dispute` · `Family & Succession` · `Government / RTI` · `Contract & Tort` · `Other`

<br />

## 📡 API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Register a new user |
| `POST` | `/api/auth/login` | Authenticate and receive a JWT |
| `GET` | `/api/cases` | List all cases for the authenticated user |
| `POST` | `/api/cases` | Create a new case |
| `DELETE` | `/api/cases/{id}` | Permanently delete a case |
| `POST` | `/api/chat` | Stream LangGraph agent responses |
| `POST` | `/api/intake/classify` | AI-classify a case from free-text input |
| `POST` | `/api/documents/generate` | Generate a court-ready legal document (PDF) |
| `GET` | `/api/procedure/{case_type}` | Fetch the litigation roadmap for a case type |
| `GET` | `/api/procedure-tracking/{case_id}` | Get step-completion status for a case |
| `POST` | `/api/procedure-tracking/{case_id}/step` | Update a step's completion status |

<br />

## 🎨 UI Design System

| Token | Value |
| :--- | :--- |
| **Framework** | React 18 + Vite, Vanilla CSS |
| **Animations** | Framer Motion — page transitions, chat bubbles, micro-interactions |
| **Theme** | Dark mode — `#050505` base · `orange-500` accent · `white/10` glass borders |
| **Typography** | Inter / DM Sans via Google Fonts |
| **Motifs** | Glassmorphic cards, cinematic video backgrounds, bento grids, animated status pills |

<br />

---

<div align="center">
  <p>Built with ❤️ for the citizens of India</p>
  <p>
    <a href="https://github.com/Yashvin12/NyaayPath-AI/issues">Report a Bug</a> ·
    <a href="https://github.com/Yashvin12/NyaayPath-AI/issues">Request a Feature</a>
  </p>
</div>
