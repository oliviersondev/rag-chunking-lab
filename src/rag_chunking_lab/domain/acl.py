"""Contrôle d'accès et classifications.

Les ACL s'appliquent au niveau document ou bloc. Un chunk ne doit jamais
mélanger des périmètres d'accès différents ; les filtres s'appliquent avant le
top-K et sont revérifiés lors de l'expansion parent-enfant.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class Classification(StrEnum):
    """Niveaux de classification proposés par la spécification du corpus."""

    INTERNAL = "internal"
    RESTRICTED_HR = "restricted_hr"
    RESTRICTED_LEGAL = "restricted_legal"
    RESTRICTED_IT = "restricted_it"
    RESTRICTED_COMMERCIAL = "restricted_commercial"
    RESTRICTED_PROJECT = "restricted_project"


class AccessContext(BaseModel):
    """Périmètre d'accès d'un profil de laboratoire.

    ``allowed_classifications`` liste les classifications lisibles par le
    profil. Le profil ``lab_all`` (benchmark principal) autorise toutes les
    classifications de sa partition.
    """

    profile: str
    allowed_classifications: frozenset[Classification] = Field(
        default_factory=frozenset
    )

    def allows(self, classification: Classification) -> bool:
        return classification in self.allowed_classifications


def access_allows(context: AccessContext, classification: Classification) -> bool:
    """Indique si un contexte d'accès autorise une classification donnée."""
    return context.allows(classification)
