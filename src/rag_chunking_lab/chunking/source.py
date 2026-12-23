"""Source de chunking : texte extrait, provenance canonique et ACL (T11).

Un ``ChunkingSource`` regroupe, pour un document physique, le texte extrait à
découper, la correspondance caractère→offset canonique (``char_map``), la
classification/ACL du document et les éventuelles frontières d'accès internes.
Le découpage ne traverse jamais une frontière d'accès : aucun chunk ne mélange
des périmètres ACL différents.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from rag_chunking_lab.domain.acl import Classification


class ChunkingSource(BaseModel):
    """Document physique prêt à être découpé en chunks."""

    model_config = ConfigDict(frozen=True)

    document_id: str
    version: str
    classification: Classification
    acl: frozenset[str] = Field(default_factory=frozenset)
    text: str = ""
    char_map: tuple[int, ...] = ()
    access_boundaries: tuple[int, ...] = ()

    @property
    def char_map_length(self) -> int:
        return len(self.char_map)
