"""Adaptateurs réels de M2, exécutés dans l'environnement ``experiments/``.

Ce module fournit les implémentations concrètes injectées dans le runner pur
(``rag_chunking_lab.runner``) :

- :class:`RealTokenizer` — tokenizer XLMRoberta de BGE-M3 (tokens spéciaux inclus) ;
- :class:`DoclingExtractor` — extraction Docling (PDF/DOCX/XLSX/HTML/Markdown) ;
- :class:`JsonExtractor` — adaptateur JSON dédié ;
- :class:`FormatExtractor` — répartiteur par format ;
- :class:`Bge3Embedder` — embeddings denses BGE-M3 avec cache par hash.

Les poids, tokenizer et caches Docling sont chargés depuis ``.cache/`` (ignoré
par Git). Aucun téléchargement implicite : ``local_files_only=True``.
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from rag_chunking_lab.domain.acl import AccessContext, Classification
from rag_chunking_lab.domain.chunk import Chunk
from rag_chunking_lab.domain.document import ExtractedBlock, Format, ManifestEntry
from rag_chunking_lab.domain.retrieval import Hit
from rag_chunking_lab.extraction.align import RawExtraction

REPO_ID = "BAAI/bge-m3"
REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
REPO_ROOT = Path(__file__).resolve().parents[1]


def _normalize(text: str) -> str:
    """Normalisation NFC et fins de ligne LF."""
    normalized = unicodedata.normalize("NFC", text)
    return normalized.replace("\r\n", "\n").replace("\r", "\n")


def _model_dir() -> Path:
    """Localise le snapshot BGE-M3 déjà approvisionné, sans réseau."""
    candidates = [
        REPO_ROOT
        / ".cache"
        / "huggingface"
        / "hub"
        / "models--BAAI--bge-m3"
        / "snapshots"
        / REVISION,
        Path.home()
        / ".cache"
        / "huggingface"
        / "hub"
        / "models--BAAI--bge-m3"
        / "snapshots"
        / REVISION,
    ]
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    raise RuntimeError(
        f"Snapshot {REPO_ID}@{REVISION[:12]} introuvable dans .cache/ ; "
        "provisionnez-le avant l'exécution (aucun téléchargement implicite)."
    )


class RealTokenizer:
    """Tokenizer XLMRoberta de BGE-M3, tokens spéciaux inclus."""

    def __init__(self) -> None:
        from tokenizers import Tokenizer

        self._tokenizer = Tokenizer.from_file(str(_model_dir() / "tokenizer.json"))

    def count(self, text: str) -> int:
        return len(self._tokenizer.encode(text).ids)


class DoclingExtractor:
    """Extraction Docling : texte markdown aplati + blocs typés."""

    def __init__(self) -> None:
        from docling.document_converter import DocumentConverter

        self._converter = DocumentConverter()

    def extract_raw(self, entry: ManifestEntry) -> RawExtraction:
        raw_path = Path(entry.raw_path)
        document = self._converter.convert(str(raw_path)).document
        markdown = _normalize(document.export_to_markdown())

        blocks: list[ExtractedBlock] = []
        for index, (item, _level) in enumerate(document.iterate_items()):
            label = getattr(item, "label", None)
            kind = label.value if label is not None else "unknown"
            text = getattr(item, "text", "") or ""
            if kind == "table" and hasattr(item, "export_to_markdown"):
                text = item.export_to_markdown(doc=document)
            page = item.prov[0].page_no if getattr(item, "prov", None) else None
            blocks.append(
                ExtractedBlock(
                    index=index,
                    kind=kind,
                    text=_normalize(text),
                    level=getattr(item, "level", None),
                    page=page,
                )
            )

        return RawExtraction(
            document_id=entry.document_id,
            version=entry.version,
            text=markdown,
            blocks=tuple(blocks),
        )


class JsonExtractor:
    """Adaptateur JSON dédié.

    Si le fichier est du JSON valide, il est resérialisé de façon déterministe
    (clés triées) ; sinon le contenu est traité comme texte (corpus pilote).
    """

    def extract_raw(self, entry: ManifestEntry) -> RawExtraction:
        raw = Path(entry.raw_path).read_text(encoding="utf-8")
        try:
            parsed = json.loads(raw)
            text = json.dumps(parsed, sort_keys=True, ensure_ascii=False)
        except json.JSONDecodeError:
            text = raw
        return RawExtraction(
            document_id=entry.document_id,
            version=entry.version,
            text=_normalize(text),
            blocks=(),
        )


class FormatExtractor:
    """Répartiteur d'extraction par format natif."""

    def __init__(self) -> None:
        self._docling = DoclingExtractor()
        self._json = JsonExtractor()

    def extract_raw(self, entry: ManifestEntry) -> RawExtraction:
        if entry.format == Format.JSON:
            return self._json.extract_raw(entry)
        return self._docling.extract_raw(entry)


