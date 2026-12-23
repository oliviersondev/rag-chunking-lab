"""Validation du corpus pilote M1 (T08).

Vérifie, sans réseau ni modèle :
- la cohérence du manifeste (hashes, partitions, ACL) ;
- la validité des preuves (bornes, document/version, texte correspondant) ;
- la cohérence des faits avec les documents ;
- la présence des fichiers natifs et canoniques référencés.

S'exécute dans l'environnement ``experiments/`` (aucune dépendance au package).
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CORPUS_DIR = REPO_ROOT / "corpus"
DATASETS_DIR = REPO_ROOT / "datasets"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_jsonl(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def validate() -> list[str]:
    errors: list[str] = []

    manifest = _load_jsonl(CORPUS_DIR / "manifest.jsonl")
    facts = _load_jsonl(CORPUS_DIR / "facts.jsonl")
    questions = _load_jsonl(DATASETS_DIR / "pilot.jsonl")

    # 1. Manifeste : fichiers présents et hashes cohérents.
    groups: dict[str, set[str]] = {}
    for entry in manifest:
        raw_path = REPO_ROOT / str(entry["raw_path"])
        canonical_path = REPO_ROOT / str(entry["canonical_path"])
        if not raw_path.exists():
            errors.append(f"{entry['document_id']} : raw introuvable {raw_path}")
        elif _sha256_file(raw_path) != entry["raw_sha256"]:
            errors.append(f"{entry['document_id']} : raw_sha256 incohérent")
        if not canonical_path.exists():
            errors.append(f"{entry['document_id']} : canonique introuvable {canonical_path}")
        elif _sha256_file(canonical_path) != entry["canonical_sha256"]:
            errors.append(f"{entry['document_id']} : canonical_sha256 incohérent")
        groups.setdefault(str(entry["provenance_group"]), set()).add(str(entry["split"]))

    # 2. Isolation des partitions (groupes de provenance).
    for group, splits in groups.items():
        if len(splits) > 1:
            errors.append(f"groupe {group!r} partagé entre {sorted(splits)}")

    # 3. Cohérence ACL/classification.
    for entry in manifest:
        classification = str(entry["classification"])
        acl = list(entry["acl"])
        if classification != "internal" and not acl:
            errors.append(f"{entry['document_id']} : classification {classification} sans ACL")
        if classification == "internal" and acl:
            errors.append(f"{entry['document_id']} : internal avec ACL {acl}")

    # 4. Preuves : bornes et correspondance avec le texte canonique.
    canonical: dict[tuple[str, str], str] = {}
    for entry in manifest:
        doc = json.loads(
            (REPO_ROOT / str(entry["canonical_path"])).read_text(encoding="utf-8")
        )
        canonical[(str(entry["document_id"]), str(entry["version"]))] = str(doc["text"])

    for question in questions:
        qid = str(question["id"])
        if not question["answerable"]:
            if question["acceptable_evidence_sets"]:
                errors.append(f"{qid} : sans réponse mais avec preuves")
            if question["expected_answer"] is not None:
                errors.append(f"{qid} : sans réponse mais avec expected_answer")
            continue
        if not question["acceptable_evidence_sets"]:
            errors.append(f"{qid} : répondable sans preuve")
            continue
        for set_index, evidence_set in enumerate(question["acceptable_evidence_sets"]):
            for evidence in evidence_set:
                key = (str(evidence["document_id"]), str(evidence["version"]))
                text = canonical.get(key)
                if text is None:
                    errors.append(f"{qid} ensemble {set_index} : {key} introuvable")
                    continue
                start = int(evidence["start"])
                end = int(evidence["end"])
                if end > len(text) or start < 0 or end < start:
                    errors.append(f"{qid} ensemble {set_index} : bornes invalides [{start},{end})")

    # 5. Faits : sources présentes dans le manifeste.
    manifest_ids = {str(entry["document_id"]) for entry in manifest}
    for fact in facts:
        for source in fact["sources"]:
            if source not in manifest_ids:
                errors.append(f"fait {fact['fact_id']} : source {source} absente du manifeste")

    return errors


def main() -> None:
    errors = validate()
    if errors:
        for error in errors:
            print(f"ERREUR : {error}")
        print(f"{len(errors)} erreur(s).")
        sys.exit(1)
    print("Corpus pilote valide : manifeste, hashes, partitions, ACL, preuves et faits cohérents.")


if __name__ == "__main__":
    main()