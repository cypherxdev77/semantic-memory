import os
import sys

from dotenv import load_dotenv
from loguru import logger

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

BASE_DIR = os.path.dirname(__file__)

CHROMA_PATH = os.getenv("CHROMA_PATH", os.path.join(BASE_DIR, "data/chroma"))
MODEL_NAME = os.getenv("EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")
DEDUP_THRESHOLD = float(os.getenv("DEDUP_THRESHOLD", "0.92"))
CONTRADICTION_THRESHOLD = float(os.getenv("CONTRADICTION_THRESHOLD", "0.80"))
AUTO_TAG_ENABLED = os.getenv("AUTO_TAG_ENABLED", "true").lower() == "true"

DECAY_HALF_LIFE: dict[str, float] = {
    "technical_decision": 365.0,
    "architecture":       365.0,
    "preference":         180.0,
    "documentation":       90.0,
    "path_reference":      90.0,
    "bug":                 60.0,
    "feature":             60.0,
    "note":                30.0,
    "context":             14.0,
    "discussion":          30.0,
    "user":               180.0,
    "feedback":           180.0,
    "project":            365.0,
    "reference":           90.0,
}
DEFAULT_HALF_LIFE = 60.0

CWD_PROJECT_MAP: dict[str, str] = {
    "apex-nutrition":  "apex-nutrition",
    "disklens":        "disklens",
    "echo-cloud":      "echo-cloud",
    "echovoice":       "EchoVoice",
    "EchoVoice":       "EchoVoice",
    "mira":            "mira",
    "semantic-memory": "semantic-memory",
}

MEMORY_TYPES: set[str] = {
    "technical_decision", "bug", "feature", "context", "discussion",
    "preference", "documentation", "path_reference", "note", "architecture",
    "user", "feedback", "project", "reference",
    "todo", "intention",
}

RELATION_TYPES: set[str] = {
    "contradicts", "supersedes", "depends_on", "context_of", "related_to",
}

TODO_STATUSES: set[str] = {"open", "done", "cancelled"}
TODO_PRIORITIES: dict[int, str] = {1: "urgent", 2: "normal", 3: "low"}

DECAY_HALF_LIFE["todo"] = 30.0
DECAY_HALF_LIFE["intention"] = 14.0

# ── Logging ───────────────────────────────────────────────────────────────────

LOG_PATH = os.path.join(BASE_DIR, "logs", "server.log")
os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

logger.remove()
logger.add(
    sys.stderr,
    level="INFO",
    format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}",
)
logger.add(LOG_PATH, level="DEBUG", rotation="10 MB", retention=3, encoding="utf-8")
