"""Génération du corpus pilote M1 (T06–T08).

Produit, de façon déterministe et sans réseau :
- les six documents natifs (un par famille) dans ``corpus/raw/`` ;
- les représentations canoniques dans ``corpus/canonical/`` ;
- ``corpus/manifest.jsonl`` et ``corpus/facts.jsonl``.

Les textes canoniques sont la source de vérité : normalisés NFC, fins de ligne
LF, offsets en points de code. Les formats natifs (DOCX, XLSX, PDF, JSON, HTML,
Markdown) sont générés à partir de ces textes, puis hashés.

Ce script est autonome (aucune dépendance au package ``rag_chunking_lab``) et
s'exécute dans l'environnement ``experiments/``, qui fournit ``python-docx`` et
``openpyxl``. Les schémas JSON produits respectent les modèles de domaine
(``src/rag_chunking_lab/domain``).

Le pilote est réservé au développement ; il ne constitue pas un benchmark
représentatif. Les IDs réutilisent l'inventaire gelé
(``docs/corpus-specification.md``).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import unicodedata
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CORPUS_DIR = REPO_ROOT / "corpus"
RAW_DIR = CORPUS_DIR / "raw"
CANONICAL_DIR = CORPUS_DIR / "canonical"

# ---------------------------------------------------------------------------
# Registre de faits (vérité métier, indépendante des documents).
# ---------------------------------------------------------------------------

FACTS: list[dict[str, object]] = [
    {
        "fact_id": "RH-TT-001",
        "family": "rh",
        "value": "2 jours par semaine",
        "unit": "jours",
        "conditions": "après validation du responsable",
        "effective_from": "2026-09-01",
        "scope": "télétravail",
        "status": "active",
        "sources": ["RH-002"],
        "historical": [{"value": "1 jour par semaine", "source": "RH-001"}],
    },
    {
        "fact_id": "RH-TT-002",
        "family": "rh",
        "value": "3 jours par semaine",
        "unit": "jours",
        "conditions": "situation de handicap reconnue, après avis de la médecine du travail",
        "effective_from": "2026-09-01",
        "scope": "télétravail (exception)",
        "status": "active",
        "sources": ["RH-002"],
    },
    {
        "fact_id": "IT-VPN-001",
        "family": "it",
        "value": "openvpn --config novalys.ovpn",
        "unit": "commande",
        "conditions": "client OpenVPN installé",
        "effective_from": "2026-06-15",
        "scope": "installation VPN",
        "status": "active",
        "sources": ["IT-002"],
    },
    {
        "fact_id": "COM-TARIF-001",
        "family": "commercial",
        "value": "950",
        "unit": "EUR/jour",
        "conditions": "profil senior, prestation de conseil",
        "effective_from": "2026-01-01",
        "scope": "tarif journalier",
        "status": "active",
        "sources": ["COM-003"],
    },
    {
        "fact_id": "JUR-CGV-001",
        "family": "juridique",
        "value": "30 jours",
        "unit": "jours",
        "conditions": "délai de paiement, sauf clause 7.3",
        "effective_from": "2026-03-01",
        "scope": "conditions générales de vente",
        "status": "active",
        "sources": ["JUR-002"],
    },
    {
        "fact_id": "SUP-RESET-001",
        "family": "support",
        "value": "réinitialisation via le portail, puis relance du service",
        "unit": "procédure",
        "conditions": "compte actif, sinon escalade niveau 2",
        "effective_from": "2026-05-01",
        "scope": "réinitialisation de mot de passe",
        "status": "active",
        "sources": ["SUP-002"],
    },
]

# ---------------------------------------------------------------------------
# Contenus canoniques (texte de référence, gelé avant chunking).
# ---------------------------------------------------------------------------


def _nfc_lf(text: str) -> str:
    return unicodedata.normalize("NFC", text).replace("\r\n", "\n").replace("\r", "\n")


RH_002_TEXT = _nfc_lf(
    """# Politique de télétravail

