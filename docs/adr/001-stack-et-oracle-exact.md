# ADR-001 — Socle Python et recherche dense exacte

**Statut :** accepté. Pile validée par les sondes T03 (voir « Vérification »).

## Contexte

Le laboratoire doit isoler l’effet du chunking. Les tests de routine doivent fonctionner sans poids de modèles ni service. La machine M0 dispose de 12 CPU logiques, de 30 Gio de RAM (15 Gio disponibles lors du relevé) et de 270 Gio libres pour le dépôt. L’inférence GPU n’a pas été vérifiée.

## Décision

- Utiliser Python 3.12, uv et des lockfiles séparés pour le projet et pour la pile expérimentale, avec Ruff, mypy et pytest en CI. Garder les fonctions métier indépendantes des entrées/sorties ; injecter tokenizer, embedder et index. Pydantic reste le choix prévu pour la validation des contrats au M1.
- Retenir comme cible un seul backend d’embedding local : BGE-M3 dense via `sentence-transformers`, en CPU et lots séquentiels pour le premier essai. Conserver les réglages de texte, de précision et de normalisation identiques entre stratégies. `FlagEmbedding` (mis en avant initialement) n’est pas retenu au M0 : son `encode` dense produit la même sortie CLS-normalisée mais tire tout un outillage (`datasets`, `ir-datasets`, `peft`) inutile à la recherche dense seule ; `sentence-transformers` est déjà une dépendance transitive et charge `BAAI/bge-m3` nativement (modules `1_Pooling` + `2_Normalize`).
- Utiliser une recherche exhaustive NumPy par cosinus comme oracle indépendant : filtrer les vecteurs autorisés avant le classement, puis départager les égalités sur un identifiant stable. Comparer Qdrant (`exact=true`) à cet oracle ; vérifier en particulier les égalités au rang K avant d’accepter la parité.
- Garder Docling comme adaptateur d’extraction candidat. La sérialisation canonique, l’alignement des blocs extraits et l’OCR restent hors périmètre M0.

| Composant | Version ou révision de référence M0 | Licence et niveau de vérification |
|---|---|---|
| [Docling](https://pypi.org/project/docling/2.159.1/) | `2.159.1` (**serveur** : `docling-core 2.110.0`, `docling-parse 7.29.1`, `docling-slim 2.159.1`) | MIT ; HTML et PDF (couche texte, sans OCR) testés |
| [BGE-M3](https://huggingface.co/BAAI/bge-m3/tree/5617a9f61b028005a4858fdac845db406aefb181) | `5617a9f61b028005a4858fdac845db406aefb181` | MIT ; tokenizer et embeddings denses testés |
| [sentence-transformers](https://pypi.org/project/sentence-transformers/6.3.0/) | `6.3.0` | Apache-2.0 ; inférence dense exécutée |
| [torch](https://pypi.org/project/torch/2.16.0/) | `2.16.0+cpu` (index CPU) | BSD-3-Clause et notices ; inférence CPU exécutée |
| [transformers](https://pypi.org/project/transformers/5.15.1/) | `5.15.1` | Apache-2.0 ; charge le tokenizer XLMRoberta de BGE-M3 |
| [Qdrant](https://github.com/qdrant/qdrant/releases/tag/v1.21.0) | serveur `v1.21.0`, [client `1.21.0`](https://pypi.org/project/qdrant-client/1.21.0/) | Apache-2.0 ; recherche exacte serveur comparée à l’oracle |
| [NumPy](https://pypi.org/project/numpy/2.5.5/) | `2.5.5` | BSD-3-Clause et notices des composants distribués ; oracle cosinus vérifié |

## Vérification (sondes T03)

- **Tokenizer** : `tokenizers` 0.22.2 (JSON), `XLMRobertaTokenizerFast` et `XLMRobertaTokenizer` (sentencepiece) donnent les mêmes identifiants, tokens spéciaux inclus, sur trois phrases françaises (13, 13 et 14 tokens). Aucun écart.
- **Embeddings denses** : dimension **1024**, normes L2 exactement **1,0**, valeurs toutes finies. Chargement à chaud 2,76 s, premier encodage 291 ms, 3 phrases en 250 ms sur CPU, pic mémoire mesuré 2,6 Gio. Les poids font **2,27 Gio** (un seul `pytorch_model.bin`) ; téléchargement 47,5 s sur cette machine.
- **Docling** : un PDF minimal (couche texte, sans OCR) est converti ; conversion à froid ~47 s (inclut le premier chargement des poids de mise en page), ~8–10 s à chaud. Le HTML accentué est conservé (voir `scripts/check_m0.py`). Le PDF artisanal de la sonde n’encode pas les accents correctement : la fidélité des accents PDF sera revalidée sur un vrai PDF du corpus (M1).
- **Qdrant** : le serveur `v1.21.0` (Docker) avec `exact=true` restitue les scores cosinus **1,0 et 0,6**, identiques à l’oracle NumPy à la précision flottante, filtre appliqué avant le top-K, égalités traitées sans couverture croisée.

## Alternatives et conséquences

- Un oracle fondé sur Qdrant ne fournirait pas de référence indépendante. L’index approximatif, l’hybride et Ollama restent hors de cette comparaison ; aucun modèle de remplacement n’est introduit.
- Isoler les dépendances expérimentales maintient la CI légère : la résolution par défaut inclut CUDA, d’où l’index CPU dédié et le projet `experiments/` séparé.
- Limites du modèle à respecter : entrée maximale de **8192 tokens** (`max_position_embeddings = 8194`) ; le tokenizer `tokenizers` ne tronque pas silencieusement (vérifié sur une entrée longue), donc le chunker doit contrôler explicitement les budgets et refuser ce qui dépasse. Compter le texte réellement transmis au modèle, préfixes et tokens spéciaux inclus.
- Stocker localement, hors Git, les snapshots de poids et de tokenizer par révision, ainsi que les caches de Docling et d’embeddings. Charger des snapshots préapprovisionnés pendant les mesures ; aucun téléchargement implicite. Clé du cache d’embeddings : texte sérialisé, révision du modèle et du tokenizer, configuration effective (dont mode requête/document, préfixes, précision et normalisation). Consigner état du cache, versions et matériel à chaque mesure.