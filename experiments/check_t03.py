# ///  Sondes T03 — exécutées dans l'environnement experiments/ (torch CPU).
# ///  Voir experiments/pyproject.toml et docs/adr/001-stack-et-oracle-exact.md.
"""Sondes de faisabilité T03 : tokenizer, extraction PDF, embeddings denses, Qdrant.

Chaque sous-commande est indépendante et n'enchaîne que des vérifications locales
sur des entrées jouets. Rien ici ne constitue un résultat de benchmark.
"""

from __future__ import annotations

import argparse
import resource
from pathlib import Path
from time import perf_counter
from uuid import uuid4

REPO = "BAAI/bge-m3"
REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
PHRASES = [
    "Où trouver la procédure de télétravail ?",
    "Le plafond de remboursement est de 45 € par nuit.",
    "Après validation, relancez le service 🔧.",
]

_TOKENIZER_PATTERNS = [
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "sentencepiece.bpe.model",
    "config.json",
]
_EMBED_PATTERNS = _TOKENIZER_PATTERNS + [
    "pytorch_model.bin",
    "sentence_bert_config.json",
    "config_sentence_transformers.json",
    "modules.json",
    "1_Pooling/config.json",
]


def _snapshot(patterns: list[str]) -> Path:
    import fnmatch

    from huggingface_hub import snapshot_download

    started = perf_counter()
    local_dir = snapshot_download(
        repo_id=REPO,
        revision=REVISION,
        allow_patterns=patterns,
    )
    elapsed = perf_counter() - started
    total = sum(
        file.stat().st_size
        for file in Path(local_dir).rglob("*")
        if file.is_file()
        and any(
            fnmatch.fnmatch(file.name, pat)
            or fnmatch.fnmatch(file.relative_to(local_dir).as_posix(), pat)
            for pat in patterns
        )
    )
    print(f"Snapshot {REPO}@{REVISION[:12]} : {total / 1e6:.1f} Mio en {elapsed:.2f} s")
    return Path(local_dir)


def _maxrss_mib() -> int:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024


def cmd_tokenize() -> None:
    from tokenizers import Tokenizer
    from transformers import XLMRobertaTokenizer, XLMRobertaTokenizerFast

    local_dir = _snapshot(_TOKENIZER_PATTERNS)
    fast_json = Tokenizer.from_file(str(local_dir / "tokenizer.json"))
    fast_tf = XLMRobertaTokenizerFast.from_pretrained(str(local_dir))
    slow = XLMRobertaTokenizer.from_pretrained(str(local_dir))

    for phrase in PHRASES:
        by_json = fast_json.encode(phrase).ids
        by_fast = fast_tf(phrase, add_special_tokens=True)["input_ids"]
        by_slow = slow(phrase, add_special_tokens=True)["input_ids"]
        print(f"« {phrase[:32]}… » : {len(by_json)} tokens", end="")
        print(f" | json==fast:{by_json == by_fast} json==slow:{by_json == by_slow}")
        assert by_json == by_fast == by_slow, phrase


def cmd_pdf() -> None:
    from tempfile import TemporaryDirectory

    from docling.document_converter import DocumentConverter

    # ASCII uniquement : le PDF artisanal n'encode pas correctement les accents.
    # La conservation des textes accentués est vérifiée côté HTML dans
    # scripts/check_m0.py ; un vrai PDF accentué viendra du corpus (M1).
    content = "Le delai de remboursement est de 48 heures apres validation par le responsable."
    pdf = _minimal_pdf(content)
    with TemporaryDirectory() as directory:
        source = Path(directory) / "probe.pdf"
        source.write_bytes(pdf)
        started = perf_counter()
        converter = DocumentConverter()
        markdown = converter.convert(source).document.export_to_markdown()
        elapsed = perf_counter() - started
    assert "48 heures" in markdown, markdown
    print(
        f"Docling PDF (sans OCR) : « 48 heures » extrait, conversion en {elapsed:.2f} s."
    )
    print(markdown.strip())


