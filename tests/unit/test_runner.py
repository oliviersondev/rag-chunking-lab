"""Test de bout en bout du runner de baseline (T14) avec des doubles légers."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from rag_chunking_lab.domain.acl import AccessContext, Classification
from rag_chunking_lab.domain.chunk import ChunkConfig
from rag_chunking_lab.domain.document import (
    CanonicalDocument,
    Family,
    Format,
    ManifestEntry,
    Split,
)
from rag_chunking_lab.domain.question import Evidence, Question, QuestionType
from rag_chunking_lab.runner import run_baseline
from tests.unit.helpers import CharTokenizer, HashEmbedder, IdentityExtractor

_ACCESS_ALL = AccessContext(
    profile="lab_all",
    allowed_classifications=frozenset(Classification),
)
_ACCESS_INTERNAL = AccessContext(
    profile="internal",
    allowed_classifications=frozenset({Classification.INTERNAL}),
)


def _entry(
    document_id: str,
    classification: Classification,
    acl: frozenset[str],
) -> ManifestEntry:
    return ManifestEntry(
        document_id=document_id,
        logical_document_id=document_id,
        version="1",
        family=Family.RH,
        provenance_group=f"group-{document_id}",
        split=Split.PILOT,
        format=Format.MARKDOWN,
        classification=classification,
        acl=acl,
        published_at=date(2026, 1, 1),
        raw_path=f"corpus/raw/{document_id}.md",
        canonical_path=f"corpus/canonical/{document_id}.json",
        raw_sha256="a" * 64,
    )


def _question(qid: str, evidence: Evidence) -> Question:
    return Question(
        id=qid,
        family=Family.RH,
        split=Split.PILOT,
        type=QuestionType.FACT,
        question=f"Question {qid} ?",
        answerable=True,
        expected_answer="réponse",
        acceptable_evidence_sets=((evidence,),),
    )


def _build_inputs() -> tuple[
    list[ManifestEntry],
    dict[tuple[str, str], CanonicalDocument],
    list[Question],
]:
    text_internal = "Le télétravail est autorisé deux jours par semaine."
    text_restricted = "Le plafond de remboursement est de 45 euros par nuit."
    entries = [
        _entry("RH-001", Classification.INTERNAL, frozenset()),
        _entry("RH-007", Classification.RESTRICTED_HR, frozenset({"hr_team"})),
    ]
    canonical = {
        ("RH-001", "1"): CanonicalDocument(
            document_id="RH-001", version="1", text=text_internal
        ),
        ("RH-007", "1"): CanonicalDocument(
            document_id="RH-007", version="1", text=text_restricted
        ),
    }
    questions = [
        _question(
            "Q1",
            Evidence(document_id="RH-001", version="1", start=29, end=49),
        ),
        _question(
            "Q2",
            Evidence(document_id="RH-007", version="1", start=27, end=33),
        ),
    ]
    return entries, canonical, questions


def _run(out_dir: Path, access: AccessContext) -> None:
    entries, canonical, questions = _build_inputs()
    run_baseline(
        manifest=entries,
        canonical=canonical,
        questions=questions,
        extractor=IdentityExtractor({k: d.text for k, d in canonical.items()}),
        tokenizer=CharTokenizer(),
        embedder=HashEmbedder(dim=8),
        config=ChunkConfig(strategy="fixed", max_tokens=20, overlap_ratio=0.0),
        access=access,
        out_dir=out_dir,
        candidate_depth=10,
        meta={"commit": "abc123"},
    )


def test_runner_writes_all_artifacts(tmp_path: Path) -> None:
    _run(tmp_path, _ACCESS_ALL)
    for name in (
        "manifest.json",
        "chunks.jsonl",
        "retrieval.jsonl",
        "coverage.json",
        "timings.json",
    ):
        assert (tmp_path / name).exists()


def test_runner_internal_access_filters_restricted(tmp_path: Path) -> None:
    _run(tmp_path, _ACCESS_INTERNAL)
    records = [
        json.loads(line)
        for line in (tmp_path / "retrieval.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    by_question = {record["question_id"]: record for record in records}
    # Aucun hit ne doit provenir d'un document restreint : le filtre ACL
    # s'applique avant le top-K pour chaque question.
    for question_id, record in by_question.items():
        for hit in record["hits"]:
            assert hit["classification"] == "internal", (question_id, hit)
    assert len(by_question["Q1"]["hits"]) > 0


def test_runner_identity_extraction_full_coverage(tmp_path: Path) -> None:
    _run(tmp_path, _ACCESS_ALL)
    coverage = json.loads((tmp_path / "coverage.json").read_text(encoding="utf-8"))
    assert coverage["question_coverage"] == 1.0


def test_runner_is_deterministic(tmp_path: Path) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    _run(first, _ACCESS_ALL)
    _run(second, _ACCESS_ALL)
    assert (first / "chunks.jsonl").read_text(encoding="utf-8") == (
        second / "chunks.jsonl"
    ).read_text(encoding="utf-8")
