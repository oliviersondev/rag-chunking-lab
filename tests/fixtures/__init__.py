"""Fixtures minimales pour les tests unitaires (T08).

Ces fixtures sont de minuscules exemples indépendants du corpus pilote complet,
utilisés pour tester les modèles de domaine et les validations sans réseau.
"""

from __future__ import annotations

from datetime import date

from rag_chunking_lab.domain.acl import Classification
from rag_chunking_lab.domain.document import (
    CanonicalDocument,
    Family,
    Format,
    ManifestEntry,
    Split,
)

MINIMAL_MANIFEST_ENTRY = ManifestEntry(
    document_id="FIX-001",
    logical_document_id="FIX-001",
    version="1",
    family=Family.RH,
    provenance_group="fix-group",
    split=Split.PILOT,
    format=Format.MARKDOWN,
    classification=Classification.INTERNAL,
    acl=frozenset(),
    status="active",
    published_at=date(2026, 1, 1),
    raw_path="corpus/raw/FIX-001.md",
    canonical_path="corpus/canonical/FIX-001.json",
    raw_sha256="a" * 64,
)

MINIMAL_CANONICAL = CanonicalDocument(
    document_id="FIX-001",
    version="1",
    text="Le télétravail est autorisé deux jours par semaine.",
)
