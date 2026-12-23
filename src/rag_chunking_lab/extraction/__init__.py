"""Extraction : adaptateurs par format, alignement et couverture."""

from rag_chunking_lab.extraction.align import (
    AlignResult,
    RawExtraction,
    align_to_canonical,
    build_char_map,
    build_extracted_document,
)
from rag_chunking_lab.extraction.coverage import (
    CoverageReport,
    EvidenceLoss,
    compute_evidence_coverage,
    evidence_covered,
)

__all__ = [
    "AlignResult",
    "CoverageReport",
    "EvidenceLoss",
    "RawExtraction",
    "align_to_canonical",
    "build_char_map",
    "build_extracted_document",
    "compute_evidence_coverage",
    "evidence_covered",
]
