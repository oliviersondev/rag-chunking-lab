# rag-chunking-lab

Laboratoire de recherche documentaire sur corpus d’entreprise francophone fictif.
Voir la [feuille de route](docs/implementation-roadmap.md) et le [suivi](docs/progress.md).

## Vérifications locales

Avec Python 3.12 et uv (0.13.1 en CI) :

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check src tests scripts
uv run --locked mypy
uv run --locked pytest -m "not model"
```

Cette suite ne nécessite ni modèle ni service. Pour lancer le test d’installation seul :

```bash
uv run --locked pytest tests/unit/test_package.py::test_installed_package_is_importable
```
