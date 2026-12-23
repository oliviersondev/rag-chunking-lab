"""Chunks et configuration de chunking."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from rag_chunking_lab.domain.acl import Classification
from rag_chunking_lab.domain.document import SourceSpan


class ChunkConfig(BaseModel):
    """Configuration canonique d'une stratégie de chunking.

    La configuration est sérialisée de façon déterministe pour produire un
    identifiant de chunk stable (voir ``chunk_id``).
    """

    model_config = ConfigDict(frozen=True)

    strategy: str
    max_tokens: int = Field(gt=0)
    overlap_ratio: float = Field(ge=0.0, lt=1.0)
    include_title_path: bool = False
    extra: dict[str, str | int | float | bool] = Field(default_factory=dict)


class Chunk(BaseModel):
    """Unité de texte indexée, avec provenance traçable.

    ``id`` est un identifiant déterministe (hash stable) ; ``business_id``
    conserve l'identifiant métier lisible. Les titres synthétiques ajoutés sont
    distingués des passages sources via ``is_synthetic_title``.
    """

    model_config = ConfigDict(frozen=True)

    id: str
    business_id: str
    config_id: str
    document_id: str
    version: str
    text: str
    token_count: int = Field(ge=0)
    spans: tuple[SourceSpan, ...] = ()
    section_path: tuple[str, ...] = ()
    classification: Classification
    acl: frozenset[str] = Field(default_factory=frozenset)
    parent_id: str | None = None
    is_synthetic_title: bool = False
