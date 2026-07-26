"""
PRAJÑĀ — Configuration
Loads environment variables for database connections and API keys.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# ─── Neo4j ───
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "prajna2026")

# ─── PostgreSQL ───
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
POSTGRES_DB = os.getenv("POSTGRES_DB", "prajna")
POSTGRES_USER = os.getenv("POSTGRES_USER", "prajna")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "prajna2026")
POSTGRES_URL = f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"

# ─── Gemini API ───
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# ─── App ───
APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = int(os.getenv("APP_PORT", "8000"))
DEBUG = os.getenv("DEBUG", "true").lower() == "true"

# ─── Data paths ───
SYNTHETIC_DATA_DIR = PROJECT_ROOT / "synthetic_data"
SEED_DATA_DIR = PROJECT_ROOT / "data" / "seed"
VECTOR_INDEX_DIR = PROJECT_ROOT / "data" / "vector_index"
