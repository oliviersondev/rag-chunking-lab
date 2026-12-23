"""Tests unitaires des modèles de domaine, hashes et validations (T05)."""

from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from rag_chunking_lab.domain.acl import AccessContext, Classification
from rag_chunking_lab.domain.chunk import ChunkConfig
from rag_chunking_lab.domain.document import (
    CanonicalDocument,
    Family,
    Format,
    ManifestEntry,
    SourceSpan,
    Split,
)
from rag_chunking_lab.domain.hashing import (
    business_chunk_id,
    chunk_id,
    config_id,
    sha256_bytes,
)
from rag_chunking_lab.domain.question import (
    Evidence,
    Question,
    QuestionType,
)
from rag_chunking_lab.domain.validation import (
    validate_acl_consistency,
    validate_evidence_bounds,
    validate_partition_isolation,
)


def _manifest_entry(
    document_id: str,
    *,
    group: str = "g1",
    split: Split = Split.DEV,
    classification: Classification = Classification.INTERNAL,
    acl: frozenset[str] = frozenset(),
) -> ManifestEntry:
    return ManifestEntry(
        document_id=document_id,
        logical_document_id=document_id,
        version="1",
        family=Family.RH,
        provenance_group=group,
        split=split,
        format=Format.MARKDOWN,
        classification=classification,
        acl=acl,
        published_at=date(2026, 1, 1),
        raw_path=f"corpus/raw/{document_id}.md",
        canonical_path=f"corpus/canonical/{document_id}.json",
        raw_sha256="a" * 64,
    )


def test_source_span_rejects_inverted_bounds() -> None:
    with pytest.raises(ValidationError):
        SourceSpan(document_id="D", version="1", start=10, end=5)


def test_source_span_length() -> None:
    span = SourceSpan(document_id="D", version="1", start=10, end=20)
    assert span.length == 10


def test_manifest_sha256_must_be_hex() -> None:
    with pytest.raises(ValidationError):
        ManifestEntry(
            document_id="D",
            logical_document_id="D",
            version="1",
            family=Family.RH,
            provenance_group="g1",
            split=Split.DEV,
            format=Format.MARKDOWN,
            classification=Classification.INTERNAL,
            published_at=date(2026, 1, 1),
            raw_path="corpus/raw/D.md",
            canonical_path="corpus/canonical/D.json",
            raw_sha256="not-a-hash",
        )


def test_canonical_document_rejects_non_nfc() -> None:
    decomposed = "e\u0301"  # 'e' + accent combinant, non NFC
    with pytest.raises(ValidationError):
        CanonicalDocument(document_id="D", version="1", text=decomposed)


def test_canonical_document_rejects_crlf() -> None:
    with pytest.raises(ValidationError):
        CanonicalDocument(document_id="D", version="1", text="a\r\nb")


def test_config_id_is_stable_and_order_independent() -> None:
    config = ChunkConfig(strategy="fixed", max_tokens=512, overlap_ratio=0.0)
    assert config_id(config) == config_id(
        ChunkConfig(strategy="fixed", max_tokens=512, overlap_ratio=0.0)
    )
    assert config_id(config) != config_id(
        ChunkConfig(strategy="fixed", max_tokens=256, overlap_ratio=0.0)
    )


def test_chunk_id_is_deterministic() -> None:
    config = ChunkConfig(strategy="fixed", max_tokens=512, overlap_ratio=0.0)
    first = chunk_id(
        config=config,
        document_id="D",
        version="1",
        order=0,
        text="bonjour",
        spans=[(0, 7)],
    )
    second = chunk_id(
        config=config,
        document_id="D",
        version="1",
        order=0,
        text="bonjour",
        spans=[(0, 7)],
    )
    assert first == second
    assert len(first) == 36  # UUID


def test_chunk_id_differs_on_text() -> None:
    config = ChunkConfig(strategy="fixed", max_tokens=512, overlap_ratio=0.0)
    a = chunk_id(
        config=config, document_id="D", version="1", order=0, text="a", spans=[(0, 1)]
    )
    b = chunk_id(
        config=config, document_id="D", version="1", order=0, text="b", spans=[(0, 1)]
    )
    assert a != b


def test_business_chunk_id_format() -> None:
    assert business_chunk_id("RH-001", "1", 3) == "RH-001-v1-c0003"


def test_sha256_bytes_known_vector() -> None:
    assert sha256_bytes(b"") == (
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )


def test_partition_isolation_detects_shared_group() -> None:
    entries = [
        _manifest_entry("A", group="g1", split=Split.DEV),
        _manifest_entry("B", group="g1", split=Split.TEST),
    ]
    violations = validate_partition_isolation(entries)
    assert len(violations) == 1
    assert "g1" in violations[0]


def test_partition_isolation_ok_when_separated() -> None:
    entries = [
        _manifest_entry("A", group="g1", split=Split.DEV),
        _manifest_entry("B", group="g2", split=Split.TEST),
    ]
    assert validate_partition_isolation(entries) == []


def test_acl_consistency_restricted_requires_acl() -> None:
    entries = [
        _manifest_entry(
            "A", classification=Classification.RESTRICTED_HR, acl=frozenset()
        )
    ]
    violations = validate_acl_consistency(entries)
    assert len(violations) == 1


def test_acl_consistency_internal_with_acl() -> None:
    entries = [_manifest_entry("A", acl=frozenset({"hr_team"}))]
    violations = validate_acl_consistency(entries)
    assert len(violations) == 1


def test_evidence_bounds_valid() -> None:
    canonical = {
        ("D", "1"): CanonicalDocument(document_id="D", version="1", text="abcdefghij")
    }
    question = Question(
        id="Q1",
        family=Family.RH,
        split=Split.DEV,
        type=QuestionType.FACT,
        question="?",
        answerable=True,
        expected_answer="x",
        acceptable_evidence_sets=(
            (Evidence(document_id="D", version="1", start=0, end=5),),
        ),
    )
    assert validate_evidence_bounds(question, canonical) == []


def test_evidence_bounds_out_of_range() -> None:
    canonical = {
        ("D", "1"): CanonicalDocument(document_id="D", version="1", text="abc")
    }
    question = Question(
        id="Q1",
        family=Family.RH,
        split=Split.DEV,
        type=QuestionType.FACT,
        question="?",
        answerable=True,
        expected_answer="x",
        acceptable_evidence_sets=(
            (Evidence(document_id="D", version="1", start=0, end=10),),
        ),
    )
    violations = validate_evidence_bounds(question, canonical)
    assert len(violations) == 1


def test_evidence_bounds_missing_document() -> None:
    question = Question(
        id="Q1",
        family=Family.RH,
        split=Split.DEV,
        type=QuestionType.FACT,
        question="?",
        answerable=True,
        expected_answer="x",
        acceptable_evidence_sets=(
            (Evidence(document_id="D", version="1", start=0, end=1),),
        ),
    )
    violations = validate_evidence_bounds(question, {})
    assert len(violations) == 1


def test_access_context_allows() -> None:
    context = AccessContext(
        profile="lab_all",
        allowed_classifications=frozenset({Classification.INTERNAL}),
    )
    assert context.allows(Classification.INTERNAL)
    assert not context.allows(Classification.RESTRICTED_HR)
