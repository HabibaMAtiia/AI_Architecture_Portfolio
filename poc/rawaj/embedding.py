"""Embedding service: one pinned model for documents, products and questions."""
import hashlib
import re

import numpy as np

from . import config


class EmbeddingService:
    def __init__(self, model: str | None = None):
        self.model = model or config.EMBED_MODEL
        self._engine = None

    def embed(self, texts: list[str]) -> np.ndarray:
        if self.model == "hash-test":
            vectors = np.array([_hash_vector(t) for t in texts], dtype=np.float32)
        else:
            if self._engine is None:
                from fastembed import TextEmbedding
                self._engine = TextEmbedding(self.model)
            vectors = np.array(list(self._engine.embed(texts)), dtype=np.float32)
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        return vectors / np.where(norms == 0, 1, norms)


def _hash_vector(text: str, size: int = 512) -> np.ndarray:
    """Word hashing, used by the offline tests only. It has no notion of meaning."""
    v = np.zeros(size)
    for word in re.findall(r"\w+", text.lower()):
        v[int(hashlib.md5(word[:5].encode()).hexdigest(), 16) % size] += 1
    return v
