# ADR-001 — Socle Python et recherche dense exacte

**Statut :** accepté pour le socle léger ; validation d’exécution des adaptateurs expérimentaux en attente.

## Contexte

Le laboratoire doit isoler l’effet du chunking. Les tests de routine doivent fonctionner sans poids de modèles ni service. La machine M0 dispose de 12 CPU logiques, de 30 Gio de RAM (15 Gio disponibles lors du relevé) et de 270 Gio libres pour le dépôt. L’inférence GPU n’a pas été vérifiée.

## Décision

- Utiliser Python 3.12, uv et des lockfiles séparés pour le projet et la sonde, avec Ruff, mypy et pytest en CI. Garder les fonctions métier indépendantes des entrées/sorties ; injecter tokenizer, embedder et index. Pydantic reste le choix prévu pour la validation des contrats au M1.
- Retenir comme cible un seul backend d’embedding local : BGE-M3 dense via FlagEmbedding, en CPU et lots séquentiels pour le premier essai. Conserver les réglages de texte, de précision et de normalisation identiques entre stratégies.
- Utiliser une recherche exhaustive NumPy par cosinus comme oracle indépendant : filtrer les vecteurs autorisés avant le classement, puis départager les égalités sur un identifiant stable. Comparer Qdrant (`exact=true`) à cet oracle ; vérifier en particulier les égalités au rang K avant d’accepter la parité. L’index Qdrant en mémoire de la sonde ne valide pas le serveur.
- Garder Docling comme adaptateur d’extraction candidat. La sonde HTML utilise `docling-slim` et ne tire aucune conclusion sur le pipeline PDF ni sur l’alignement canonique.

| Composant | Version ou révision de référence M0 | Licence et niveau de vérification |
|---|---|---|
| [Docling](https://pypi.org/project/docling/2.159.1/) | `2.159.1` | MIT ; HTML testé avec `docling-slim[format-html]`, distribution complète seulement résolue |
| [BGE-M3](https://huggingface.co/BAAI/bge-m3/tree/5617a9f61b028005a4858fdac845db406aefb181) | `5617a9f61b028005a4858fdac845db406aefb181` | MIT ; tokenizer JSON testé avec [`tokenizers` 0.22.2](https://github.com/huggingface/tokenizers/tree/v0.22.2) (Apache-2.0) |
| [FlagEmbedding](https://pypi.org/project/FlagEmbedding/1.4.2/) | `1.4.2` | [MIT en amont](https://github.com/FlagOpen/FlagEmbedding/blob/master/LICENSE) ; résolu, inférence non exécutée |
| [Qdrant](https://github.com/qdrant/qdrant/releases/tag/v1.21.0) | serveur `v1.21.0`, [client `1.21.0`](https://pypi.org/project/qdrant-client/1.21.0/) | Apache-2.0 pour les deux ; client testé en mémoire uniquement |
| [NumPy](https://pypi.org/project/numpy/2.5.5/) | `2.5.5` | BSD-3-Clause et notices des composants distribués ; calcul cosinus vérifié sur trois vecteurs jouets |

## Alternatives et conséquences

- Un oracle fondé sur Qdrant ne fournirait pas de référence indépendante. L’index approximatif, l’hybride et Ollama restent hors de cette comparaison ; aucun modèle de remplacement n’est introduit.
- Isoler les dépendances expérimentales maintient la CI légère. La résolution par défaut inclut CUDA ; verrouiller un environnement CPU séparé avant d’installer la pile complète.
- La révision amont déclare des vecteurs de 1024 dimensions et une limite de 8192 tokens. Valider ces propriétés avec le backend réellement installé et vérifier les valeurs finies, la norme L2, les compteurs sur textes sérialisés et le refus explicite des entrées trop longues. Le temps de tokenisation M0 ne mesure pas l’inférence.
- Stocker localement, hors Git, les snapshots de poids et de tokenizer par révision, ainsi que les caches de Docling et d’embeddings. Charger des snapshots préapprovisionnés pendant les mesures ; aucun téléchargement implicite. Clé du cache d’embeddings : texte sérialisé, révision du modèle et du tokenizer, configuration effective (dont mode requête/document, préfixes, précision et normalisation). Consigner état du cache, versions et matériel à chaque mesure.
