"""Parité entre l'oracle NumPy et Qdrant en recherche exacte (T13).

Construit les chunks et vecteurs du pilote, indexe les deux backends, puis
compare, pour chaque requête et pour deux profils d'accès, les identifiants et
les scores (tolérance flottante documentée). Exige un serveur Qdrant local :

``docker compose up -d`` puis exécution, enfin ``docker compose down``.
"""

from __future__ import annotations

import numpy as np
from adapters import (
    Bge3Embedder,
    FormatExtractor,
    QdrantExactIndex,
    RealTokenizer,
    make_access_lab_all,
)
from common import REPO_ROOT, load_canonical, load_manifest, load_questions

from rag_chunking_lab.chunking.fixed import FixedChunker
from rag_chunking_lab.chunking.source import ChunkingSource
from rag_chunking_lab.domain.acl import AccessContext, Classification
from rag_chunking_lab.domain.chunk import ChunkConfig
from rag_chunking_lab.extraction.align import build_char_map, build_extracted_document
from rag_chunking_lab.indexing.exact import ExactIndex

TOLERANCE = 1e-5


def _build_chunks_and_vectors() -> tuple[list, np.ndarray, np.ndarray]:
    manifest = load_manifest()
    canonical = load_canonical()
    questions = load_questions(REPO_ROOT / "datasets" / "pilot.jsonl")

    extractor = FormatExtractor()
    tokenizer = RealTokenizer()
    embedder = Bge3Embedder(cache_dir=REPO_ROOT / ".cache" / "embeddings")
    config = ChunkConfig(strategy="fixed", max_tokens=512, overlap_ratio=0.0)
    chunker = FixedChunker(tokenizer)

    chunks = []
    for entry in manifest:
        raw = extractor.extract_raw(entry)
        document = build_extracted_document(
            raw,
            canonical_text=canonical[(entry.document_id, entry.version)].text,
            effective_acl=entry.acl,
        )
        char_map = build_char_map(document.text, document.aligned_ranges)
        source = ChunkingSource(
            document_id=entry.document_id,
            version=entry.version,
            classification=entry.classification,
            acl=entry.acl,
            text=document.text,
            char_map=tuple(char_map),
        )
        chunks.extend(chunker.chunk(source, config))

    document_vectors = embedder.encode_documents([chunk.text for chunk in chunks])
    query_vectors = embedder.encode_queries(
        [question.question for question in questions]
    )
    return chunks, document_vectors, query_vectors


def main() -> None:
    chunks, document_vectors, query_vectors = _build_chunks_and_vectors()

    numpy_index = ExactIndex()
    numpy_index.build(chunks, document_vectors)
    qdrant_index = QdrantExactIndex(url="http://localhost:6333")
    qdrant_index.build(chunks, document_vectors)

    lab_all = make_access_lab_all()
    internal = AccessContext(
        profile="internal",
        allowed_classifications=frozenset({Classification.INTERNAL}),
    )

    checked = 0
    for query_vector in query_vectors:
        for access in (lab_all, internal):
            oracle = numpy_index.search(query_vector, 10, access)
            server = qdrant_index.search(query_vector, 10, access)
            assert [hit.chunk_id for hit in oracle] == [
                hit.chunk_id for hit in server
            ], (
                access.profile,
                [h.chunk_id for h in oracle],
                [h.chunk_id for h in server],
            )
            np.testing.assert_allclose(
                [hit.score for hit in oracle],
                [hit.score for hit in server],
                rtol=0,
                atol=TOLERANCE,
            )
            checked += 1

    print(
        f"Parité NumPy ↔ Qdrant (exact) validée : {checked} comparaisons "
        f"({len(query_vectors)} requêtes × 2 profils), tolérance {TOLERANCE}."
    )


if __name__ == "__main__":
    main()
