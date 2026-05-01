<p align="center">
  <h1 align="center">⚖️ NyaayPath — AI Legal Navigator for India</h1>
  <p align="center">
    <em>Democratizing access to consumer justice through AI-powered legal guidance</em>
  </p>
  <p align="center">
    <img src="https://img.shields.io/badge/Python-3.12-blue?logo=python" alt="Python">
    <img src="https://img.shields.io/badge/FastAPI-0.100+-green?logo=fastapi" alt="FastAPI">
    <img src="https://img.shields.io/badge/React-18-blue?logo=react" alt="React">
    <img src="https://img.shields.io/badge/PostgreSQL-pgvector-blue?logo=postgresql" alt="PostgreSQL">
    <img src="https://img.shields.io/badge/AI-Google%20Gemini-orange?logo=google" alt="Gemini">
    <img src="https://img.shields.io/badge/License-MIT-yellow" alt="License">
  </p>
</p>

---

## The Problem

> _"My friend's mother bought a washing machine for ₹28,000. It stopped working in 3 weeks. The company refused a refund. She went to a lawyer — fee was ₹15,000. She gave up. The company won by default."_

**92% of civil legal problems in India receive no professional help.** The average lawyer costs ₹10,000+ for a simple consumer complaint. NyaayPath bridges this justice gap.

---

## What NyaayPath Does

NyaayPath is a **production-grade AI legal navigator** that helps Indian citizens handle consumer disputes without needing an expensive lawyer. It provides:

| Feature | Description |
|---------|-------------|
| **AI Legal Chat** | Ask questions about consumer rights, get answers citing the actual law |
| **Smart Intake** | Conversational case analysis — identifies applicable laws, jurisdiction, and deadlines |
| **Document Generation** | Auto-generates consumer complaints and legal notices in proper court format |
| **Legal GPS** | Step-by-step procedure guide from sending a legal notice to filing on eDaakhil |
| **Multilingual** | English-first processing with Hindi content filtering (Bhashini planned for 9 languages) |

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    CHANNEL LAYER                         │
│  React PWA (Vite)  │  WhatsApp (Twilio)  │  REST API   │
└──────────┬──────────┴─────────┬───────────┴──────┬──────┘
           │                    │                   │
           ▼                    ▼                   ▼
┌─────────────────────────────────────────────────────────┐
│                  API GATEWAY (FastAPI)                    │
│  Auth │ Rate Limit │ Session Mgmt │ Input Validation     │
│  Endpoints: /chat, /intake, /document, /procedure        │
└──────────────────────┬──────────────────────────────────┘
                       │
           ┌───────────┼───────────┐
           ▼           ▼           ▼
 ┌────────────┐ ┌─────────────┐ ┌──────────────┐
 │ Language    │ │ AI ENGINE   │ │ DOC GENERATOR│
 │ Detection  │ │ LangGraph   │ │ Jinja2+PDF   │
 │ & Filter   │ │ Agent Flow  │ │ ReportLab    │
 └────────────┘ └──────┬──────┘ └──────────────┘
                       │
               ┌───────┼───────┐
               ▼       ▼       ▼
        ┌─────────┐┌────────┐┌──────────┐
        │pgvector ││Gemini  ││PostgreSQL│
        │Vectors  ││LLM     ││Cases,    │
        │(768-dim)││Flash   ││Users     │
        └─────────┘└────────┘└──────────┘
```

### RAG Pipeline (How the AI "Knows" the Law)

1. Legal PDFs are read and split into 1000-character chunks
2. Non-English (Hindi) chunks are **detected and dropped** to prevent duplication
3. Each English chunk is embedded into a 768-dimension vector using `gemini-embedding-001`
4. Vectors are stored in PostgreSQL via `pgvector`
5. At query time, the user's question is vectorized and matched against stored law chunks
6. Top matches + user question are sent to Gemini Flash for a cited, accurate answer

---

## Tech Stack

| Layer | Technology | Why |
|-------|-----------|-----|
| **Backend** | FastAPI (Python 3.12) | Async, typed, auto-documented |
| **Database** | AWS RDS PostgreSQL + pgvector | Vector search without a third-party DB |
| **AI Embeddings** | Google `gemini-embedding-001` (768-dim) | Free tier, supports MRL truncation |
| **AI LLM** | Google Gemini 1.5 Flash | Low latency, cost-effective |
| **Orchestration** | LangGraph (planned) | Multi-turn agent state machine |
| **Frontend** | React + Vite | PWA, mobile-first |
| **ORM** | SQLAlchemy + Alembic | Type-safe models with migration management |

---

## Project Structure

```
nyaaypath/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI app + CORS
│   │   ├── db/
│   │   │   └── database.py        # SQLAlchemy engine, session, Base
│   │   ├── models/
│   │   │   ├── __init__.py        # Model registry for Alembic
│   │   │   ├── user.py            # User (phone, email, language pref)
│   │   │   ├── case.py            # Case (intake/analysis JSON, status)
│   │   │   ├── conversation.py    # Chat history (role, content, metadata)
│   │   │   └── legal_document.py  # Law chunks + 768-dim pgvector embeddings
│   │   ├── services/
│   │   │   ├── retrieval_service.py  # Vector similarity search (RAG retrieval)
│   │   │   └── ai_service.py         # Gemini LLM response generation
│   │   ├── schemas/
│   │   │   └── chat.py            # Pydantic request/response models
│   │   └── utils/
│   │       └── language_utils.py  # Language detection + embedding validation
│   ├── scripts/
│   │   ├── setup_postgres.py      # Enable pgvector extension on AWS RDS
│   │   └── ingest_docs.py         # Full RAG pipeline: PDF → chunks → embeddings → DB
│   ├── legal_data/
│   │   └── raw_docs/              # Source legal documents (PDF/TXT/JSON)
│   ├── migrations/                # Alembic migration history
│   ├── requirements.txt
│   ├── alembic.ini
│   └── .env.example
└── frontend/                      # React + Vite (in progress)
    ├── src/
    ├── package.json
    └── vite.config.js
