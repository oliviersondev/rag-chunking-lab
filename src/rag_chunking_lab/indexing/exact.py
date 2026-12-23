"""Oracle de recherche dense exacte en cosinus (T13).

Un classement déterministe sur NumPy sert de référence indépendante : filtre ACL
appliqué avant le top-K, scores cosinus sur vecteurs normalisés, égalités
départagées par l'identifiant métier (ordre stable). Qdrant (exact) est comparé
à cet oracle (voir ``experiments/``), avec une tolérance numérique documentée.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from rag_chunking_lab.domain.acl import AccessContext
from rag_chunking_lab.domain.chunk import Chunk
from rag_chunking_lab.domain.retrieval import Hit


def _normalize(vector: NDArray[np.float64]) -> NDArray[np.float64]:
    array = np.asarray(vector, dtype=np.float64)
    array = array.reshape(-1)
    norm = float(np.linalg.norm(array))
    if norm <= 0.0 or not np.isfinite(norm):
        return array
    return array / norm


class ExactIndex:
    """Index exact en mémoire, recherche cosinus avec filtre ACL préalable."""

    def __init__(self) -> None:
        self._chunks: list[Chunk] = []
        self._vectors: NDArray[np.float64] | None = None

    @property
    def size(self) -> int:
        return len(self._chunks)

    def build(self, chunks: list[Chunk], vectors: NDArray[np.float64]) -> None:
        array = np.asarray(vectors, dtype=np.float64)
        if len(chunks) != array.shape[0]:
            raise ValueError(
                f"Nombre de chunks ({len(chunks)}) différent du nombre de "
                f"vecteurs ({array.shape[0]})."
            )
        normalized = np.stack([_normalize(row) for row in array])
        self._vectors = normalized
        self._chunks = list(chunks)

    def search(
        self, query: NDArray[np.float64], k: int, access: AccessContext
    ) -> list[Hit]:
        if self._vectors is None or self._vectors.shape[0] == 0:
            return []
        query_vector = _normalize(query)

        allowed = [
            index
            for index, chunk in enumerate(self._chunks)
            if access.allows(chunk.classification)
        ]
        if not allowed:
            return []

        vectors = self._vectors[allowed]
        scores = vectors @ query_vector
        ranked = sorted(
            zip(scores, allowed),
            key=lambda pair: (-float(pair[0]), self._chunks[pair[1]].business_id),
        )

        hits: list[Hit] = []
        for rank, (score, index) in enumerate(ranked[:k], start=1):
            chunk = self._chunks[index]
            hits.append(
                Hit(
                    chunk_id=chunk.id,
                    rank=rank,
                    score=float(score),
                    document_id=chunk.document_id,
                    version=chunk.version,
                    classification=chunk.classification,
                    acl=chunk.acl,
                )
            )
        return hits
