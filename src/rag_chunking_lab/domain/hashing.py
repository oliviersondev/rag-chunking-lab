"""Hashes déterministes : identifiants de chunks, de configurations et SHA-256.

Les identifiants de chunks sont stables pour une même entrée et configuration :
hash de la version de schéma, du document/version, de la configuration
canonique, de l'ordre, du texte et de la provenance. L'identifiant est un UUID
déterministe (compatible Qdrant) ; l'identifiant métier reste lisible.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from pathlib import Path

from rag_chunking_lab.domain.chunk import ChunkConfig

SCHEMA_VERSION = 1


def sha256_bytes(data: bytes) -> str:
    """Hash SHA-256 hexadécimal d'un contenu binaire."""
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    """Hash SHA-256 hexadécimal d'un fichier."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _canonical_json(value: object) -> str:
    """Sérialisation JSON déterministe (clés triées, séparateurs compacts)."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def config_id(config: ChunkConfig) -> str:
    """Identifiant stable d'une configuration de chunking."""
    payload = {
        "schema": SCHEMA_VERSION,
        "strategy": config.strategy,
        "max_tokens": config.max_tokens,
        "overlap_ratio": config.overlap_ratio,
        "include_title_path": config.include_title_path,
        "extra": config.extra,
    }
    return sha256_bytes(_canonical_json(payload).encode("utf-8"))


def chunk_id(
    *,
    config: ChunkConfig,
    document_id: str,
    version: str,
    order: int,
    text: str,
    spans: list[tuple[int, int]],
) -> str:
    """Identifiant déterministe (UUID) d'un chunk.

    ``spans`` est une liste de couples ``(start, end)`` dans l'ordre du chunk.
    """
    payload = {
        "schema": SCHEMA_VERSION,
        "config": config_id(config),
        "document_id": document_id,
        "version": version,
        "order": order,
        "text": text,
        "spans": spans,
    }
    digest = sha256_bytes(_canonical_json(payload).encode("utf-8"))
    return str(uuid.UUID(digest[:32]))


def business_chunk_id(document_id: str, version: str, order: int) -> str:
    """Identifiant métier lisible d'un chunk."""
    return f"{document_id}-v{version}-c{order:04d}"
