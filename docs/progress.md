# Suivi — RAG Chunking Lab

## M0 — Initialisation et faisabilité

- **T01 — Terminé.** Les quatre documents de cadrage et `AGENTS.md` sont présents ; ce journal ouvre le suivi. Proposition : `docs: intégrer le cadrage et le suivi du laboratoire`.
- **T02 — Terminé en local.** Package `src/rag_chunking_lab`, `uv.lock`, workflow GitHub Actions et test d’installation sans modèle ni service. Proposition : `build: initialiser le package et la CI légère`.
- **T03 — Partiel.** Matériel relevé, versions et licences consignées dans [ADR-001](adr/001-stack-et-oracle-exact.md). Sondes tokenizer, Docling HTML et Qdrant en mémoire réussies. Restent l’inférence, l’extraction complète et la vérification du serveur. Proposition : `test: ajouter les sondes de faisabilité M0`.
- **T04 — Partiel.** ADR-001 rédigé ; temps de tokenisation observé, temps d’inférence non mesuré. Proposition : `docs: consigner les décisions et blocages de M0`.

### Vérifications T02

- `uv lock` et `uv sync --locked` : succès avec uv 0.13.1 et CPython 3.12.3.
- `uv run --locked ruff check .`, `uv run --locked ruff format --check src tests scripts` et `uv run --locked mypy` : succès.
- `uv run --locked pytest -m "not model"` puis `uv run --locked pytest tests/unit/test_package.py::test_installed_package_is_importable` : 1 test réussi à chaque exécution.
- `uv build --out-dir /tmp/opencode/rag-chunking-lab-m0-dist` : wheel et archive source créées. Workflow hébergé non exécuté.

### Faisabilité T03–T04

- `lscpu`, `nproc`, `free -h`, `df -h . /tmp/opencode` : Intel i7-8750H x86_64, 12 CPU logiques, 30 Gio de RAM dont 15 disponibles, 270 Gio libres pour le dépôt ; `/tmp` est en mémoire (16 Gio libres). `docker version` et `docker compose version` : Docker 28.1.1, Compose v2.10.2 ; pas d’image Qdrant locale.
- `uv pip install --dry-run --python .venv/bin/python 'docling==2.159.1' 'qdrant-client==1.21.0' 'FlagEmbedding==1.4.2' 'numpy==2.5.5'` : résolution réussie sous Python 3.12.3, aucun paquet installé par cette commande. La résolution propose des dépendances CUDA ; ne pas la lancer telle quelle pour le pilote CPU.
- Sonde isolée, lockfile `scripts/check_m0.py.lock`. Pour reproduire la vérification légère depuis la racine :

  ```bash
  mkdir -p .cache/m0
  curl --fail --location --output .cache/m0/tokenizer.json \
    https://huggingface.co/BAAI/bge-m3/resolve/5617a9f61b028005a4858fdac845db406aefb181/tokenizer.json
  uv run --locked --python 3.12 scripts/check_m0.py .cache/m0/tokenizer.json
  ```

- Mesures de la sonde : **13, 11 et 14 tokens** sur trois phrases françaises, tokens spéciaux inclus, encodées en **0,78 ms** sur une exécution (hors chargement). Une entrée longue conserve **22 531 tokens** : le compteur ne masque pas un dépassement de la limite amont. Docling a conservé le titre et le paragraphe accentués du HTML de la sonde. Qdrant en mémoire a écarté le meilleur vecteur interdit et renvoyé les scores cosinus **0,6 et 0,0**, conformes à l’oracle NumPy dans la tolérance de `1e-6`.
- Le fichier de poids `pytorch_model.bin` annoncé par Hugging Face fait **2,27 Go** hors dépendances et n’a pas été téléchargé. Aucun vecteur BGE-M3 n’a été produit ; dimension, normes et débit d’inférence restent à mesurer. La sonde accepte `--qdrant-url` pour un serveur local dédié ; ce mode n’a pas été exécuté.
- Incohérence de cadrage à trancher avant annotation : l’exemple RH de `methodology.md` §4 attribue à `RH-001` v1 la règle des deux jours, alors que `corpus-specification.md` §§3/5 la rattache à la v2 (`RH-002`). L’exemple et le protocole restent inchangés.

**Reprise :** obtenir l’accord pour les poids et les dépendances lourdes, ou utiliser un snapshot déjà disponible sur la machine cible. Vérifier le pipeline PDF Docling sans OCR et la sonde sur le serveur Qdrant épinglé, puis chronométrer l’inférence CPU sur les trois phrases de la sonde en contrôlant dimension, valeurs finies, normes et parité du tokenizer. Relever le pic de RAM et séparer chargement et passages après échauffement. Soumettre M0 à validation avant d’ouvrir M1.
