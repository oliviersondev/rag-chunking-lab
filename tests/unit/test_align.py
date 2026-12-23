"""Tests de l'alignement exact extraction → canonique (T09)."""

from __future__ import annotations

from rag_chunking_lab.domain.document import SourceSpan
from rag_chunking_lab.extraction.align import (
    RawExtraction,
    align_to_canonical,
    build_char_map,
    build_extracted_document,
)


def test_align_identical_text_covers_everything() -> None:
    canonical = "Le télétravail est autorisé.\n"
    result = align_to_canonical(canonical, canonical, document_id="D", version="1")
    assert result.alignment_errors == ()
    assert result.aligned_chars == len(canonical)
    assert result.source_spans == (
        SourceSpan(document_id="D", version="1", start=0, end=len(canonical)),
    )


def test_align_missing_region_is_reported() -> None:
    canonical = "aaa bbb ccc"
    extracted = "aaa ccc"
    result = align_to_canonical(canonical, extracted, document_id="D", version="1")
    assert result.alignment_errors != ()
    assert "bbb" in result.alignment_errors[0]
    # difflib aligne « aaa » et « ccc » en conservant les espaces contigus.
    assert result.source_spans == (
        SourceSpan(document_id="D", version="1", start=0, end=4),
        SourceSpan(document_id="D", version="1", start=8, end=11),
    )
    assert result.aligned_chars == 7


def test_align_extracted_extra_text_does_not_count() -> None:
    canonical = "aaaa"
    extracted = "aabbaa"
    result = align_to_canonical(canonical, extracted, document_id="D", version="1")
    # Les blocs « aa » doivent être reconnus exactement.
    assert result.aligned_chars == 4


def test_build_char_map_marks_unaligned_chars() -> None:
    canonical = "abc def"
    extracted = "abc  def"
    result = align_to_canonical(canonical, extracted, document_id="D", version="1")
    char_map = build_char_map(extracted, result.aligned_ranges)
    # L'espace de séparation est aligné au premier espace ; l'espace ajouté en
    # trop est sans provenance.
    assert char_map == [0, 1, 2, 3, -1, 4, 5, 6]


def test_build_extracted_document_keeps_acl_and_errors() -> None:
    canonical = "phrase complète"
    result = build_extracted_document(
        RawExtraction(document_id="D", version="1", text="phrase", blocks=()),
        canonical_text=canonical,
        effective_acl=frozenset({"hr_team"}),
    )
    assert result.effective_acl == frozenset({"hr_team"})
    assert result.alignment_errors != ()
    assert len(result.text) == len("phrase")
