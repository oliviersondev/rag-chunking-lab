"""Extraction et alignement du corpus pilote (T09–T10).

Extrait les six documents pilotes, écrit ``corpus/extracted/<document_id>.json``,
puis affiche l'alignement par document et le plafond de couverture extractible
des preuves. Aucune question n'est retirée : les pertes sont rapportées telles
quelles.

Exécution : ``uv run --project experiments --locked python experiments/extract_pilot.py``
"""

from __future__ import annotations

from adapters import FormatExtractor
from common import REPO_ROOT, build_extracted_documents, load_questions

from rag_chunking_lab.extraction.coverage import compute_evidence_coverage
from rag_chunking_lab.serialize import model_to_jsonable, write_json


def main() -> None:
    extractor = FormatExtractor()
    extracted = build_extracted_documents(extractor)

    out_dir = REPO_ROOT / "corpus" / "extracted"
    out_dir.mkdir(parents=True, exist_ok=True)

    print("Alignement par document :")
    for (document_id, version), document in extracted.items():
        covered_chars = sum(span.end - span.start for span in document.source_spans)
        print(
            f"  {document_id} v{version} : {covered_chars} caractères couverts, "
            f"{len(document.alignment_errors)} pertes d'extraction."
        )
        write_json(out_dir / f"{document_id}.json", model_to_jsonable(document))

    questions = load_questions(REPO_ROOT / "datasets" / "pilot.jsonl")
    coverage = compute_evidence_coverage(questions, extracted)
    print(
        f"\nCouverture extractible : {coverage.evidence_covered}/"
        f"{coverage.evidence_total} preuves "
        f"({coverage.evidence_coverage:.0%}) ; "
        f"{coverage.question_covered}/{coverage.question_total} questions "
        f"({coverage.question_coverage:.0%})."
    )
    if coverage.losses:
        for loss in coverage.losses:
            print(
                f"  - {loss.question_id} ensemble {loss.set_index} "
                f"{loss.evidence.document_id} v{loss.evidence.version} "
                f"[{loss.evidence.start},{loss.evidence.end}): {loss.reason}"
            )


if __name__ == "__main__":
    main()
