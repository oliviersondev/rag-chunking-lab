"""Mesure de la couverture extractible des preuves (T10).

Une preuve annotée sur le canonique est « extractible » si sa plage est
entièrement couverte par l'union des spans alignés du document extrait. Les
pertes sont conservées et rapportées ; les questions ne sont jamais retirées.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from rag_chunking_lab.domain.document import ExtractedDocument, SourceSpan
from rag_chunking_lab.domain.question import Evidence, Question


class EvidenceLoss(BaseModel):
    """Preuve non intégralement extractible, avec la raison."""

    model_config = ConfigDict(frozen=True)

    question_id: str
    set_index: int
    evidence: Evidence
    covered: bool
    reason: str = ""


def _span_covered(spans: tuple[SourceSpan, ...], start: int, end: int) -> bool:
    """Indique si ``[start, end)`` est couvert par l'union des spans triés."""
    for span in spans:
        if span.start <= start < span.end:
            return end <= span.end
        if span.start > start:
            break
    return False


def evidence_covered(document: ExtractedDocument | None, evidence: Evidence) -> bool:
    """Indique si une preuve est intégralement couverte par l'extraction.

    Les offsets des preuves sont exprimés sur le texte canonique ; la couverture
    se déduit donc uniquement des spans sources alignés, jamais de la longueur du
    texte extrait.
    """
    if document is None:
        return False
    return _span_covered(document.source_spans, evidence.start, evidence.end)


class CoverageReport(BaseModel):
    """Plafond de couverture lié à l'extraction, par question et agrégé."""

    model_config = ConfigDict(frozen=True)

    evidence_total: int = 0
    evidence_covered: int = 0
    question_total: int = 0
    question_covered: int = 0
    losses: tuple[EvidenceLoss, ...] = ()

    @property
    def evidence_coverage(self) -> float:
        if self.evidence_total == 0:
            return 1.0
        return self.evidence_covered / self.evidence_total

    @property
    def question_coverage(self) -> float:
        if self.question_total == 0:
            return 1.0
        return self.question_covered / self.question_total


def compute_evidence_coverage(
    questions: list[Question],
    extracted: dict[tuple[str, str], ExtractedDocument],
) -> CoverageReport:
    """Calcule le plafond de couverture extractible des questions répondables.

    Une question répondable est couverte si au moins un de ses ensembles de
    preuves acceptables est intégralement couvert. Les questions sans réponse
    sont exclues (elles n'ont pas de preuve à couvrir).
    """
    evidence_total = 0
    evidence_covered_count = 0
    question_total = 0
    question_covered = 0
    losses: list[EvidenceLoss] = []

    for question in questions:
        if not question.answerable:
            continue
        question_total += 1

        best_set_covered = False
        for set_index, evidence_set in enumerate(question.acceptable_evidence_sets):
            set_covered = True
            for evidence in evidence_set:
                evidence_total += 1
                document = extracted.get((evidence.document_id, evidence.version))
                covered = evidence_covered(document, evidence)
                if covered:
                    evidence_covered_count += 1
                else:
                    set_covered = False
                    losses.append(
                        EvidenceLoss(
                            question_id=question.id,
                            set_index=set_index,
                            evidence=evidence,
                            covered=False,
                            reason=(
                                "document introuvable"
                                if document is None
                                else "plage non couverte par l'extraction"
                            ),
                        )
                    )
            if set_covered:
                best_set_covered = True

        if best_set_covered:
            question_covered += 1

    return CoverageReport(
        evidence_total=evidence_total,
        evidence_covered=evidence_covered_count,
        question_total=question_total,
        question_covered=question_covered,
        losses=tuple(losses),
    )
