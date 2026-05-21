import chromadb
from chromadb.config import Settings

from config import CHROMA_PATH

_client = chromadb.PersistentClient(
    path=CHROMA_PATH,
    settings=Settings(anonymized_telemetry=False),
)

collection = _client.get_or_create_collection(
    name="memories",
    metadata={"hnsw:space": "cosine"},
)

projects_collection = _client.get_or_create_collection(
    name="projects",
    metadata={"hnsw:space": "cosine"},
)
