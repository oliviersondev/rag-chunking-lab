# Suivi — RAG Chunking Lab

## M0 — Initialisation et faisabilité

- **T01 — Terminé.** Les quatre documents de cadrage et `AGENTS.md` sont présents ; ce journal ouvre le suivi. Proposition : `docs: intégrer le cadrage et le suivi du laboratoire`.
- **T02 — Terminé.** Package `src/rag_chunking_lab`, `uv.lock`, workflow GitHub Actions et test d’installation sans modèle ni service. Proposition : `build: initialiser le package et la CI légère`.
- **T03 — Terminé.** Matériel relevé, pile expérimentale vérifiée, versions et licences consignées dans [ADR-001](adr/001-stack-et-oracle-exact.md). Sondes tokenizer, Docling (HTML + PDF sans OCR), embeddings BGE-M3 et serveur Qdrant réussies. Proposition : `test: valider la faisabilité M0`.
- **T04 — Terminé.** ADR-001 à jour ; lot de 3 phrases chronométré en inférence CPU. Proposition : `docs: consigner les décisions de faisabilité`. **M0 validé ; M1 non démarré.**

### Décisions actées

- **M0 validé** (go). Chargeur d'embeddings **`sentence-transformers`** confirmé (ADR-001), révision BGE-M3 `5617a9…` inchangée.
- **ADR-002** — arbitrage de l'exemple RH : option A, la preuve pointe `RH-002` v2 (voir [ADR-002](adr/002-correction-exemple-teletravail.md)) et `methodology.md` §4 a été corrigé en conséquence.

### Vérifications T02

- `uv lock` et `uv sync --locked` : succès avec uv 0.13.1 et CPython 3.12.3.
- `uv run --locked ruff check .`, `uv run --locked ruff format --check src tests scripts experiments` et `uv run --locked mypy` : succès.
- `uv run --locked pytest -m "not model"` puis `uv run --locked pytest tests/unit/test_package.py::test_installed_package_is_importable` : 1 test réussi à chaque exécution.
- `uv build --out-dir /tmp/opencode/rag-chunking-lab-m0-dist` : wheel et archive source créées. Workflow hébergé non exécuté.

### Faisabilité T03–T04

- **Matériel** (`lscpu`, `nproc`, `free -h`, `df -h`) : Intel i7-8750H x86_64, 12 CPU logiques, 30 Gio de RAM dont 15 disponibles, 270 Gio libres ; `/tmp` en mémoire. Docker 28.1.1, Compose v2.10.2.
- **Environnement expérimental** : projet uv distinct `experiments/` (lockfile séparé, torch CPU via l’index `download.pytorch.org/whl/cpu`). Résolution réussie : `torch 2.16.0+cpu`, `torchvision 0.29.2+cpu`, `transformers 5.15.1`, `sentence-transformers 6.3.0`, `docling 2.159.1`, `qdrant-client 1.21.0`, `tokenizers 0.22.2`, `numpy 2.5.5`. Sonde `experiments/check_t03.py`.
- **Tokenizer** : `tokenizers` (JSON), `XLMRobertaTokenizerFast` et `XLMRobertaTokenizer` (sentencepiece) donnent les mêmes identifiants, tokens spéciaux inclus, sur trois phrases françaises (13, 13, 14 tokens). Snapshot tokenizer seul : 22,2 Mio.
- **Embeddings denses** : dimension **1024**, normes L2 **1,0**, valeurs finies. Chargement à chaud 2,76 s, premier encodage 291 ms, 3 phrases en 250 ms, pic mémoire 2,6 Gio. Poids : 2,27 Gio (`pytorch_model.bin`) téléchargés en 47,5 s.
- **Docling** : PDF minimal (couche texte, sans OCR) converti — à froid ~47 s (premier chargement des poids), ~8–10 s à chaud. HTML accentué préservé (`scripts/check_m0.py`). *Limite de la sonde :* le PDF artisanal n’encode pas correctement les accents ; la fidélité PDF accentuée sera revalidée sur un vrai PDF du corpus (M1).
- **Qdrant** : serveur `v1.21.0` via `docker compose` ; `exact=true` renvoie les scores cosinus **1,0 et 0,6** identiques à l’oracle NumPy, filtre avant top-K, égalités sans couverture croisée.
- **Limites du modèle** : entrée max 8192 tokens (`max_position_embeddings` 8194) ; le tokenizer ne tronque pas silencieusement (entrée longue conservée à 22 531 tokens) — le chunker devra refuser explicitement tout dépassement.
- **Décision de chargeur** : `sentence-transformers` plutôt que FlagEmbedding pour le dense seul (même sortie CLS-normalisée, sans l’outillage `datasets`/`ir-datasets`/`peft`). Documenté dans ADR-001.
- **Incohérence de cadrage tranchée** : l'exemple RH de `methodology.md` §4 pointait `RH-001` v1 pour la règle « deux jours », alors que `corpus-specification.md` §§3/5 la rattache à la v2 (`RH-002`). Résolu par [ADR-002](adr/002-correction-exemple-teletravail.md) (option A) : l'exemple pointe désormais `RH-002` v2.

**Reprise (M1) :** T05 modèles/schémas/hashes, T06 pilote de 6 documents, T07 questions pilotes, T08 validation des formats. Coder au registre de faits : `RH-001` v1 = 1 jour hebdomadaire (archivée) ; `RH-002` v2 = 2 jours après validation du responsable (depuis le 1er septembre 2026). Ne pas générer le corpus complet ni lancer de benchmark ; geler au fil de l'eau les conventions du protocole (partitions, ACL, profondeur candidate, égalités au rang K) à leur jalon respectif.