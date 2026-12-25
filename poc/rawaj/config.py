"""Settings, read from the environment or poc/.env."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env", encoding="utf-8-sig")

DATA = ROOT / "data"
DB_PATH = Path(os.getenv("RAWAJ_DB", ROOT / "rawaj.sqlite"))
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
ANSWER_MODEL = os.getenv("ANSWER_MODEL", "openai/gpt-oss-120b").strip()
GATE_MODEL = os.getenv("GATE_MODEL", "openai/gpt-oss-20b").strip()
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", GATE_MODEL).strip()
EMBED_MODEL = os.getenv(
    "EMBED_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
).strip()

RECENT_TURNS = 6      # sent word for word
SUMMARY_AFTER = 10    # older turns are summarized only past this length
TOP_CANDIDATES = 20
TOP_RESULTS = 5
