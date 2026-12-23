# RAG Chunking Lab

## Démarrage

- Les [vérifications du README](README.md#vérifications-locales) reproduisent la CI légère : Python 3.12, `uv sync --locked`, puis lint, format, types et tests unitaires hors modèle. La CLI `rag-lab` de la feuille de route reste une cible.
- La pile lourde vit dans le projet uv distinct `experiments/` (lockfile séparé, torch CPU). Les sondes de faisabilité se lancent avec `uv run --project experiments --locked python experiments/check_t03.py <tokenize|pdf|embed|qdrant>` ; les poids BGE-M3 et caches sont ignorés par Git sous `.cache/`. N’ajoute pas de dépendances expérimentales au lockfile principal.
- Avant toute modification, lire la [feuille de route](docs/implementation-roadmap.md) (tickets ordonnés et critères de sortie), la [méthodologie](docs/methodology.md) (protocole et métriques), la [spécification du corpus](docs/corpus-specification.md) (inventaire, faits et annotations) et les [sources](docs/sources.md) (stratégies C01–C06 et hypothèses H01–H08). Signaler les contradictions et proposer un ADR avant de changer le protocole.
- Traiter un ticket à la fois. Tenir `docs/progress.md` à jour avec les décisions, commandes réellement exécutées, résultats, blocages et prochain ticket. Garder les tests unitaires hors réseau et les tests avec modèle réel séparés de la CI rapide.
- Valider le pilote avant le benchmark complet. Demander un accord explicite avant tout push, téléchargement volumineux ou recours à un service externe payant. Versionner le lockfile, le corpus fictif et ses annotations ; exclure les poids de modèles, caches, secrets et gros artefacts intermédiaires.

## Invariants du laboratoire

- La comparaison initiale porte sur la recherche dense exacte, sans génération ni reranking. P0 utilise C01 (512 tokens, sans recouvrement). Le critère principal est le *Complete Evidence Rate* sur le contexte effectivement restitué à 2048 tokens ; compter le texte sérialisé avec le tokenizer réel, sans troncature silencieuse.
- Indexer le texte extrait ; annoter les preuves sur le canonique gelé (NFC, fins de ligne LF, offsets semi-ouverts en points de code Unicode, par document et version). Relier les deux par des spans traçables. Un passage non aligné ne compte pas comme preuve ; conserver la question et rapporter la perte d’extraction.
- Isoler `dev` et `test` par groupe de provenance (versions, dérivés et quasi-doublons ensemble), avec un index par partition. Le pilote sert au développement. Réserver les questions `test` au runner final et geler les configurations avant de les évaluer.
- Appliquer les ACL avant le top-K et les revérifier lors de l’expansion parent-enfant. Aucun chunk ni parent ne doit mélanger des périmètres d’accès différents.