## 1. Principe général

Le télétravail est autorisé à raison de deux jours par semaine, après validation du responsable hiérarchique.

## 2. Conditions d'éligibilité

Le télétravail est ouvert aux collaborateurs disposant d'un poste compatible et d'une connexion stable.

## 3. Exceptions

Les collaborateurs en situation de handicap reconnue peuvent bénéficier de trois jours de télétravail par semaine, après avis de la médecine du travail.

## 4. Date d'effet

La présente politique s'applique depuis le 1er septembre 2026.
"""
)

IT_002_TEXT = _nfc_lf(
    """# Installation du VPN

## Prérequis

Installer le client OpenVPN avant toute manipulation.

## Étapes

1. Télécharger le fichier de configuration `novalys.ovpn`.
2. Lancer la commande suivante :

```bash
openvpn --config novalys.ovpn
```

3. Saisir ses identifiants Novalys.
4. Vérifier la connexion avec `ping 10.0.0.1`.

## Dépannage

Si la connexion échoue, vérifier que le port 1194 est ouvert.
"""
)

COM_003_TEXT = _nfc_lf(
    """# Grille tarifaire

| Profil | Prestation | Tarif journalier |
|---|---|---|
| Junior | Développement | 550 EUR |
| Confirmé | Développement | 750 EUR |
| Senior | Conseil | 950 EUR |
| Expert | Architecture | 1200 EUR |
"""
)

JUR_002_TEXT = _nfc_lf(
    """# Conditions générales de vente

## 7. Paiement

Le paiement est dû à trente jours à compter de la date de facturation.

## 7.3. Exception

Pour les prestations de conseil, le délai de paiement est ramené à quinze jours, conformément à la clause 9.2.

## 9.2. Prestations de conseil

Les prestations de conseil sont facturées à l'issue de chaque mission.
"""
)

PRJ_004_TEXT = _nfc_lf(
    """# Export des tickets du projet Atlas

[
  {"id": "ATL-101", "status": "open", "title": "Configurer l'environnement", "assignee": "Alice"},
  {"id": "ATL-102", "status": "done", "title": "Rédiger le cadrage", "assignee": "Bob"},
  {"id": "ATL-103", "status": "open", "title": "Préparer la démo", "assignee": "Alice"}
]
"""
)

SUP_002_TEXT = _nfc_lf(
    """# Procédure de réinitialisation de mot de passe

## Cas nominal

1. Se connecter au portail interne.
2. Cliquer sur « Mot de passe oublié ».
3. Suivre le lien reçu par courriel.

## Cas particulier

