"""Tests du chunker C01 (fenêtres fixes de tokens, T11)."""

from __future__ import annotations

from itertools import pairwise

import pytest

from rag_chunking_lab.chunking.fixed import FixedChunker
from rag_chunking_lab.chunking.source import ChunkingSource
from rag_chunking_lab.domain.acl import Classification
from rag_chunking_lab.domain.chunk import Chunk, ChunkConfig
from tests.unit.helpers import CharTokenizer


def _config(max_tokens: int, overlap_ratio: float = 0.0) -> ChunkConfig:
    return ChunkConfig(
        strategy="fixed", max_tokens=max_tokens, overlap_ratio=overlap_ratio
    )


def _source(
    text: str,
    *,
    boundaries: tuple[int, ...] = (),
    acl: frozenset[str] = frozenset(),
    classification: Classification = Classification.INTERNAL,
) -> ChunkingSource:
    return ChunkingSource(
        document_id="D",
        version="1",
        classification=classification,
        acl=acl,
        text=text,
        char_map=tuple(range(len(text))),
        access_boundaries=boundaries,
    )


def _all_spans(chunks: list[Chunk]) -> list[tuple[int, int]]:
    return sorted((span.start, span.end) for chunk in chunks for span in chunk.spans)


def test_empty_text_yields_no_chunks() -> None:
    chunker = FixedChunker(CharTokenizer())
    assert chunker.chunk(_source(""), _config(10)) == []


def test_chunking_is_deterministic() -> None:
    chunker = FixedChunker(CharTokenizer())
    source = _source("Le télétravail est autorisé.")
    first = chunker.chunk(source, _config(8))
    second = chunker.chunk(source, _config(8))
    assert [c.id for c in first] == [c.id for c in second]


def test_token_budget_is_respected() -> None:
    chunker = FixedChunker(CharTokenizer())
    chunks = chunker.chunk(_source("a" * 97), _config(10))
    assert chunks
    assert all(chunk.token_count <= 10 for chunk in chunks)


def test_unicode_offsets_tile_exactly_in_code_points() -> None:
    text = "été 🔧 déjà"
    chunker = FixedChunker(CharTokenizer())
    chunks = chunker.chunk(_source(text), _config(4))
    spans = _all_spans(chunks)
    assert spans[0][0] == 0
    assert spans[-1][1] == len(text)
    assert all(a[1] == b[0] for a, b in pairwise(spans))
    assert sum(end - start for start, end in spans) == len(text)


def test_long_text_is_split_without_truncation() -> None:
    text = "x" * 1000
    chunker = FixedChunker(CharTokenizer())
    chunks = chunker.chunk(_source(text), _config(100))
    assert "".join(chunk.text for chunk in chunks) == text


def test_undersized_budget_refuses_instead_of_truncating() -> None:
    class MinThreeTokenizer:
        def count(self, text: str) -> int:
            return len(text) + 2  # deux tokens spéciaux, comme un vrai modèle

    chunker = FixedChunker(MinThreeTokenizer())
    with pytest.raises(ValueError):
        chunker.chunk(_source("abc"), _config(1))


def test_access_boundaries_are_never_crossed() -> None:
    chunker = FixedChunker(CharTokenizer())
    chunks = chunker.chunk(_source("abcdefgh", boundaries=(4,)), _config(3))
    assert chunks
    for chunk in chunks:
        for span in chunk.spans:
            assert not (span.start < 4 < span.end)


def test_overlap_shares_tokens_within_segment() -> None:
    chunker = FixedChunker(CharTokenizer())
    chunks = chunker.chunk(_source("abcdefgh"), _config(5, overlap_ratio=0.4))
    # overlap 40 % * 5 = 2 tokens -> fenêtres [0,5) puis [3,8).
    assert [c.text for c in chunks] == ["abcde", "defgh"]


def test_chunk_carries_acl_and_classification() -> None:
    chunker = FixedChunker(CharTokenizer())
    chunks = chunker.chunk(
        _source(
            "secret",
            acl=frozenset({"legal_team"}),
            classification=Classification.RESTRICTED_LEGAL,
        ),
        _config(5),
    )
    assert all(c.acl == frozenset({"legal_team"}) for c in chunks)
    assert all(c.classification == Classification.RESTRICTED_LEGAL for c in chunks)
