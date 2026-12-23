"""Questions d'évaluation et preuves annotées."""

from __future__ import annotations

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from rag_chunking_lab.domain.document import Family, Split


class QuestionType(StrEnum):
    """Types de questions du jeu d'évaluation."""

    FACT = "fact"
    CONDITION = "condition"
    PROCEDURE = "procedure"
    TABLE = "table"
    EXACT_REFERENCE = "exact_reference"
    MULTI_PASSAGE = "multi_passage"
    MULTI_DOCUMENT = "multi_document"
    UNANSWERABLE = "unanswerable"


class Evidence(BaseModel):
    """Preuve minimale suffisante : un passage annoté sur le canonique."""

    model_config = ConfigDict(frozen=True)

    document_id: str
    version: str
    start: int = Field(ge=0)
    end: int = Field(ge=0)


class Question(BaseModel):
    """Question d'évaluation.

    ``acceptable_evidence_sets`` est une liste d'ensembles alternatifs ; chaque
    ensemble est une liste de preuves. Un seul ensemble entièrement couvert
    suffit. Pour une question sans réponse : ``answerable=False``,
    ``expected_answer`` est ``None`` et ``acceptable_evidence_sets`` est vide.
    """

    model_config = ConfigDict(frozen=True)

    id: str
    family: Family
    split: Split
    type: QuestionType
    tags: tuple[str, ...] = ()
    question: str
    answerable: bool
    expected_answer: str | None = None
    acceptable_evidence_sets: tuple[tuple[Evidence, ...], ...] = ()
    as_of: date | None = None

    @property
    def is_unanswerable(self) -> bool:
        return not self.answerable