Si le compte est désactivé, la réinitialisation est impossible : escalader au support de niveau 2.
"""
)

# ---------------------------------------------------------------------------
# Définition des six documents pilotes.
# ---------------------------------------------------------------------------

PILOT_DOCS: list[dict[str, object]] = [
    {
        "document_id": "RH-002",
        "logical_document_id": "RH-TT",
        "version": "2",
        "family": "rh",
        "provenance_group": "rh-teletravail",
        "split": "pilot",
        "format": "docx",
        "classification": "internal",
        "acl": [],
        "status": "active",
        "published_at": "2026-08-15",
        "effective_from": "2026-09-01",
        "text": RH_002_TEXT,
    },
    {
        "document_id": "IT-002",
        "logical_document_id": "IT-VPN",
        "version": "2",
        "family": "it",
        "provenance_group": "it-vpn",
        "split": "pilot",
        "format": "markdown",
        "classification": "restricted_it",
        "acl": ["it_team"],
        "status": "active",
        "published_at": "2026-06-15",
        "effective_from": "2026-06-15",
        "text": IT_002_TEXT,
    },
    {
        "document_id": "COM-003",
        "logical_document_id": "COM-TARIF",
        "version": "1",
        "family": "commercial",
        "provenance_group": "commercial-tarif",
        "split": "pilot",
        "format": "xlsx",
        "classification": "restricted_commercial",
        "acl": ["commercial_team"],
        "status": "active",
        "published_at": "2026-01-01",
        "effective_from": "2026-01-01",
        "text": COM_003_TEXT,
    },
    {
        "document_id": "JUR-002",
        "logical_document_id": "JUR-CGV",
        "version": "2",
        "family": "juridique",
        "provenance_group": "juridique-cgv",
        "split": "pilot",
        "format": "pdf",
        "classification": "restricted_legal",
        "acl": ["legal_team"],
        "status": "active",
        "published_at": "2026-02-20",
        "effective_from": "2026-03-01",
        "text": JUR_002_TEXT,
    },
    {
        "document_id": "PRJ-004",
        "logical_document_id": "PRJ-ATLAS-TICKETS",
        "version": "1",
        "family": "projets",
        "provenance_group": "projets-atlas",
        "split": "pilot",
        "format": "json",
        "classification": "restricted_project",
        "acl": ["atlas_team"],
        "status": "active",
        "published_at": "2026-07-01",
        "effective_from": "2026-07-01",
        "text": PRJ_004_TEXT,
    },
    {
        "document_id": "SUP-002",
        "logical_document_id": "SUP-RESET",
        "version": "1",
        "family": "support",
        "provenance_group": "support-reset",
        "split": "pilot",
        "format": "html",
        "classification": "internal",
        "acl": [],
        "status": "active",
        "published_at": "2026-05-01",
        "effective_from": "2026-05-01",
        "text": SUP_002_TEXT,
    },
]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _blocks_from_text(text: str) -> list[dict[str, object]]:
    """Découpe le texte canonique en blocs simples (paragraphes non vides).

    Les offsets sont calculés sur le texte complet. Découpe volontairement
    naïve : elle sert uniquement au pilote, l'extraction réelle (M2) produira
    des blocs structurés.
    """
    blocks: list[dict[str, object]] = []
    position = 0
    index = 0
    for line in text.split("\n"):
        start = position
        end = position + len(line)
        if line.strip():
            blocks.append(
                {
                    "index": index,
                    "kind": "paragraph",
                    "text": line,
                    "start": start,
                    "end": end,
                    "title_path": [],
                    "page": None,
                    "cell": None,
                }
            )
            index += 1
        position = end + 1  # +1 pour le saut de ligne
    return blocks


def _canonical_document(spec: dict[str, object]) -> dict[str, object]:
    text = str(spec["text"])
    return {
        "document_id": spec["document_id"],
        "version": spec["version"],
        "text": text,
        "blocks": _blocks_from_text(text),
    }


# ---------------------------------------------------------------------------
# Génération des formats natifs.
# ---------------------------------------------------------------------------


def _write_markdown(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def _write_html(path: Path, text: str) -> None:
    lines: list[str] = [
        "<!DOCTYPE html>",
        '<html lang="fr">',
        "<head>",
        '<meta charset="utf-8">',
        "<title>Document</title>",
        "</head>",
        "<body>",
    ]
    for line in text.split("\n"):
        if line.startswith("# "):
            lines.append(f"<h1>{line[2:]}</h1>")
        elif line.startswith("## "):
            lines.append(f"<h2>{line[3:]}</h2>")
        elif line.startswith("- "):
            lines.append(f"<li>{line[2:]}</li>")
        elif line.strip():
            lines.append(f"<p>{line}</p>")
    lines.append("</body>")
    lines.append("</html>")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_json(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def _write_docx(path: Path, text: str) -> None:
    import docx

    document = docx.Document()
    for line in text.split("\n"):
        if line.startswith("# "):
            document.add_heading(line[2:], level=1)
        elif line.startswith("## "):
            document.add_heading(line[3:], level=2)
        elif line.startswith("- "):
            document.add_paragraph(line[2:], style="List Bullet")
        elif line.strip():
            document.add_paragraph(line)
    document.save(str(path))


def _write_xlsx(path: Path, text: str) -> None:
    import openpyxl

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Tarifs"
    row_index = 1
    for line in text.split("\n"):
        if line.startswith("#"):
            continue
        if line.startswith("|"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if all(cell.startswith("---") for cell in cells):
                continue
            for col_index, cell in enumerate(cells, start=1):
                sheet.cell(row=row_index, column=col_index, value=cell)
            row_index += 1
    workbook.save(str(path))


def _write_pdf(path: Path, text: str) -> None:
    """PDF avec texte Unicode correctement extractible (reportlab)."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    pdf = canvas.Canvas(str(path), pagesize=A4)
    pdf.setTitle("Document")
    y = A4[1] - 72
    for line in text.split("\n"):
        if line.startswith("#"):
            line = line.lstrip("#").strip()
        if not line.strip():
            continue
        pdf.setFont("Helvetica", 12)
        pdf.drawString(72, y, line)
        y -= 18
        if y < 72:
            pdf.showPage()
            y = A4[1] - 72
    pdf.save()