def cmd_embed() -> None:
    import numpy as np
    from sentence_transformers import SentenceTransformer

    local_dir = _snapshot(_EMBED_PATTERNS)
    started = perf_counter()
    model = SentenceTransformer(str(local_dir))
    load_s = perf_counter() - started
    started = perf_counter()
    model.encode(PHRASES[:1], normalize_embeddings=True)
    warmup_ms = (perf_counter() - started) * 1000
    started = perf_counter()
    vectors = model.encode(PHRASES, normalize_embeddings=True)
    encode_ms = (perf_counter() - started) * 1000

    vectors = np.asarray(vectors)
    norms = np.linalg.norm(vectors, axis=1)
    print(f"Dimension : {vectors.shape[1]}")
    print(f"Normes L2 : {[round(n, 6) for n in norms]}")
    print(f"Valeurs finies : {bool(np.isfinite(vectors).all())}")
    print(
        f"Chargement : {load_s:.2f} s | échauffement : {warmup_ms:.2f} ms | "
        f"3 phrases : {encode_ms:.2f} ms | RAM max : {_maxrss_mib()} Mio"
    )
    assert vectors.shape[1] == 1024
    assert np.isfinite(vectors).all()
    np.testing.assert_allclose(norms, 1.0, rtol=0, atol=1e-5)
    cosine = vectors @ vectors.T
    print("Cosinus entre les trois phrases (illustratif, pas un résultat) :")
    print(np.round(cosine, 4))


def cmd_qdrant(url: str) -> None:
    import numpy as np
    from qdrant_client import QdrantClient, models

    client = QdrantClient(url=url)
    collection = f"t03_probe_{uuid4().hex}"
    vectors = [[1.0, 0.0], [3.0, 4.0], [0.0, 2.0], [1.0, 0.0]]
    query = [1.0, 0.0]
    client.create_collection(
        collection,
        vectors_config=models.VectorParams(size=2, distance=models.Distance.COSINE),
    )
    try:
        client.upsert(
            collection,
            points=[
                models.PointStruct(id=i, vector=v, payload={"allowed": i % 2 == 1})
                for i, v in enumerate(vectors)
            ],
            wait=True,
        )
        params = models.SearchParams(exact=True)
        hits = client.query_points(
            collection,
            query=query,
            search_params=params,
            query_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="allowed", match=models.MatchValue(value=True)
                    )
                ]
            ),
            limit=2,
        ).points
        oracle = np.array(
            [
                (np.asarray(vectors[hit.id], dtype=float) @ query)
                / (np.linalg.norm(vectors[hit.id]) * np.linalg.norm(query))
                for hit in hits
            ]
        )
        assert [hit.id for hit in hits] == [3, 1], [hit.id for hit in hits]
        np.testing.assert_allclose(
            [hit.score for hit in hits], oracle, rtol=0, atol=1e-6
        )
        print(
            f"Qdrant serveur exact : {url} | scores {[round(h.score, 6) for h in hits]}"
        )
        print("Filtre avant top-K et égalités conformes à l'oracle NumPy.")
    finally:
        client.delete_collection(collection)
        client.close()


def _minimal_pdf(text: str) -> bytes:
    """Rendu PDF d'une seule ligne de texte, police Helvetica (standard 14)."""

    text_bytes = text.encode("latin-1", errors="replace")
    escaped = (
        text_bytes.decode("latin-1")
        .replace("\\", r"\\")
        .replace("(", r"\(")
        .replace(")", r"\)")
    )
    stream = f"BT /F1 24 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>"
        ),
        b"<< /Length "
        + str(len(stream)).encode()
        + b" >>\nstream\n"
        + stream
        + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{index} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_pos = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets[1:]:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        b"trailer\n<< /Size "
        + str(len(objects) + 1).encode()
        + b" /Root 1 0 R >>\nstartxref\n"
        + str(xref_pos).encode()
        + b"\n%%EOF\n"
    )
    return bytes(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser(
        "tokenize", help="Parité du tokenizer (json / fast / sentencepiece)."
    )
    sub.add_parser("pdf", help="Extraction Docling d'un PDF minimal sans OCR.")
    sub.add_parser("embed", help="Embeddings denses BGE-M3 (télécharge les poids).")
    qdrant = sub.add_parser("qdrant", help="Parité serveur Qdrant contre NumPy.")
    qdrant.add_argument("--url", default="http://localhost:6333")
    args = parser.parse_args()
    if args.command == "tokenize":
        cmd_tokenize()
    elif args.command == "pdf":
        cmd_pdf()
    elif args.command == "embed":
        cmd_embed()
    elif args.command == "qdrant":
        cmd_qdrant(args.url)


if __name__ == "__main__":
    main()
