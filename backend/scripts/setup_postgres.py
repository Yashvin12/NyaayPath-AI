import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "")

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

if not DATABASE_URL or "sqlite" in DATABASE_URL:
    print("Error: DATABASE_URL is either missing or pointing to SQLite.")
    print("Set DATABASE_URL in .env to a hosted PostgreSQL + pgvector URL (e.g. Neon, Supabase, or Render Postgres).")
    raise SystemExit(1)

print("Connecting to PostgreSQL database...")
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

try:
    with engine.connect() as conn:
        # pgvector extension MUST be enabled for LegalDocument Vector columns to work
        print("Enabling pgvector extension...")
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
        conn.commit()
        print("Success! pgvector is enabled.")
        print("Next steps:")
        print("  1. alembic upgrade head")
        print("  2. python scripts/ingest_docs.py")
except Exception as e:
    print(f"Failed to connect or enable pgvector: {e}")
    print("Verify your DATABASE_URL, SSL mode (e.g. ?sslmode=require), and that the database allows pgvector.")
    raise SystemExit(1)