def _cache_key(mode: str, text: str) -> str:
    payload = json.dumps(
        {"schema": 1, "revision": REVISION, "mode": mode, "text": text},
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class Bge3Embedder:
    """Embeddings denses BGE-M3, normalisés, avec cache disque par hash."""

    def __init__(self, cache_dir: Path) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(str(_model_dir()))
        self._cache_dir = cache_dir
        self._cache_dir.mkdir(parents=True, exist_ok=True)

    @property
    def dimension(self) -> int:
        return int(self._model.get_embedding_dimension())

    def _encode(self, texts: list[str], mode: str) -> NDArray[np.float64]:
        pending: list[tuple[int, Path, str]] = []
        result: list[NDArray[np.float64]] = [np.empty(0)] * len(texts)
        for index, text in enumerate(texts):
            path = self._cache_dir / f"{_cache_key(mode, text)}.npy"
            if path.exists():
                result[index] = np.load(path)
            else:
                pending.append((index, path, text))

        if pending:
            vectors = self._model.encode(
                [text for _, _, text in pending],
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            for (index, path, _), vector in zip(pending, vectors):
                np.save(path, vector)
                result[index] = np.asarray(vector, dtype=np.float64)
        return np.stack(result)

    def encode_documents(self, texts: list[str]) -> NDArray[np.float64]:
        return self._encode(texts, mode="document")

    def encode_queries(self, texts: list[str]) -> NDArray[np.float64]:
        return self._encode(texts, mode="query")


def make_access_lab_all() -> Any:
    """Profil ``lab_all`` autorisant toutes les classifications."""
    from rag_chunking_lab.domain.acl import AccessContext, Classification

    return AccessContext(
        profile="lab_all",
        allowed_classifications=frozenset(Classification),
    )


class QdrantExactIndex:
    """Index Qdrant en recherche exacte, comparé à l'oracle NumPy.

    Le filtre ACL s'applique avant le top-K ; les scores égaux sont départagés
    côté Python par ``business_id`` pour reproduire l'ordre déterministe de
    l'oracle.
    """

    def __init__(
        self, *, url: str = "http://localhost:6333", collection: str | None = None
    ) -> None:
        from uuid import uuid4

        from qdrant_client import QdrantClient, models

        self._client = QdrantClient(url=url)
        self._models = models
        self._collection = collection or f"raglab_{uuid4().hex}"
        self._chunks_by_index: dict[int, Chunk] = {}

    def build(self, chunks: list[Chunk], vectors: NDArray[np.float64]) -> None:
        models = self._models
        if self._client.collection_exists(self._collection):
            self._client.delete_collection(self._collection)
        self._client.create_collection(
            collection_name=self._collection,
            vectors_config=models.VectorParams(
                size=int(vectors.shape[1]), distance=models.Distance.COSINE
            ),
        )
        self._chunks_by_index = {index: chunk for index, chunk in enumerate(chunks)}
        points = [
            models.PointStruct(
                id=index,
                vector=vectors[index].tolist(),
                payload={
                    "business_id": chunk.business_id,
                    "classification": chunk.classification.value,
                },
            )
            for index, chunk in enumerate(chunks)
        ]
        self._client.upsert(self._collection, points=points, wait=True)

    def search(
        self, query: NDArray[np.float64], k: int, access: AccessContext
    ) -> list[Hit]:
        models = self._models
        allowed = [
            classification.value
            for classification in list(Classification)
            if access.allows(classification)
        ]
        if not allowed:
            return []
        hits = self._client.query_points(
            collection_name=self._collection,
            query=query.tolist(),
            query_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="classification",
                        match=models.MatchAny(any=allowed),
                    )
                ]
            ),
            limit=k,
            search_params=models.SearchParams(exact=True),
        ).points

        ranked = sorted(
            hits, key=lambda hit: (-float(hit.score), hit.payload["business_id"])
        )
        result: list[Hit] = []
        for rank, hit in enumerate(ranked[:k], start=1):
            chunk = self._chunks_by_index.get(int(hit.id))
            if chunk is None:
                continue
            result.append(
                Hit(
                    chunk_id=chunk.id,
                    rank=rank,
                    score=float(hit.score),
                    document_id=chunk.document_id,
                    version=chunk.version,
                    classification=chunk.classification,
                    acl=chunk.acl,
                )
            )
        return result