_WRITERS = {
    "markdown": _write_markdown,
    "html": _write_html,
    "json": _write_json,
    "docx": _write_docx,
    "xlsx": _write_xlsx,
    "pdf": _write_pdf,
}

_EXTENSIONS = {
    "markdown": "md",
    "html": "html",
    "json": "json",
    "docx": "docx",
    "xlsx": "xlsx",
    "pdf": "pdf",
}


def generate() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    CANONICAL_DIR.mkdir(parents=True, exist_ok=True)

    manifest_entries: list[dict[str, object]] = []
    for spec in PILOT_DOCS:
        document_id = str(spec["document_id"])
        version = str(spec["version"])
        fmt = str(spec["format"])
        text = str(spec["text"])

        raw_path = RAW_DIR / f"{document_id}.{_EXTENSIONS[fmt]}"
        _WRITERS[fmt](raw_path, text)
        raw_sha256 = _sha256_file(raw_path)

        canonical = _canonical_document(spec)
        canonical_path = CANONICAL_DIR / f"{document_id}.json"
        canonical_path.write_text(
            json.dumps(canonical, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        canonical_sha256 = _sha256_file(canonical_path)

        manifest_entries.append(
            {
                "document_id": document_id,
                "logical_document_id": str(spec["logical_document_id"]),
                "version": version,
                "family": spec["family"],
                "provenance_group": str(spec["provenance_group"]),
                "split": spec["split"],
                "format": fmt,
                "classification": spec["classification"],
                "acl": list(spec["acl"]),
                "status": str(spec["status"]),
                "published_at": spec["published_at"],
                "effective_from": spec["effective_from"],
                "effective_to": None,
                "raw_path": str(raw_path.relative_to(REPO_ROOT)),
                "canonical_path": str(canonical_path.relative_to(REPO_ROOT)),
                "raw_sha256": raw_sha256,
                "canonical_sha256": canonical_sha256,
                "size_bytes": raw_path.stat().st_size,
            }
        )

    manifest_path = CORPUS_DIR / "manifest.jsonl"
    with manifest_path.open("w", encoding="utf-8") as handle:
        for entry in manifest_entries:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    facts_path = CORPUS_DIR / "facts.jsonl"
    with facts_path.open("w", encoding="utf-8") as handle:
        for fact in FACTS:
            handle.write(json.dumps(fact, ensure_ascii=False) + "\n")

    print(f"Généré {len(manifest_entries)} documents pilotes.")
    print(f"Manifeste : {manifest_path.relative_to(REPO_ROOT)}")
    print(f"Faits : {facts_path.relative_to(REPO_ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Vérifier sans écrire.")
    args = parser.parse_args()
    if args.check:
        for spec in PILOT_DOCS:
            text = str(spec["text"])
            assert text == _nfc_lf(text), f"{spec['document_id']} non NFC/LF"
        print("Contenus canoniques NFC/LF valides.")
        return
    generate()


if __name__ == "__main__":
    main()