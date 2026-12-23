"""Résultats de retrieval : hits et contexte restitué."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from rag_chunking_lab.domain.acl import Classification
from rag_chunking_lab.domain.document import SourceSpan


class Hit(BaseModel):
    """Résultat de recherche : un chunk classé avec score et provenance."""

    model_config = ConfigDict(frozen=True)

    chunk_id: str
    rank: int = Field(ge=1)
    score: float
    document_id: str
    version: str
    classification: Classification
    acl: frozenset[str] = Field(default_factory=frozenset)


class Context(BaseModel):
    """Unités effectivement restituées à un budget de tokens donné."""

    model_config = ConfigDict(frozen=True)

    chunk_ids: tuple[str, ...] = ()
    spans: tuple[SourceSpan, ...] = ()
    serialized_text: str = ""
    budget_tokens: int = Field(ge=0)
    consumed_tokens: int = Field(ge=0)
