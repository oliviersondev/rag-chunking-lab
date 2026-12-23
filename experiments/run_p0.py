"""Exécution de bout en bout de la baseline P0 (T14).

Enchaîne extraction → alignement → couverture → chunking C01 (512 tokens, sans
overlap) → embeddings BGE-M3 → index exact NumPy → retrieval top-10, puis écrit
les artefacts dans ``results/<run_id>/``.

Exécution :
``uv run --project experiments --locked python experiments/run_p0.py``
"""

from __future__ import annotations

import os
import platform
from datetime import UTC, datetime

from adapters import (
    REVISION,
    Bge3Embedder,
    FormatExtractor,
    RealTokenizer,
    make_access_lab_all,
)
from common import (
    REPO_ROOT,
    git_meta,
    load_canonical,
    load_manifest,
    load_questions,
)

from rag_chunking_lab.domain.chunk import ChunkConfig
from rag_chunking_lab.runner import run_baseline


def main() -> None:
    manifest = load_manifest()
    canonical = load_canonical()
    questions = load_questions(REPO_ROOT / "datasets" / "pilot.jsonl")

    extractor = FormatExtractor()
    tokenizer = RealTokenizer()
    embedder = Bge3Embedder(cache_dir=REPO_ROOT / ".cache" / "embeddings")

    config = ChunkConfig(strategy="fixed", max_tokens=512, overlap_ratio=0.0)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out_dir = REPO_ROOT / "results" / f"p0-pilot-{stamp}"

    meta = {
        **git_meta(),
        "model": "BAAI/bge-m3",
        "revision": REVISION,
        "embedding_dimension": embedder.dimension,
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
    }

    summary = run_baseline(
        manifest=manifest,
        canonical=canonical,
        questions=questions,
        extractor=extractor,
        tokenizer=tokenizer,
        embedder=embedder,
        config=config,
        access=make_access_lab_all(),
        out_dir=out_dir,
        candidate_depth=10,
        seed=42,
        meta=meta,
    )

    print(f"Run terminé : {summary.out_dir}")
    print(
        f"  documents={summary.documents}, chunks={summary.chunks}, "
        f"questions={summary.questions}, dimension={embedder.dimension}"
    )


if __name__ == "__main__":
    main()
