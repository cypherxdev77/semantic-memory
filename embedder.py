from loguru import logger
from sentence_transformers import SentenceTransformer

from config import MODEL_NAME

logger.info(f"Chargement du modèle {MODEL_NAME}...")
_model = SentenceTransformer(MODEL_NAME)
logger.info("Modèle chargé.")


def embed(text: str) -> list[float]:
    return _model.encode(text, normalize_embeddings=True).tolist()
