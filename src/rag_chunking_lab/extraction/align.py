"""Extraction et alignement vers le texte canonique (T09).

L'extraction produit un texte normalisé NFC/LF à partir du format natif (via un
adaptateur Docling ou JSON injecté). L'alignement retrouve, de façon exacte et
déterministe, les portions du texte extrait identiques au texte canonique, afin
de relier chaque chunk à ses spans sources.

Une portion du canonique non restituée n'est jamais devinée : elle est signalée
dans ``alignment_errors`` et réduit le plafond de couverture (voir
``coverage.py``). On ne compare ici que des sous-chaînes exactes.
"""

from __future__ import annotations

from difflib import SequenceMatcher

from pydantic import BaseModel, ConfigDict

from rag_chunking_lab.domain.document import (
    AlignedRange,
    ExtractedBlock,
    ExtractedDocument,
    SourceSpan,
)

# Taille maximale d'un extrait rapporté dans un message d'erreur.
_SNIPPET = 60


class RawExtraction(BaseModel):
    """Sortie brute d'un adaptateur d'extraction, avant alignement."""

    model_config = ConfigDict(frozen=True)

    document_id: str
    version: str
    text: str = ""
    blocks: tuple[ExtractedBlock, ...] = ()


class AlignResult(BaseModel):
    """Résultat de l'alignement d'un texte extrait vers le canonique."""

    model_config = ConfigDict(frozen=True)

    aligned_ranges: tuple[AlignedRange, ...] = ()
    source_spans: tuple[SourceSpan, ...] = ()
    alignment_errors: tuple[str, ...] = ()
    canonical_chars: int = 0
    aligned_chars: int = 0


def _merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Fusionne des intervalles semi-ouverts triés et contigus/chevauchants."""
    merged: list[tuple[int, int]] = []
    for start, end in sorted(intervals):
        if not merged:
            merged.append((start, end))
            continue
        last_start, last_end = merged[-1]
        if start <= last_end:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))
    return merged


def align_to_canonical(
    canonical_text: str,
    extracted_text: str,
    *,
    document_id: str,
    version: str,
) -> AlignResult:
    """Aligne le texte extrait sur le texte canonique par correspondance exacte.

    Utilise ``difflib.SequenceMatcher`` (sans ``autojunk``) pour obtenir les
    plages identiques. Chaque plage « equal » devient un ``AlignedRange`` ; les
    plages « delete »/« replace » signalent une perte d'extraction.
    """
    matcher = SequenceMatcher(a=canonical_text, b=extracted_text, autojunk=False)

    aligned_ranges: list[AlignedRange] = []
    errors: list[str] = []
    for operation, a0, a1, b0, b1 in matcher.get_opcodes():
        if operation == "equal":
            aligned_ranges.append(
                AlignedRange(
                    extracted_start=b0,
                    extracted_end=b1,
                    canonical_start=a0,
                    canonical_end=a1,
                )
            )
        elif operation in ("delete", "replace"):
            snippet = canonical_text[a0:a1]
            snippet = snippet if len(snippet) <= _SNIPPET else snippet[:_SNIPPET] + "…"
            errors.append(f"[{a0},{a1}) non restitué : {snippet!r}")

    source_spans = tuple(
        SourceSpan(document_id=document_id, version=version, start=start, end=end)
        for start, end in _merge_intervals(
            [(r.canonical_start, r.canonical_end) for r in aligned_ranges]
        )
    )

    aligned_chars = sum(r.canonical_end - r.canonical_start for r in aligned_ranges)
    return AlignResult(
        aligned_ranges=tuple(aligned_ranges),
        source_spans=source_spans,
        alignment_errors=tuple(errors),
        canonical_chars=len(canonical_text),
        aligned_chars=aligned_chars,
    )


def build_extracted_document(
    raw: RawExtraction,
    *,
    canonical_text: str,
    effective_acl: frozenset[str],
) -> ExtractedDocument:
    """Construit un ``ExtractedDocument`` à partir d'une extraction brute.

    Les erreurs d'alignement sont conservées sans jamais retirer le document.
    """
    result = align_to_canonical(
        canonical_text,
        raw.text,
        document_id=raw.document_id,
        version=raw.version,
    )
    return ExtractedDocument(
        document_id=raw.document_id,
        version=raw.version,
        text=raw.text,
        blocks=raw.blocks,
        aligned_ranges=result.aligned_ranges,
        source_spans=result.source_spans,
        alignment_errors=result.alignment_errors,
        effective_acl=effective_acl,
    )


def build_char_map(text: str, aligned_ranges: tuple[AlignedRange, ...]) -> list[int]:
    """Associe chaque caractère extrait à son offset canonique (ou -1).

    ``char_map[i]`` vaut l'offset canonique du caractère extrait ``text[i]``,
    ou -1 s'il n'a pas de provenance canonique (séparateur ou texte non aligné).
    """
    char_map = [-1] * len(text)
    for r in aligned_ranges:
        for index in range(r.extracted_start, r.extracted_end):
            char_map[index] = r.canonical_start + (index - r.extracted_start)
    return char_map
