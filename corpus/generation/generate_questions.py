"""Génération des questions pilotes M1 (T07).

Produit ``datasets/pilot.jsonl`` : 18 questions (3 par famille), dont au moins
2 sans réponse, et quelques cas ACL distincts. Les preuves sont annotées sur
les offsets du texte canonique (calculés ici, jamais inventés à la main).

Le pilote est réservé au développement ; il ne constitue pas un benchmark
représentatif. Les questions test restent hors de ce fichier.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CANONICAL_DIR = REPO_ROOT / "corpus" / "canonical"
DATASETS_DIR = REPO_ROOT / "datasets"


def _load_text(document_id: str) -> str:
    path = CANONICAL_DIR / f"{document_id}.json"
    return json.loads(path.read_text(encoding="utf-8"))["text"]


def _span(document_id: str, version: str, phrase: str) -> dict[str, object]:
    text = _load_text(document_id)
    start = text.find(phrase)
    assert start >= 0, f"{phrase!r} introuvable dans {document_id}"
    return {
        "document_id": document_id,
        "version": version,
        "start": start,
        "end": start + len(phrase),
    }


def _evidence(document_id: str, version: str, *phrases: str) -> list[dict[str, object]]:
    return [_span(document_id, version, phrase) for phrase in phrases]


def _question(
    *,
    qid: str,
    family: str,
    type_: str,
    question: str,
    answerable: bool,
    expected_answer: str | None,
    evidence_sets: list[list[dict[str, object]]],
    tags: list[str] | None = None,
) -> dict[str, object]:
    return {
        "id": qid,
        "family": family,
        "split": "pilot",
        "type": type_,
        "tags": tags or [],
        "question": question,
        "answerable": answerable,
        "expected_answer": expected_answer,
        "acceptable_evidence_sets": evidence_sets,
        "as_of": None,
    }


QUESTIONS: list[dict[str, object]] = [
    # --- RH (exception) ---
    _question(
        qid="PILOT-RH-001",
        family="rh",
        type_="condition",
        question="Combien de jours de télétravail sont autorisés par semaine et sous quelle condition ?",
        answerable=True,
        expected_answer="Deux jours par semaine, après validation du responsable hiérarchique.",
        evidence_sets=[_evidence("RH-002", "2", "deux jours par semaine")],
        tags=["version"],
    ),
    _question(
        qid="PILOT-RH-002",
        family="rh",
        type_="condition",
        question="Quelle exception permet de télétravailler trois jours par semaine ?",
        answerable=True,
        expected_answer="Une situation de handicap reconnue, après avis de la médecine du travail.",
        evidence_sets=[_evidence("RH-002", "2", "trois jours de télétravail")],
        tags=["exception"],
    ),
    _question(
        qid="PILOT-RH-003",
        family="rh",
        type_="fact",
        question="Depuis quelle date la politique de télétravail s'applique-t-elle ?",
        answerable=True,
        expected_answer="Depuis le 1er septembre 2026.",
        evidence_sets=[_evidence("RH-002", "2", "1er septembre 2026")],
        tags=["date"],
    ),
    # --- IT (code) ---
    _question(
        qid="PILOT-IT-001",
        family="it",
        type_="procedure",
        question="Quelle commande permet de lancer la connexion VPN ?",
        answerable=True,
        expected_answer="openvpn --config novalys.ovpn",
        evidence_sets=[_evidence("IT-002", "2", "openvpn --config novalys.ovpn")],
        tags=["code"],
    ),
    _question(
        qid="PILOT-IT-002",
        family="it",
        type_="procedure",
        question="Comment vérifier que la connexion VPN fonctionne ?",
        answerable=True,
        expected_answer="Avec la commande ping 10.0.0.1.",
        evidence_sets=[_evidence("IT-002", "2", "ping 10.0.0.1")],
        tags=["code"],
    ),
    _question(
        qid="PILOT-IT-003",
        family="it",
        type_="fact",
        question="Quel port doit être ouvert pour que le VPN fonctionne ?",
        answerable=True,
        expected_answer="Le port 1194.",
        evidence_sets=[_evidence("IT-002", "2", "port 1194")],
        tags=["code"],
    ),
    # --- Commercial (tableau) ---
    _question(
        qid="PILOT-COM-001",
        family="commercial",
        type_="table",
        question="Quel est le tarif journalier d'un profil senior en prestation de conseil ?",
        answerable=True,
        expected_answer="950 EUR par jour.",
        evidence_sets=[_evidence("COM-003", "1", "Senior | Conseil | 950 EUR")],
        tags=["table"],
    ),
    _question(
        qid="PILOT-COM-002",
        family="commercial",
        type_="table",
        question="Quel est le tarif journalier d'un profil expert en architecture ?",
        answerable=True,
        expected_answer="1200 EUR par jour.",
        evidence_sets=[_evidence("COM-003", "1", "Expert | Architecture | 1200 EUR")],
        tags=["table"],
    ),
    _question(
        qid="PILOT-COM-003",
        family="commercial",
        type_="table",
        question="Quel est le tarif journalier d'un profil junior en développement ?",
        answerable=True,
        expected_answer="550 EUR par jour.",
        evidence_sets=[_evidence("COM-003", "1", "Junior | Développement | 550 EUR")],
        tags=["table"],
    ),
    # --- Juridique (renvoi) ---
    _question(
        qid="PILOT-JUR-001",
        family="juridique",
        type_="fact",
        question="Quel est le délai de paiement standard des CGV ?",
        answerable=True,
        expected_answer="Trente jours à compter de la date de facturation.",
        evidence_sets=[_evidence("JUR-002", "2", "trente jours")],
        tags=["renvoi"],
    ),
    _question(
        qid="PILOT-JUR-002",
        family="juridique",
        type_="condition",
        question="Quel délai de paiement s'applique aux prestations de conseil ?",
        answerable=True,
        expected_answer="Quinze jours, conformément à la clause 9.2.",
        evidence_sets=[_evidence("JUR-002", "2", "quinze jours")],
        tags=["renvoi", "exception"],
    ),
    _question(
        qid="PILOT-JUR-003",
        family="juridique",
        type_="fact",
        question="Quelle clause précise la facturation des prestations de conseil ?",
        answerable=True,
        expected_answer="La clause 9.2.",
        evidence_sets=[_evidence("JUR-002", "2", "clause 9.2")],
        tags=["renvoi"],
    ),
    # --- Projets (distracteur) ---
    _question(
        qid="PILOT-PRJ-001",
        family="projets",
        type_="fact",
        question="Qui est assigné au ticket ATL-101 ?",
        answerable=True,
        expected_answer="Alice.",
        evidence_sets=[_evidence("PRJ-004", "1", "ATL-101")],
        tags=["distracteur"],
    ),
    _question(
        qid="PILOT-PRJ-002",
        family="projets",
        type_="fact",
        question="Quel est le statut du ticket ATL-102 ?",
        answerable=True,
        expected_answer="done (terminé).",
        evidence_sets=[_evidence("PRJ-004", "1", "ATL-102")],
        tags=["distracteur"],
    ),
    _question(
        qid="PILOT-PRJ-003",
        family="projets",
        type_="fact",
        question="Qui est assigné au ticket ATL-103 ?",
        answerable=True,
        expected_answer="Alice.",
        evidence_sets=[_evidence("PRJ-004", "1", "ATL-103")],
        tags=["distracteur"],
    ),
    # --- Support (procédure) ---
    _question(
        qid="PILOT-SUP-001",
        family="support",
        type_="procedure",
        question="Comment réinitialiser son mot de passe via le portail ?",
        answerable=True,
        expected_answer="Cliquer sur « Mot de passe oublié » puis suivre le lien reçu par courriel.",
        evidence_sets=[_evidence("SUP-002", "1", "Mot de passe oublié")],
        tags=["procedure"],
    ),
    _question(
        qid="PILOT-SUP-002",
        family="support",
        type_="condition",
        question="Que faire si le compte est désactivé lors d'une réinitialisation ?",
        answerable=True,
        expected_answer="Escalader au support de niveau 2.",
        evidence_sets=[_evidence("SUP-002", "1", "compte est désactivé")],
        tags=["procedure", "exception"],
    ),
    # --- Sans réponse (2) ---
    _question(
        qid="PILOT-SUP-003",
        family="support",
        type_="unanswerable",
        question="Quel est le numéro de téléphone direct du support de niveau 2 ?",
        answerable=False,
        expected_answer=None,
        evidence_sets=[],
        tags=["unanswerable"],
    ),
    _question(
        qid="PILOT-RH-004",
        family="rh",
        type_="unanswerable",
        question="Quel est le montant de l'indemnité télétravail versée chaque mois ?",
        answerable=False,
        expected_answer=None,
        evidence_sets=[],
        tags=["unanswerable"],
    ),
]


def generate() -> None:
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    path = DATASETS_DIR / "pilot.jsonl"
    with path.open("w", encoding="utf-8") as handle:
        for question in QUESTIONS:
            handle.write(json.dumps(question, ensure_ascii=False) + "\n")
    print(f"Généré {len(QUESTIONS)} questions pilotes dans {path.relative_to(REPO_ROOT)}.")


def main() -> None:
    generate()


if __name__ == "__main__":
    main()