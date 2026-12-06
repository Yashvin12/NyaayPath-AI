from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import os
from dotenv import load_dotenv

load_dotenv()

# We will use SQLite locally for development if no Postgres URL is provided
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./nyaaypath.db")

if not SQLALCHEMY_DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable is not set")

# Normalize postgres:// -> postgresql:// for providers like Render / Heroku
if SQLALCHEMY_DATABASE_URL.startswith("postgres://"):
    SQLALCHEMY_DATABASE_URL = SQLALCHEMY_DATABASE_URL.replace("postgres://", "postgresql://", 1)

if SQLALCHEMY_DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
    )
else:
    # Connection pooling tuned for hosted/serverless PostgreSQL (Neon, Supabase, Render)
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        pool_size=5,           # Stay well within free-tier connection limits
        max_overflow=10,       # Allow short bursts beyond pool_size
        pool_timeout=30,       # Seconds to wait for a connection before timing out
        pool_recycle=300,      # Recycle connections every 5 minutes to avoid stale SSL drops
        pool_pre_ping=True,    # Verify liveness before checkout (handles serverless scale-to-zero)
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
