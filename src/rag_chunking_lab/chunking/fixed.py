"""Stratégie C01 : fenêtres fixes de tokens, avec overlap optionnel (T11).

Découpe le texte extrait en fenêtres de ``max_tokens`` comptés par le tokenizer
réel. Les fenêtres ne traversent ni les frontières d'accès
(``access_boundaries``) ni les frontières de document. Le découpage est exact :
chaque caractère d'une fenêtre est reporté à son span canonique via
``char_map`` ; aucun caractère n'est tronqué silencieusement, un bloc long est
subdivisé par tokens.

Pour P0, ``overlap_ratio=0.0`` (aucun recouvrement). Le recouvrement partage
des tokens entre fenêtres successives mais reste confiné à la même frontière
d'accès.
"""

from __future__ import annotations

from itertools import pairwise

from rag_chunking_lab.chunking.source import ChunkingSource
from rag_chunking_lab.contracts import Tokenizer
from rag_chunking_lab.domain.chunk import Chunk, ChunkConfig
from rag_chunking_lab.domain.document import SourceSpan
from rag_chunking_lab.domain.hashing import business_chunk_id, chunk_id, config_id


class FixedChunker:
    """Chunker C01 : fenêtres fixes de tokens."""

    def __init__(self, tokenizer: Tokenizer) -> None:
        self._tokenizer = tokenizer

    def chunk(self, source: ChunkingSource, config: ChunkConfig) -> list[Chunk]:
        if config.strategy != "fixed":
            raise ValueError(
                f"FixedChunker attend strategy='fixed', reçu {config.strategy!r}."
            )
        text = source.text
        length = len(text)
        if length == 0:
            return []

        boundaries = self._boundaries(source)
        config_hint = f"{source.document_id} v{source.version}"
        chunks: list[Chunk] = []
        order = 0

        for segment_start, segment_end in pairwise(boundaries):
            position = segment_start
            while position < segment_end:
                window_length = self._window_length(
                    text, position, segment_end, config.max_tokens
                )
                if window_length == 0:
                    raise ValueError(
                        f"max_tokens={config.max_tokens} insuffisant pour un "
                        f"token minimal dans {config_hint} ; aucun dépassement "
                        "silencieux toléré."
                    )
                end = position + window_length
                chunks.append(self._make_chunk(source, config, order, position, end))
                order += 1

                if end >= segment_end:
                    break
                overlap = self._overlap_chars(
                    text, position, end, config.max_tokens, config.overlap_ratio
                )
                next_position = end - overlap
                position = max(next_position, end - window_length + 1)
        return chunks

    def _boundaries(self, source: ChunkingSource) -> list[int]:
        length = len(source.text)
        raw = [0, length]
        raw.extend(b for b in source.access_boundaries if 0 < b < length)
        return sorted(set(raw))

    def _window_length(self, text: str, position: int, limit: int, budget: int) -> int:
        max_length = limit - position
        if self._tokenizer.count(text[position:limit]) <= budget:
            return max_length
        if self._tokenizer.count(text[position : position + 1]) > budget:
            return 0
        low, high = 1, max_length
        while low + 1 < high:
            mid = (low + high) // 2
            if self._tokenizer.count(text[position : position + mid]) <= budget:
                low = mid
            else:
                high = mid
        return low

    def _overlap_chars(
        self, text: str, start: int, end: int, max_tokens: int, ratio: float
    ) -> int:
        overlap_tokens = int(ratio * max_tokens)
        if overlap_tokens <= 0:
            return 0
        window = text[start:end]
        window_len = len(window)
        if self._tokenizer.count(window) <= overlap_tokens:
            return window_len
        if self._tokenizer.count(window[-1:]) > overlap_tokens:
            return 0
        low, high = 0, window_len
        while low + 1 < high:
            mid = (low + high) // 2
            if self._tokenizer.count(window[-mid:]) <= overlap_tokens:
                low = mid
            else:
                high = mid
        return low

    def _make_chunk(
        self,
        source: ChunkingSource,
        config: ChunkConfig,
        order: int,
        start: int,
        end: int,
    ) -> Chunk:
        text = source.text[start:end]
        spans = _spans_from_char_map(
            source.char_map, start, end, source.document_id, source.version
        )
        token_count = self._tokenizer.count(text)
        configuration_id = config_id(config)
        return Chunk(
            id=chunk_id(
                config=config,
                document_id=source.document_id,
                version=source.version,
                order=order,
                text=text,
                spans=[(span.start, span.end) for span in spans],
            ),
            business_id=business_chunk_id(source.document_id, source.version, order),
            config_id=configuration_id,
            document_id=source.document_id,
            version=source.version,
            text=text,
            token_count=token_count,
            spans=tuple(spans),
            section_path=(),
            classification=source.classification,
            acl=source.acl,
        )


def _spans_from_char_map(
    char_map: tuple[int, ...], start: int, end: int, document_id: str, version: str
) -> list[SourceSpan]:
    """Reconstitue les spans canoniques contigus couverts par ``char_map``."""
    spans: list[SourceSpan] = []
    cursor: int | None = None
    expected: int | None = None

    def close() -> None:
        nonlocal cursor, expected
        if cursor is not None and expected is not None:
            spans.append(
                SourceSpan(
                    document_id=document_id,
                    version=version,
                    start=cursor,
                    end=expected + 1,
                )
            )
        cursor = None
        expected = None

    for index in range(start, min(end, len(char_map))):
        offset = char_map[index]
        if offset < 0:
            close()
            continue
        if cursor is None or expected is None or offset != expected + 1:
            close()
            cursor = offset
        expected = offset
    close()
    return spans
