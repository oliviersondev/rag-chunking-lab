"""Stratégies de chunking (C01 pour le moment)."""

from rag_chunking_lab.chunking.fixed import FixedChunker
from rag_chunking_lab.chunking.source import ChunkingSource

__all__ = ["ChunkingSource", "FixedChunker"]
