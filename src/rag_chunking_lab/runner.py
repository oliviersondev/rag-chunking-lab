"""Runner de baseline P0 (T14).

Exécute de bout en bout : extraction → alignement → couverture → chunking C01 →
embeddings → index exact → retrieval → écriture des artefacts. Les adaptateurs
(tokenizer, extracteur, embedder) et l'index sont injectés : le runner est
pur et testable sans modèle ni service.

Sorties dans ``out_dir`` : ``manifest.json``, ``chunks.jsonl``,
``retrieval.jsonl``, ``coverage.json`` et ``timings.json``. L'évaluation des
métriques (M3) et les budgets de contexte restent hors périmètre M2.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
from typing import Any

from rag_chunking_lab.chunking.fixed import FixedChunker
from rag_chunking_lab.chunking.source import ChunkingSource
from rag_chunking_lab.contracts import Embedder, RawExtractor, Tokenizer
from rag_chunking_lab.domain.acl import AccessContext
from rag_chunking_lab.domain.chunk import Chunk, ChunkConfig
from rag_chunking_lab.domain.document import CanonicalDocument, ManifestEntry
from rag_chunking_lab.domain.question import Question
from rag_chunking_lab.extraction.align import (
    build_char_map,
    build_extracted_document,
)
from rag_chunking_lab.extraction.coverage import (
    CoverageReport,
    compute_evidence_coverage,
)
from rag_chunking_lab.indexing.exact import ExactIndex
from rag_chunking_lab.serialize import (
    model_to_jsonable,
    write_json,
    write_jsonl,
)


@dataclass(frozen=True)
class RunSummary:
    """Bilan d'une exécution de baseline."""

    out_dir: Path
    documents: int
    chunks: int
    questions: int
    query_vectors: int


class _Timer:
    """Mesure le temps écoulé par phase."""

    def __init__(self) -> None:
        self._start = perf_counter()
        self.phases: dict[str, float] = {}

    def mark(self, name: str) -> None:
        now = perf_counter()
        self.phases[name] = now - self._start
        self._start = now


def run_baseline(
    *,
    manifest: list[ManifestEntry],
    canonical: dict[tuple[str, str], CanonicalDocument],
    questions: list[Question],
    extractor: RawExtractor,
    tokenizer: Tokenizer,
    embedder: Embedder,
    config: ChunkConfig,
    access: AccessContext,
    out_dir: Path,
    candidate_depth: int = 10,
    seed: int = 42,
    meta: dict[str, Any] | None = None,
) -> RunSummary:
    """Exécute la baseline P0 et écrit les artefacts dans ``out_dir``."""
    timer = _Timer()
    chunker = FixedChunker(tokenizer)

    # 1. Extraction + alignement + chunking, document par document.
    extracted_by_key: dict[tuple[str, str], Any] = {}
    chunks: list[Chunk] = []
    for entry in manifest:
        key = (entry.document_id, entry.version)
        canonical_doc = canonical[key]
        raw = extractor.extract_raw(entry)
        extracted_doc = build_extracted_document(
            raw,
            canonical_text=canonical_doc.text,
            effective_acl=entry.acl,
        )
        extracted_by_key[key] = extracted_doc
        char_map = build_char_map(extracted_doc.text, extracted_doc.aligned_ranges)
        source = ChunkingSource(
            document_id=entry.document_id,
            version=entry.version,
            classification=entry.classification,
            acl=entry.acl,
            text=extracted_doc.text,
            char_map=tuple(char_map),
        )
        chunks.extend(chunker.chunk(source, config))
    timer.mark("extract_chunk")

    # 2. Couverture extractible des preuves.
    coverage = compute_evidence_coverage(questions, extracted_by_key)
    timer.mark("coverage")

    # 3. Embeddings des documents (avec validation) et indexation.
    document_texts = [chunk.text for chunk in chunks]
    document_vectors = embedder.encode_documents(document_texts)
    _validate_vectors(document_vectors, expected=len(chunks), label="documents")
    index = ExactIndex()
    index.build(chunks, document_vectors)
    timer.mark("embed_index")

    # 4. Embeddings des requêtes puis retrieval.
    query_texts = [question.question for question in questions]
    query_vectors = embedder.encode_queries(query_texts)
    _validate_vectors(query_vectors, expected=len(questions), label="queries")
    retrieval_records: list[dict[str, Any]] = []
    for question, query_vector in zip(questions, query_vectors):
        hits = index.search(query_vector, candidate_depth, access)
        retrieval_records.append(
            {
                "question_id": question.id,
                "answerable": question.answerable,
                "hits": [model_to_jsonable(hit) for hit in hits],
            }
        )
    timer.mark("retrieval")

    # 5. Écriture des artefacts.
    out_dir.mkdir(parents=True, exist_ok=True)
    write_json(out_dir / "chunks.jsonl", [model_to_jsonable(c) for c in chunks])
    write_jsonl(out_dir / "retrieval.jsonl", retrieval_records)
    write_json(out_dir / "coverage.json", _coverage_report(coverage))
    write_json(out_dir / "timings.json", timer.phases)
    write_json(
        out_dir / "manifest.json",
        _run_manifest(config, seed, meta, chunks, len(questions), timer.phases),
    )

    return RunSummary(
        out_dir=out_dir,
        documents=len(manifest),
        chunks=len(chunks),
        questions=len(questions),
        query_vectors=len(query_vectors),
    )


def _validate_vectors(vectors: Any, *, expected: int, label: str) -> None:
    """Vérifie la forme, la dimension et la finitude des vecteurs injectés."""
    import numpy as np

    array = np.asarray(vectors, dtype=float)
    if array.ndim != 2 or array.shape[0] != expected:
        raise ValueError(
            f"Vecteurs {label} : forme {array.shape}, attendu ({expected}, d)."
        )
    if not np.isfinite(array).all():
        raise ValueError(f"Vecteurs {label} : valeurs non finies détectées.")


def _coverage_report(coverage: CoverageReport) -> dict[str, object]:
    report: dict[str, object] = model_to_jsonable(coverage)
    report["evidence_coverage"] = coverage.evidence_coverage
    report["question_coverage"] = coverage.question_coverage
    return report


def _run_manifest(
    config: ChunkConfig,
    seed: int,
    meta: dict[str, Any] | None,
    chunks: list[Chunk],
    question_count: int,
    timings: dict[str, float],
) -> dict[str, Any]:
    manifest: dict[str, Any] = {
        "config": model_to_jsonable(config),
        "seed": seed,
        "chunk_count": len(chunks),
        "question_count": question_count,
        "timings": timings,
    }
    if meta:
        manifest["meta"] = meta
    return manifest
