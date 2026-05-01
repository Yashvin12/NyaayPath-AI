import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL or "sqlite" in DATABASE_URL:
    print("❌ Error: DATABASE_URL is either missing or pointing to SQLite.")
    print("Please add your AWS RDS PostgreSQL URL to the .env file.")
    exit(1)

print(f"Connecting to AWS RDS Database...")
engine = create_engine(DATABASE_URL)

try:
    with engine.connect() as conn:
        # pgvector extension MUST be enabled for our Vector columns to work
        print("Enabling pgvector extension...")
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
        conn.commit()
        print("Success! pgvector is enabled.")
        
except Exception as e:
    print(f"Failed to connect or enable pgvector: {e}")
    print("Make sure your AWS RDS instance is 'Available' and Public Access is set to Yes.")
