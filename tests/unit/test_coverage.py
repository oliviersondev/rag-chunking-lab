"""Tests de la couverture extractible des preuves (T10)."""

from __future__ import annotations

from datetime import date

from rag_chunking_lab.domain.acl import Classification
from rag_chunking_lab.domain.document import (
    ExtractedDocument,
    Family,
    Format,
    ManifestEntry,
    SourceSpan,
    Split,
)
from rag_chunking_lab.domain.question import Evidence, Question, QuestionType
from rag_chunking_lab.extraction.align import RawExtraction, build_extracted_document
from rag_chunking_lab.extraction.coverage import compute_evidence_coverage
from tests.unit.helpers import IdentityExtractor


def _ev(document_id: str, version: str, start: int, end: int) -> Evidence:
    return Evidence(document_id=document_id, version=version, start=start, end=end)


def _question(
    qid: str,
    *,
    answerable: bool = True,
    evidence_sets: tuple[tuple[Evidence, ...], ...] = (),
) -> Question:
    return Question(
        id=qid,
        family=Family.RH,
        split=Split.DEV,
        type=QuestionType.FACT,
        question="?",
        answerable=answerable,
        expected_answer="x" if answerable else None,
        acceptable_evidence_sets=evidence_sets,
    )


def _manifest(document_id: str) -> ManifestEntry:
    return ManifestEntry(
        document_id=document_id,
        logical_document_id=document_id,
        version="1",
        family=Family.RH,
        provenance_group="g",
        split=Split.DEV,
        format=Format.MARKDOWN,
        classification=Classification.INTERNAL,
        published_at=date(2026, 1, 1),
        raw_path=f"corpus/raw/{document_id}.md",
        canonical_path=f"corpus/canonical/{document_id}.json",
        raw_sha256="a" * 64,
    )


def test_identity_extraction_fully_covers_questions() -> None:
    text = "Le télétravail est autorisé deux jours par semaine."
    entry = _manifest("RH-001")
    extractor = IdentityExtractor({("RH-001", "1"): text})
    raw = extractor.extract_raw(entry)
    document = build_extracted_document(
        raw, canonical_text=text, effective_acl=frozenset()
    )
    report = compute_evidence_coverage(
        [
            _question(
                "Q1",
                evidence_sets=(
                    (Evidence(document_id="RH-001", version="1", start=29, end=49),),
                ),
            )
        ],
        {("RH-001", "1"): document},
    )
    assert report.question_coverage == 1.0
    assert report.evidence_coverage == 1.0


def test_partial_extraction_reports_loss_and_keeps_question() -> None:
    text = "aaa bbb ccc"
    extracted = build_extracted_document(
        RawExtraction(document_id="D", version="1", text="aaa ccc", blocks=()),
        canonical_text=text,
        effective_acl=frozenset(),
    )
    report = compute_evidence_coverage(
        [_question("Q1", evidence_sets=((_ev("D", "1", 4, 7),),))],
        {("D", "1"): extracted},
    )
    assert report.question_coverage == 0.0
    assert report.evidence_coverage == 0.0
    assert len(report.losses) == 1
    assert report.losses[0].question_id == "Q1"


def test_alternative_evidence_sets_prefer_covered_set() -> None:
    text = "première preuve"
    extracted = build_extracted_document(
        RawExtraction(document_id="D", version="1", text="preuve", blocks=()),
        canonical_text=text,
        effective_acl=frozenset(),
    )
    report = compute_evidence_coverage(
        [
            _question(
                "Q1",
                evidence_sets=(
                    (_ev("D", "1", 0, 8),),  # « première », perdue
                    (_ev("D", "1", 9, 15),),  # « preuve », extraite
                ),
            )
        ],
        {("D", "1"): extracted},
    )
    assert report.question_coverage == 1.0


def test_unanswerable_questions_are_excluded() -> None:
    text = "quelconque"
    extracted = build_extracted_document(
        RawExtraction(document_id="D", version="1", text=text, blocks=()),
        canonical_text=text,
        effective_acl=frozenset(),
    )
    report = compute_evidence_coverage(
        [_question("Q1", answerable=False)],
        {("D", "1"): extracted},
    )
    assert report.question_total == 0
    assert report.question_coverage == 1.0


def test_aligned_span_requires_full_coverage() -> None:
    document = ExtractedDocument(
        document_id="D",
        version="1",
        text="ab",
        source_spans=(SourceSpan(document_id="D", version="1", start=0, end=1),),
    )
    report = compute_evidence_coverage(
        [_question("Q1", evidence_sets=((_ev("D", "1", 0, 2),),))],
        {("D", "1"): document},
    )
    assert report.evidence_coverage == 0.0
