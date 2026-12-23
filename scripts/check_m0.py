# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#   "docling-slim[format-html]==2.159.1",
#   "numpy==2.5.5",
#   "qdrant-client==1.21.0",
#   "tokenizers==0.22.2",
# ]
# ///
"""Sondes M0 sur des entrées jouets, sans poids ni données du corpus."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import uuid4

import numpy as np
from docling.datamodel.base_models import InputFormat
from docling.document_converter import DocumentConverter
from qdrant_client import QdrantClient, models
from tokenizers import Tokenizer


def check_tokenizer(path: Path) -> None:
    tokenizer = Tokenizer.from_file(str(path))
    tokenizer.no_truncation()
    tokenizer.no_padding()
    texts = [
        "Où trouver la procédure de télétravail ?",
        "Le plafond est de 45 € par nuit.",
        "Après validation, relancez le service 🔧.",
    ]
    started = perf_counter()
    encoded = tokenizer.encode_batch(texts, add_special_tokens=True)
    elapsed_ms = (perf_counter() - started) * 1000
    counts = [len(item.ids) for item in encoded]
    without_specials = tokenizer.encode_batch(texts, add_special_tokens=False)
    for item, plain in zip(encoded, without_specials, strict=True):
        assert item.tokens[0] == "<s>" and item.tokens[-1] == "</s>"
        assert len(item.ids) == len(plain.ids) + 2
    long_count = len(tokenizer.encode((texts[0] + " ") * 2048).ids)
    assert long_count > 8192
    print(f"Tokenizer : {counts} tokens ; lot encodé en {elapsed_ms:.2f} ms.")
    print(f"Entrée longue : {long_count} tokens avant contrôle de la limite.")


def check_html() -> None:
    with TemporaryDirectory() as directory:
        source = Path(directory) / "probe.html"
        source.write_text(
            '<html lang="fr"><head><meta charset="utf-8"></head>'
            "<body><h1>Procédure</h1><p>Le délai est de 48 heures.</p></body></html>",
            encoding="utf-8",
        )
        converter = DocumentConverter(allowed_formats=[InputFormat.HTML])
        markdown = converter.convert(source).document.export_to_markdown()
    headings = [
        line.lstrip("# ") for line in markdown.splitlines() if line.startswith("#")
    ]
    assert "Procédure" in headings, markdown
    assert "Le délai est de 48 heures." in markdown, markdown
    print("Docling : titre et paragraphe accentués conservés sur un HTML local.")


def check_index(
    client: QdrantClient, search_params: models.SearchParams | None
) -> None:
    collection = f"m0_probe_{uuid4().hex}"
    vectors = [[1.0, 0.0], [3.0, 4.0], [0.0, 2.0]]
    query = [1.0, 0.0]
    client.create_collection(
        collection,
        vectors_config=models.VectorParams(size=2, distance=models.Distance.COSINE),
    )
    try:
        client.upsert(
            collection,
            points=[
                models.PointStruct(
                    id=index, vector=vector, payload={"allowed": index > 0}
                )
                for index, vector in enumerate(vectors)
            ],
            wait=True,
        )
        top_hit = client.query_points(
            collection, query=query, search_params=search_params, limit=1
        ).points[0]
        assert top_hit.id == 0
        hits = client.query_points(
            collection,
            query=query,
            search_params=search_params,
            query_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="allowed", match=models.MatchValue(value=True)
                    )
                ]
            ),
            limit=2,
        ).points
        allowed_vectors = np.array(vectors[1:])
        oracle = (allowed_vectors @ query) / (
            np.linalg.norm(allowed_vectors, axis=1) * np.linalg.norm(query)
        )
        assert [hit.id for hit in hits] == [1, 2]
        np.testing.assert_allclose(
            [hit.score for hit in hits], oracle, rtol=0, atol=1e-6
        )
        print(
            f"Qdrant : filtre avant top-K, scores {[round(hit.score, 6) for hit in hits]}."
        )
    finally:
        client.delete_collection(collection)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "tokenizer", type=Path, help="Fichier tokenizer.json de BGE-M3."
    )
    parser.add_argument("--qdrant-url", help="Serveur Qdrant local dédié à la sonde.")
    args = parser.parse_args()
    check_tokenizer(args.tokenizer)
    check_html()
    client = (
        QdrantClient(url=args.qdrant_url)
        if args.qdrant_url
        else QdrantClient(":memory:")
    )
    try:
        search_params = models.SearchParams(exact=True) if args.qdrant_url else None
        check_index(client, search_params)
    finally:
        client.close()


if __name__ == "__main__":
    main()
