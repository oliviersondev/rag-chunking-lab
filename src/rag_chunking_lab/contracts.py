"""Contrats d'interface du laboratoire (Protocols).

Les implémentations concrètes (Docling, BGE-M3, Qdrant, tokenizer XLMRoberta)
vivent dans l'environnement ``experiments/``. Les fonctions métier pures ne
dépendent que de ces protocoles, injectés par l'appelant, afin de rester
testables sans modèle ni service.

La recherche dense exacte porte sur des vecteurs cosinus ; l'oracle de
référence est NumPy (voir ``indexing.exact`` et ADR-001).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

import numpy as np
from numpy.typing import NDArray

from rag_chunking_lab.domain.acl import AccessContext
from rag_chunking_lab.domain.chunk import Chunk, ChunkConfig
from rag_chunking_lab.domain.document import ManifestEntry
from rag_chunking_lab.domain.retrieval import Hit
from rag_chunking_lab.extraction.align import RawExtraction

if TYPE_CHECKING:
    from rag_chunking_lab.chunking.source import ChunkingSource


class Tokenizer(Protocol):
    """Compte les tokens du texte réellement transmis au modèle.

    Le contrat inclut les tokens spéciaux ajoutés par le modèle selon son
    propre post-traitement ; aucune troncature silencieuse n'est tolérée.
    """

    def count(self, text: str) -> int: ...


class RawExtractor(Protocol):
    """Extrait le texte natif d'un document, sans alignement canonique."""

    def extract_raw(self, entry: ManifestEntry) -> RawExtraction: ...


class Chunker(Protocol):
    """Découpe le texte d'un document extrait en chunks selon une configuration."""

    def chunk(self, source: ChunkingSource, config: ChunkConfig) -> list[Chunk]: ...


class Embedder(Protocol):
    """Produit des vecteurs denses pour documents et requêtes.

    Les vecteurs retournés doivent être normalisés (norme L2 = 1) et finis ;
    mode requête et mode document sont séparés (préfixes éventuels inclus).
    """

    def encode_documents(self, texts: list[str]) -> NDArray[np.float64]: ...
    def encode_queries(self, texts: list[str]) -> NDArray[np.float64]: ...


class VectorIndex(Protocol):
    """Index exact de recherche par similarité cosinus, avec filtre ACL.

    Le filtre d'accès s'applique avant le top-K ; l'ordre des scores égaux est
    départagé de façon déterministe.
    """

    def build(self, chunks: list[Chunk], vectors: NDArray[np.float64]) -> None: ...
    def search(
        self, query: NDArray[np.float64], k: int, access: AccessContext
    ) -> list[Hit]: ...
