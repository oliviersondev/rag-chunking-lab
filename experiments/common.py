"""Chargeurs partagés des scripts d'expérimentation M2."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from rag_chunking_lab.contracts import RawExtractor
from rag_chunking_lab.domain.document import (
    CanonicalDocument,
    ExtractedDocument,
    ManifestEntry,
)
from rag_chunking_lab.domain.question import Question
from rag_chunking_lab.extraction.align import build_extracted_document

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def load_manifest() -> list[ManifestEntry]:
    return [
        ManifestEntry.model_validate(entry)
        for entry in _load_jsonl(REPO_ROOT / "corpus" / "manifest.jsonl")
    ]


def load_canonical() -> dict[tuple[str, str], CanonicalDocument]:
    canonical: dict[tuple[str, str], CanonicalDocument] = {}
    for entry in load_manifest():
        document = json.loads(
            (REPO_ROOT / entry.canonical_path).read_text(encoding="utf-8")
        )
        canonical[(entry.document_id, entry.version)] = (
            CanonicalDocument.model_validate(document)
        )
    return canonical


def load_questions(path: Path) -> list[Question]:
    return [Question.model_validate(q) for q in _load_jsonl(path)]


def build_extracted_documents(
    extractor: RawExtractor,
) -> dict[tuple[str, str], ExtractedDocument]:
    canonical = load_canonical()
    extracted: dict[tuple[str, str], ExtractedDocument] = {}
    for entry in load_manifest():
        raw = extractor.extract_raw(entry)
        extracted[(entry.document_id, entry.version)] = build_extracted_document(
            raw,
            canonical_text=canonical[(entry.document_id, entry.version)].text,
            effective_acl=entry.acl,
        )
    return extracted


def git_meta() -> dict[str, Any]:
    def run(command: list[str]) -> str:
        return subprocess.run(
            command, cwd=REPO_ROOT, capture_output=True, text=True, check=False
        ).stdout.strip()

    commit = run(["git", "rev-parse", "HEAD"])
    dirty = bool(run(["git", "status", "--porcelain"]))
    return {"commit": commit, "dirty": dirty}