```

---

## Getting Started

### Prerequisites

- Python 3.12+
- PostgreSQL (AWS RDS or local) with `pgvector` extension
- Google AI API key ([Get one free](https://aistudio.google.com/))

### 1. Clone & Setup

```bash
git clone https://github.com/your-repo/nyaaypath.git
cd nyaaypath/backend

# Create virtual environment
python -m venv venv
source venv/Scripts/activate   # Git Bash (Windows)
# OR
.\venv\Scripts\Activate.ps1    # PowerShell

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your actual values:
#   DATABASE_URL=postgresql://user:pass@host:5432/dbname
#   GOOGLE_API_KEY=AIzaSy...
```

### 3. Initialize Database

```bash
# Enable pgvector on your PostgreSQL instance
python scripts/setup_postgres.py

# Run migrations to create all tables
alembic upgrade head
```

### 4. Ingest Legal Documents

Place PDF/TXT/JSON files in `backend/legal_data/raw_docs/`, then:

```bash
python scripts/ingest_docs.py
```

The script will:
- Extract text from each file
- Split into 1000-char chunks with 200-char overlap
- Auto-detect language per chunk (drops non-English)
- Generate 768-dim embeddings via Google Gemini
- Store in PostgreSQL with batch commits and retry logic

### 5. Run the Server

```bash
uvicorn app.main:app --reload
```

API available at `http://localhost:8000` | Docs at `http://localhost:8000/docs`

---

## Legal Data Sources

| Document | Status | Content |
|----------|--------|---------|
| Consumer Protection Act, 2019 | ✅ Ingested | 107 sections, definitions, rights |
| Consumer Commission Rules, 2020 | ✅ Ingested | Filing procedures, fees, commission structure |
| Consumer Protection Regulations, 2020 | ✅ Ingested | Case handling, timelines, appeals |
| eDaakhil Guide | ✅ Ingested | Step-by-step online filing workflow |
| Sample Consumer Cases | ✅ Ingested | Real complaint patterns and judgments |

**Ingestion stats:** 234 English chunks stored, 61 Hindi duplicates dropped.

---

## Safety & Legal Compliance

NyaayPath provides **legal information**, NOT legal advice.

| ✅ We Do This | ❌ We Don't Do This |
|---|---|
| "Section 35 of CPA 2019 allows filing complaints" | "You should definitely file a complaint" |
| "The limitation period is 2 years" | "You will win this case" |
| "Here's how eDaakhil works" | "This is a strong case, don't settle" |

Every AI response includes a disclaimer that this is informational guidance only.

---

## Roadmap

| Phase | Timeline | Features |
|-------|----------|----------|
| **Phase 1** ✅ | Week 1–2 | Monorepo, AWS RDS, pgvector, data ingestion |
| **Phase 2** 🔄 | Week 3–4 | RAG retrieval, AI chat endpoint, prompt engineering |
| **Phase 3** | Week 5–6 | LangGraph agent, conversational intake, case analysis |
| **Phase 4** | Week 7–8 | Document generation (complaints, legal notices as PDF) |
| **Phase 5** | Week 9–10 | Procedure navigator ("Legal GPS"), eDaakhil integration |
| **Phase 6** | Week 11–12 | React frontend, multilingual (Bhashini), demo & deploy |

---

## Business Model

| Tier | Price | Features |
|------|-------|----------|
| **Free** | ₹0 | Issue identification, basic procedure guide, limitation check |
| **Standard** | ₹199/case | Full complaint PDF, legal notice generation |
| **Premium** | ₹499/case | Court prep guide, multiple drafts, deadline reminders |

**Target:** ₹20L/month at 10K cases/month

---

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## License

This project is licensed under the MIT License.

---

<p align="center">
  <strong>⚖️ "We're not replacing lawyers. We're the GPS that tells people the road exists."</strong>
</p>
