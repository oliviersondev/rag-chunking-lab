"""Tests de l'oracle de recherche exacte (T13)."""

from __future__ import annotations

import numpy as np

from rag_chunking_lab.domain.acl import AccessContext, Classification
from rag_chunking_lab.domain.chunk import Chunk
from rag_chunking_lab.indexing.exact import ExactIndex


def _chunk(
    business_id: str,
    classification: Classification = Classification.INTERNAL,
) -> Chunk:
    return Chunk(
        id=f"id-{business_id}",
        business_id=business_id,
        config_id="cfg",
        document_id=f"doc-{business_id}",
        version="1",
        text=business_id,
        token_count=1,
        classification=classification,
    )


def _access(*classifications: Classification) -> AccessContext:
    return AccessContext(
        profile="lab",
        allowed_classifications=frozenset(classifications),
    )


def test_ranking_by_cosine_similarity() -> None:
    index = ExactIndex()
    index.build(
        [_chunk("a"), _chunk("b")],
        np.array([[1.0, 0.0], [0.0, 1.0]]),
    )
    hits = index.search(np.array([1.0, 0.0]), 2, _access(Classification.INTERNAL))
    assert [h.chunk_id for h in hits] == ["id-a", "id-b"]
    assert hits[0].score > hits[1].score


def test_acl_filter_applies_before_top_k() -> None:
    index = ExactIndex()
    index.build(
        [
            _chunk("best", Classification.RESTRICTED_HR),
            _chunk("allowed", Classification.INTERNAL),
        ],
        np.array([[1.0, 0.0], [0.5, 0.5]]),
    )
    # Le meilleur score est interdit : le résultat suivant doit être retourné.
    hits = index.search(np.array([1.0, 0.0]), 5, _access(Classification.INTERNAL))
    assert [h.chunk_id for h in hits] == ["id-allowed"]
    assert all(h.classification == Classification.INTERNAL for h in hits)


def test_equal_scores_broken_by_business_id() -> None:
    index = ExactIndex()
    index.build(
        [_chunk("z"), _chunk("a"), _chunk("m")],
        np.array([[1.0, 0.0], [1.0, 0.0], [1.0, 0.0]]),
    )
    hits = index.search(np.array([1.0, 0.0]), 3, _access(Classification.INTERNAL))
    assert [h.chunk_id for h in hits] == ["id-a", "id-m", "id-z"]


def test_search_is_deterministic() -> None:
    vectors = np.array([[0.2, 1.0], [1.0, 0.1], [0.9, 0.2]])
    chunks = [_chunk(f"c{i}") for i in range(3)]
    first = ExactIndex()
    first.build(chunks, vectors)
    second = ExactIndex()
    second.build(chunks, vectors)
    query = np.array([1.0, 0.0])
    a = first.search(query, 3, _access(Classification.INTERNAL))
    b = second.search(query, 3, _access(Classification.INTERNAL))
    assert [(h.chunk_id, h.score) for h in a] == [(h.chunk_id, h.score) for h in b]


def test_empty_index_returns_no_hits() -> None:
    assert (
        ExactIndex().search(np.array([1.0]), 3, _access(Classification.INTERNAL)) == []
    )
