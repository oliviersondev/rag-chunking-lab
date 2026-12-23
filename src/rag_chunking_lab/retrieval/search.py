"""Retrieval dense exact : recherche des top-K pour chaque question (T13)."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from rag_chunking_lab.domain.acl import AccessContext
from rag_chunking_lab.domain.retrieval import Hit
from rag_chunking_lab.indexing.exact import ExactIndex


def retrieve_all(
    index: ExactIndex,
    query_vectors: NDArray[np.float64],
    k: int,
    access: AccessContext,
) -> list[list[Hit]]:
    """Retourne les hits des top-K pour chaque vecteur de requête, dans l'ordre."""
    arrays = np.asarray(query_vectors, dtype=float)
    return [index.search(row, k, access) for row in arrays]
