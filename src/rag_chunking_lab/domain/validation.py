"""Validation des partitions, des ACL et des preuves.

Fonctions pures de contrôle des invariants du laboratoire : isolation des
groupes de provenance entre partitions, absence de mélange ACL, bornes des
preuves sur le texte canonique.
"""

from __future__ import annotations

from collections.abc import Iterable

from rag_chunking_lab.domain.acl import AccessContext, Classification
from rag_chunking_lab.domain.document import CanonicalDocument, ManifestEntry
from rag_chunking_lab.domain.question import Question


def validate_partition_isolation(entries: Iterable[ManifestEntry]) -> list[str]:
    """Vérifie qu'aucun groupe de provenance n'est partagé entre partitions.

    Retourne la liste des violations (chaînes descriptives), vide si conforme.
    """
    groups: dict[str, set[str]] = {}
    for entry in entries:
        groups.setdefault(entry.provenance_group, set()).add(entry.split.value)

    violations = [
        f"groupe de provenance {group!r} présent dans {sorted(splits)}"
        for group, splits in groups.items()
        if len(splits) > 1
    ]
    return violations


def validate_acl_consistency(entries: Iterable[ManifestEntry]) -> list[str]:
    """Vérifie que la classification et les ACL d'un document sont cohérentes.

    Un document ``restricted_*`` doit porter une ACL non vide ; un document
    ``internal`` ne doit pas porter d'ACL restrictive.
    """
    violations: list[str] = []
    for entry in entries:
        is_restricted = entry.classification != Classification.INTERNAL
        if is_restricted and not entry.acl:
            violations.append(
                f"{entry.document_id} : classification {entry.classification.value} "
                "sans ACL."
            )
        if not is_restricted and entry.acl:
            violations.append(
                f"{entry.document_id} : classification internal avec ACL {sorted(entry.acl)}."
            )
    return violations


def validate_evidence_bounds(
    question: Question, canonical: dict[tuple[str, str], CanonicalDocument]
) -> list[str]:
    """Vérifie que chaque preuve pointe un document/version existant et des
    bornes valides dans le texte canonique correspondant."""
    violations: list[str] = []
    for set_index, evidence_set in enumerate(question.acceptable_evidence_sets):
        for evidence in evidence_set:
            key = (evidence.document_id, evidence.version)
            document = canonical.get(key)
            if document is None:
                violations.append(
                    f"{question.id} ensemble {set_index} : document/version "
                    f"{evidence.document_id} v{evidence.version} introuvable."
                )
                continue
            if evidence.end > len(document.text):
                violations.append(
                    f"{question.id} ensemble {set_index} : preuve "
                    f"[{evidence.start},{evidence.end}) hors du texte "
                    f"(longueur {len(document.text)})."
                )
    return violations


def access_allows_classification(
    context: AccessContext, classification: Classification
) -> bool:
    """Indique si un contexte d'accès autorise une classification."""
    return context.allows(classification)
