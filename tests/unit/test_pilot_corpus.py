"""Tests d'intégration légers sur le corpus pilote (T08).

Charge le manifeste, les faits et les questions pilotes à travers les modèles
de domaine, puis vérifie les invariants (partitions, ACL, bornes des preuves).
Aucun réseau ni modèle requis.
"""

from __future__ import annotations

import json
from pathlib import Path

from rag_chunking_lab.domain.document import CanonicalDocument, ManifestEntry
from rag_chunking_lab.domain.question import Question
from rag_chunking_lab.domain.validation import (
    validate_acl_consistency,
    validate_evidence_bounds,
    validate_partition_isolation,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_jsonl(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_pilot_manifest_loads_and_validates() -> None:
    manifest_path = REPO_ROOT / "corpus" / "manifest.jsonl"
    if not manifest_path.exists():
        return  # corpus non généré : test ignoré
    entries = [ManifestEntry.model_validate(e) for e in _load_jsonl(manifest_path)]
    assert len(entries) == 6
    assert validate_partition_isolation(entries) == []
    assert validate_acl_consistency(entries) == []


def test_pilot_questions_evidence_bounds() -> None:
    manifest_path = REPO_ROOT / "corpus" / "manifest.jsonl"
    questions_path = REPO_ROOT / "datasets" / "pilot.jsonl"
    if not manifest_path.exists() or not questions_path.exists():
        return
    canonical: dict[tuple[str, str], CanonicalDocument] = {}
    for entry in _load_jsonl(manifest_path):
        doc = json.loads(
            (REPO_ROOT / str(entry["canonical_path"])).read_text(encoding="utf-8")
        )
        canonical[(str(entry["document_id"]), str(entry["version"]))] = (
            CanonicalDocument.model_validate(doc)
        )
    questions = [Question.model_validate(q) for q in _load_jsonl(questions_path)]
    assert len(questions) >= 18
    unanswerable = [q for q in questions if not q.answerable]
    assert len(unanswerable) >= 2
    for question in questions:
        assert validate_evidence_bounds(question, canonical) == []


def test_pilot_facts_have_sources() -> None:
    facts_path = REPO_ROOT / "corpus" / "facts.jsonl"
    if not facts_path.exists():
        return
    facts = _load_jsonl(facts_path)
    assert len(facts) == 6
    for fact in facts:
        assert fact["sources"], fact["fact_id"]
