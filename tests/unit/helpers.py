"""Doubles de test partagés (aucun réseau, aucun modèle)."""

from __future__ import annotations

import hashlib

import numpy as np
from numpy.typing import NDArray

from rag_chunking_lab.domain.document import ManifestEntry
from rag_chunking_lab.extraction.align import RawExtraction


class CharTokenizer:
    """Tokenizeur déterministe : un token par point de code Unicode."""

    def count(self, text: str) -> int:
        return len(text)


class WordTokenizer:
    """Tokenizeur déterministe : un token par mot (séparé par des espaces)."""

    def count(self, text: str) -> int:
        return len(text.split())


class HashEmbedder:
    """Embedder déterministe : vecteur normalisé dérivé du texte (test seul)."""

    def __init__(self, dim: int = 16) -> None:
        self.dim = dim

    def _vector(self, text: str) -> NDArray[np.float64]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        values = np.array([byte for byte in digest[: self.dim]], dtype=float)
        norm = float(np.linalg.norm(values))
        if norm <= 0.0:
            values = np.zeros(self.dim, dtype=float)
            values[0] = 1.0
        else:
            values = values / norm
        return values

    def encode_documents(self, texts: list[str]) -> NDArray[np.float64]:
        return np.stack([self._vector(text) for text in texts])

    def encode_queries(self, texts: list[str]) -> NDArray[np.float64]:
        return self.encode_documents(texts)


class IdentityExtractor:
    """Extracteur qui restitue le texte canonique tel quel (alignement parfait)."""

    def __init__(self, canonical: dict[tuple[str, str], str]) -> None:
        self._canonical = canonical

    def extract_raw(self, entry: ManifestEntry) -> RawExtraction:
        text = self._canonical[(entry.document_id, entry.version)]
        return RawExtraction(
            document_id=entry.document_id,
            version=entry.version,
            text=text,
            blocks=(),
        )
