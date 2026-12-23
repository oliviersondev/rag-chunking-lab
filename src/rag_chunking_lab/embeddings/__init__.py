"""Embeddings denses.

Le contrat ``Embedder`` (voir ``rag_chunking_lab.contracts``) est injecté ; son
implémentation BGE-M3 vit dans l'environnement ``experiments/``. Ce module
n'expose que le type de contrat, sans dépendance lourde.
"""

from rag_chunking_lab.contracts import Embedder

__all__ = ["Embedder"]
