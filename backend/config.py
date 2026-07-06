"""
Central configuration for the UDSM Student Support Assistant backend.

All settings are read from environment variables (see .env.example).
Nothing here is a secret by itself -- the actual API keys live only
in your local .env file, which is git-ignored.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# LLM provider settings
# ---------------------------------------------------------------------------
# "gemini" | "groq" | "openrouter" | "mock"
# "mock" needs no API key and no internet access -- it is used automatically
# whenever no key is configured, so the pipeline always runs end-to-end
# (useful for local demos, grading, and automated tests).
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock").lower()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.1-8b-instruct:free")

LLM_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT_SECONDS", "20"))
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "2"))

# ---------------------------------------------------------------------------
# Retrieval settings
# ---------------------------------------------------------------------------
KNOWLEDGE_BASE_DIR = Path(os.getenv("KNOWLEDGE_BASE_DIR", str(BASE_DIR / "data" / "knowledge_base")))
CHROMA_PERSIST_DIR = str(BASE_DIR / "data" / "chroma_db")
CHROMA_COLLECTION_NAME = "udsm_knowledge_base"

TOP_K_VECTOR = int(os.getenv("TOP_K_VECTOR", "5"))
TOP_K_BM25 = int(os.getenv("TOP_K_BM25", "5"))
TOP_K_FINAL = int(os.getenv("TOP_K_FINAL", "4"))

USE_RERANKER = os.getenv("USE_RERANKER", "false").lower() == "true"
RERANKER_MODEL = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")

CHUNK_SIZE_WORDS = int(os.getenv("CHUNK_SIZE_WORDS", "180"))
CHUNK_OVERLAP_WORDS = int(os.getenv("CHUNK_OVERLAP_WORDS", "40"))

# ---------------------------------------------------------------------------
# Memory settings
# ---------------------------------------------------------------------------
MAX_HISTORY_TURNS = int(os.getenv("MAX_HISTORY_TURNS", "6"))

# ---------------------------------------------------------------------------
# Server / CORS
# ---------------------------------------------------------------------------
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "app.log"
LOG_MAX_BYTES = 1_000_000
LOG_BACKUP_COUNT = 3
