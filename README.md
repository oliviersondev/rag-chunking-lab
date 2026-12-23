# rag-chunking-lab

Laboratoire de recherche documentaire sur corpus d’entreprise francophone fictif.
Voir la [feuille de route](docs/implementation-roadmap.md) et le [suivi](docs/progress.md).

## Vérifications locales

Avec Python 3.12 et uv (0.13.1 en CI) :

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check src tests scripts experiments
uv run --locked mypy
uv run --locked pytest -m "not model"
```

Cette suite ne nécessite ni modèle ni service. Pour lancer le test d’installation seul :

```bash
uv run --locked pytest tests/unit/test_package.py::test_installed_package_is_importable
```

## Environnement de faisabilité

La pile lourde (torch CPU, `sentence-transformers`, Docling, Qdrant) vit dans un
projet uv distinct, `experiments/`, avec son propre lockfile. Les sondes M0 s’y
lancent avec :

```bash
uv sync --project experiments --locked
uv run --project experiments --locked python experiments/check_t03.py tokenize
uv run --project experiments --locked python experiments/check_t03.py pdf
uv run --project experiments --locked python experiments/check_t03.py embed
docker compose up -d && uv run --project experiments --locked python experiments/check_t03.py qdrant
docker compose down
```

Les poids de BGE-M3 (~2,3 Go) et les caches Docling/tokenizer sont stockés sous
`.cache/` (ignorés par Git).

## Corpus pilote (M1)

Le pilote de six documents (un par famille) se génère et se valide dans
l'environnement `experiments/` (qui fournit `python-docx`, `openpyxl` et
`reportlab`) :

```bash
uv run --project experiments --locked python corpus/generation/generate.py
uv run --project experiments --locked python corpus/generation/generate_questions.py
uv run --project experiments --locked python corpus/generation/validate.py
```

Les artefacts versionnés sont `corpus/{raw,canonical,manifest.jsonl,facts.jsonl}`
et `datasets/pilot.jsonl`. Le pilote est réservé au développement ; il ne
constitue pas un benchmark représentatif.

## Baseline P0 (M2)

L'extraction, l'alignement, le chunking (C01, 512 tokens), les embeddings
BGE-M3 et la recherche exacte NumPy s'exécutent dans l'environnement
`experiments/` (qui dépend désormais du package principal). Les poids du
modèle doivent être approvisionnés localement sous `.cache/` (voir M0).

```bash
# Extraction + alignement + couverture extractible des preuves
uv run --project experiments --locked python experiments/extract_pilot.py
# Baseline P0 de bout en bout (artefacts dans results/p0-pilot-…/)
uv run --project experiments --locked python experiments/run_p0.py
```

Les fonctions métier pures (`extraction`, `chunking`, `indexing`, `runner`)
restent testées hors modèle dans la suite unitaire du package principal
(`pytest -m "not model"`).
