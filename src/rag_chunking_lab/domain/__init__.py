"""Modèles de domaine et contrats du laboratoire.

Ce module définit les objets métier purs (sans entrées/sorties) partagés par
l'extraction, le chunking, l'indexation, le retrieval et l'évaluation. Les
modèles sont validés par Pydantic v2 et sérialisés en JSON/JSONL versionné.

Conventions (voir ``docs/methodology.md`` et ``docs/corpus-specification.md``) :

- texte canonique normalisé NFC, fins de ligne LF ;
- offsets Unicode semi-ouverts ``[start, end)`` comptés en points de code Python ;
- dates ISO 8601 ;
- identifiants de chunks déterministes (hash stable), compatibles Qdrant.
"""

from rag_chunking_lab.domain.acl import (
    AccessContext,
    Classification,
    access_allows,
)
from rag_chunking_lab.domain.chunk import Chunk, ChunkConfig
from rag_chunking_lab.domain.document import (
    AlignedRange,
    CanonicalBlock,
    CanonicalDocument,
    ExtractedBlock,
    ExtractedDocument,
    ManifestEntry,
    SourceSpan,
)
from rag_chunking_lab.domain.question import (
    Evidence,
    Question,
    QuestionType,
)
from rag_chunking_lab.domain.retrieval import Context, Hit

__all__ = [
    "AccessContext",
    "AlignedRange",
    "CanonicalBlock",
    "CanonicalDocument",
    "Chunk",
    "ChunkConfig",
    "Classification",
    "Context",
    "Evidence",
    "ExtractedBlock",
    "ExtractedDocument",
    "Hit",
    "ManifestEntry",
    "Question",
    "QuestionType",
    "SourceSpan",
    "access_allows",
]
