"""Documents, manifeste, blocs canoniques et spans de provenance."""

from __future__ import annotations

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

from rag_chunking_lab.domain.acl import Classification


class Family(StrEnum):
    """Familles documentaires du corpus Novalys."""

    RH = "rh"
    IT = "it"
    COMMERCIAL = "commercial"
    JURIDIQUE = "juridique"
    PROJETS = "projets"
    SUPPORT = "support"


class Split(StrEnum):
    """Partition d'un document ou d'une question."""

    DEV = "dev"
    TEST = "test"
    PILOT = "pilot"


class Format(StrEnum):
    """Formats natifs supportés par le pilote et le corpus."""

    MARKDOWN = "markdown"
    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"
    HTML = "html"
    JSON = "json"
    TXT = "txt"


class ManifestEntry(BaseModel):
    """Entrée du manifeste : un document physique.

    Les versions physiques d'un même document partagent ``logical_document_id``
    mais ont des ``document_id`` distincts.
    """

    model_config = ConfigDict(frozen=True)

    document_id: str
    logical_document_id: str
    version: str
    family: Family
    provenance_group: str
    split: Split
    format: Format
    classification: Classification
    acl: frozenset[str] = Field(default_factory=frozenset)
    status: str = "active"
    published_at: date
    effective_from: date | None = None
    effective_to: date | None = None
    raw_path: str
    canonical_path: str
    raw_sha256: str
    canonical_sha256: str | None = None
    size_bytes: int | None = None

    @field_validator("raw_sha256")
    @classmethod
    def _sha256_is_hex(cls, value: str) -> str:
        if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            raise ValueError("raw_sha256 doit être un hash SHA-256 hexadécimal.")
        return value


class SourceSpan(BaseModel):
    """Span de provenance sur le texte canonique d'un document.

    Bornes semi-ouvertes ``[start, end)`` en points de code Unicode. Aucune
    provenance ne doit être inventée : le span référence un document et une
    version réels.
    """

    model_config = ConfigDict(frozen=True)

    document_id: str
    version: str
    start: int = Field(ge=0)
    end: int = Field(ge=0)

    @field_validator("end")
    @classmethod
    def _end_after_start(cls, value: int, info: ValidationInfo) -> int:
        start = info.data.get("start")
        if start is not None and value < start:
            raise ValueError("end doit être supérieur ou égal à start.")
        return value

    @property
    def length(self) -> int:
        return self.end - self.start


class CanonicalBlock(BaseModel):
    """Bloc ordonné du texte canonique gelé."""

    model_config = ConfigDict(frozen=True)

    index: int
    kind: str
    text: str
    start: int = Field(ge=0)
    end: int = Field(ge=0)
    title_path: tuple[str, ...] = ()
    page: int | None = None
    cell: str | None = None


class CanonicalDocument(BaseModel):
    """Représentation canonique de référence, indépendante du chunker.

    Texte UTF-8 normalisé NFC, fins de ligne LF, blocs ordonnés. Le texte est
    gelé avant chunking ; les preuves sont annotées sur ces offsets.
    """

    model_config = ConfigDict(frozen=True)

    document_id: str
    version: str
    text: str
    blocks: tuple[CanonicalBlock, ...] = ()

    @field_validator("text")
    @classmethod
    def _text_is_nfc_lf(cls, value: str) -> str:
        import unicodedata

        if value != unicodedata.normalize("NFC", value):
            raise ValueError("Le texte canonique doit être normalisé NFC.")
        if "\r\n" in value or "\r" in value:
            raise ValueError("Le texte canonique doit utiliser des fins de ligne LF.")
        return value


class ExtractedDocument(BaseModel):
    """Blocs réellement extraits et leur mapping vers les spans canoniques."""

    model_config = ConfigDict(frozen=True)

    document_id: str
    version: str
    blocks: tuple[CanonicalBlock, ...] = ()
    source_spans: tuple[SourceSpan, ...] = ()
    alignment_errors: tuple[str, ...] = ()
    effective_acl: frozenset[str] = Field(default_factory=frozenset)
