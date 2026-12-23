# RAG Chunking Lab — Méthodologie expérimentale

Version : 0.1 — 23 décembre 2026

Statut : proposition de protocole, avant expérimentation

Document associé : [sources.md](sources.md)

## 1. Objectif

Déterminer quelles stratégies de chunking conviennent aux différentes familles documentaires d'une entreprise, en mesurant la qualité de récupération des preuves, les coûts et les contraintes opérationnelles. Produire un guide reproductible, non un classement universel des stratégies.

## 2. Périmètre

La première phase évalue uniquement le retrieval dense exact. Aucun LLM génératif ni reranker ne doit influencer les résultats. Les recherches hybrides, HNSW et la génération seront des extensions séparées. La stratégie parent-enfant sera évaluée à budget de restitution égal.

## 3. Hypothèses et expériences

| ID | Hypothèse à vérifier | Comparaison |
|---|---|---|
| H01 | La structure améliore le retrieval des procédures | Fixe vs structurel |
| H02 | Le recouvrement réduit les pertes aux frontières | 0 %, 10 %, puis 20 % |
| H03 | Le sémantique aide sur la prose non structurée | Phrases vs sémantique |
| H04 | Les titres désambiguïsent les sections | Même découpage avec/sans chemin de titres |
| H05 | Les petits chunks localisent mieux mais perdent parfois des conditions | 128, 256, 512, 1024 tokens |
| H06 | Le parent-enfant améliore la couverture du contexte | Restitution simple vs parent, budget égal |
| H07 | Un découpage spécialisé préserve les relations des tableaux | Texte linéarisé vs lignes avec en-têtes |
| H08 | Une stratégie par famille surpasse une stratégie globale | Sélection sur développement, comparaison sur test |

Ces hypothèses ne constituent pas des résultats acquis.

## 4. Corpus et jeu d'évaluation

Corpus fictif francophone : RH, IT, commercial, juridique, projets, support. Proposition initiale : 60 documents, 10 par famille, et 180 questions, 30 par famille. Prévoir documents courts et longs, versions obsolètes, titres ambigus, tableaux, exceptions et distracteurs réalistes. Les données seront synthétiques, sans secrets ni données personnelles réelles.

Répartir les documents par groupes de provenance (versions et quasi-doublons ensemble) en développement et test, environ 60/40. Répartir les questions selon les groupes sources ; les questions multi-documents ne doivent pas traverser les partitions. Chaque partition dispose de son index et de distracteurs comparables. Une expérience complémentaire sur index commun pourra mesurer la concurrence documentaire réelle. Ne pas consulter les résultats du test pendant le réglage.

Types de questions : fait simple, condition/exception, procédure, tableau, référence exacte, synthèse multi-passages, multi-documents et absence de réponse. Prévoir au moins 10 % de questions sans réponse, à analyser séparément.

### Annotation

Annoter les preuves sur la représentation canonique des documents, avant chunking. Une preuve est un passage minimal suffisant pour établir un fait, avec offsets Unicode semi-ouverts [start,end), identifiant de document et version. Une question peut nécessiter plusieurs preuves ou accepter plusieurs ensembles alternatifs. Vérifier manuellement les annotations et les réponses ; faire relire un échantillon par un second annotateur si possible.

Exemple de structure JSON (illustratif, offsets à générer réellement) :

```json
{
  "id": "RH-Q001",
  "family": "rh",
  "split": "dev",
  "type": "condition",
  "question": "Dans quelles conditions le télétravail est-il autorisé ?",
  "answerable": true,
  "expected_answer": "Deux jours par semaine après validation du responsable.",
  "acceptable_evidence_sets": [[{"document_id": "RH-001", "version": "1", "start": 120, "end": 195}]]
}
```

## 5. Pipeline commun

1. Extraire les documents vers une représentation structurée (titres, paragraphes, tableaux, code, pages).
2. Nettoyer sans détruire les structures utiles ; conserver une correspondance vers les sources.
3. Appliquer le chunker et produire les métadonnées de provenance.
4. Calculer les embeddings, avec modèle et paramètres identiques.
5. Indexer et rechercher les K résultats par similarité cosinus exacte.
6. Évaluer les passages récupérés et enregistrer les résultats bruts.

Chaque chunk contient un ID stable pour sa configuration, document_id, version, section_path, source_spans, texte, nombre de tokens, configuration et classification. Les titres ajoutés sont distingués des passages sources. Aucun chunk ne traverse des documents ou des périmètres d'accès différents.

## 6. Stratégies et paramètres

| ID | Stratégie | Paramètres |
|---|---|---|
| C01 | Fenêtres fixes de tokens | Taille, overlap |
| C02 | Regroupement de phrases | Budget maximal, overlap de phrases |
| C03 | Structurelle | Sections et blocs, subdivision des sections trop longues |
| C04 | Récursive | Séparateurs ordonnés, budget, overlap |
| C05 | Sémantique | Similarité des phrases adjacentes, seuil, tailles min/max |
| C06 | Parent-enfant | Taille enfant, taille parent, déduplication et expansion |

Pour C05, point de départ : seuil moyenne moins écart-type des similarités adjacentes, avec garde-fous sur documents courts et homogènes. Pour C06, commencer avec enfants de 256 tokens et parents de 1024 tokens maximum. Ces valeurs sont provisoires.

Mesurer les tailles avec le tokenizer réel du modèle, titres et préfixes inclus. Interdire la troncature silencieuse. Les phrases ou blocs trop longs nécessitent une subdivision documentée. Rapporter les tailles réellement obtenues et l'overlap effectif.

### Plan progressif

- P0 : contrôle extraction, annotations, tokenizer et baseline C01 à 512 tokens, sans overlap.
- P1 : C01 à C04, budgets 256 et 512, overlap 0 et 10 % lorsque pertinent ; C05 aux mêmes budgets maximaux, sans overlap initial. Ne pas dupliquer artificiellement les configurations équivalentes.
- P2 : sur développement seulement, étendre les configurations prometteuses à 128/1024 tokens, 20 % d'overlap, titres et seuils sémantiques alternatifs ; tester le traitement spécialisé des tableaux.
- P3 : comparer C06 aux meilleures configurations simples avec budgets de contexte identiques.
- P4 : figer une configuration globale et une configuration par famille, puis évaluer sur le test indépendant. Conserver également la baseline initiale.
- P5 facultative : hybride, HNSW, reranking et génération, en isolant chaque changement.

## 7. Variables contrôlées

Même corpus au sein d'une partition, même extraction, questions, modèle d'embedding, tokenizer, normalisation, distance, préfixes de requête/document, règles d'accès et environnement. Les métadonnées textuelles sont constantes sauf expérience H04. Fixer versions et révisions du modèle, dépendances et graines lorsque pertinentes. Utiliser un départage déterministe des scores égaux.

Stack proposée : Python, uv, Docling, BGE-M3, Qdrant en recherche exacte, Pandas et Matplotlib. Ollama est optionnel si le modèle et son tokenizer sont compatibles ; ne pas supposer cette compatibilité. Une recherche brute NumPy peut servir d'oracle. Docker Compose pour les services. Aucun de ces choix n'est encore validé par un test de faisabilité.

## 8. Métriques

### Qualité de récupération

Pour chaque question répondable, un chunk est pertinent s'il contient intégralement au moins une preuve annotée. Calculer également une variante de couverture partielle pour diagnostiquer les frontières. Les passages fragmentés peuvent être réunis dans l'union des résultats pour la couverture des preuves, sans être considérés individuellement comme des chunks entièrement pertinents.

- Precision@K = nombre de résultats pertinents parmi les K premiers / K (positions manquantes comptées comme non pertinentes).
- Evidence Recall@K = nombre de preuves distinctes entièrement couvertes par l'union des passages récupérés / nombre de preuves requises.
- MRR@K = moyenne de l'inverse du rang du premier chunk pertinent ; zéro si absent.
- Complete Evidence Rate@K = proportion des questions dont toutes les preuves d'au moins un ensemble acceptable sont couvertes.
- Hit@K = proportion des questions avec au moins un chunk pertinent.
- Redondance = 1 - longueur de l'union des spans sources / somme des longueurs de ces spans (hors titres ajoutés).

Pour les ensembles alternatifs, calculer le meilleur rappel parmi les ensembles acceptables ; ne pas exiger toutes les alternatives. Precision et MRR utilisent l'union des preuves acceptables. L'overlap ne doit jamais augmenter artificiellement le rappel des preuves. La précision par chunk peut néanmoins favoriser des doublons pertinents : la lire conjointement avec la redondance et la couverture.

Évaluer K = 3, 5, 10. Les questions sans réponse sont exclues de ces moyennes ; évaluer séparément le taux de fausses acceptations après calibration d'un seuil de score sur développement. Un moteur top-K sans seuil ne sait pas s'abstenir.

### Comparaison à budget de contexte égal

Évaluer des budgets de 1024, 2048 et 4096 tokens. Parcourir les résultats dans l'ordre, dédupliquer les spans et inclure uniquement les unités complètes qui tiennent dans le budget ; ignorer celles qui ne tiennent pas et poursuivre. Comptabiliser titres et séparateurs. Pour parent-enfant, dédupliquer les parents, conserver l'ordre du meilleur enfant et appliquer les mêmes règles. Rapporter le budget réellement utilisé et la couverture. Ne pas compter les preuves présentes uniquement dans un chunk non restitué.

### Coût et performances

Nombre de chunks, distribution des tailles (min, médiane, p95, max), tokens indexés, duplication, volume disque, temps de chunking, temps d'embedding (découpage sémantique séparé), temps d'indexation, mémoire maximale, latence de recherche p50/p95. Mesurer aussi la latence bout en bout avec embedding de requête.

Distinguer exécutions froides et chaudes ; effectuer un échauffement puis au moins trois passages de mesure, sur la même machine et sans charge concurrente significative. Documenter le cache et le batching. Ne pas interpréter les performances d'un petit corpus comme des performances de production.

## 9. Analyse et décision

Publier résultats globaux et macro-moyennes par famille, ainsi que les résultats par type de question. Présenter les écarts absolus en points de pourcentage et les coûts relatifs à la baseline. Utiliser si possible des intervalles bootstrap appariés par groupe documentaire (1000 à 5000 réplications, graine fixe) ; signaler les petits effectifs et éviter de conclure à une supériorité sur des écarts incertains.

Critère principal proposé : Complete Evidence Rate à 2048 tokens. Critères secondaires : Evidence Recall, MRR, redondance, volume et latence. Sur développement, identifier le front de Pareto qualité/coût ; parmi les configurations à moins de 2 points du meilleur score principal, privilégier la plus simple puis la moins coûteuse en tokens indexés. Ce seuil est une convention de travail, à valider avant le test. Ne pas produire de score composite arbitraire.

Examiner manuellement les échecs : frontière, extraction, ambiguïté, version, tableau, manque de contexte, mauvais classement ou annotation incorrecte. Les corrections d'annotations après gel du test doivent être tracées et entraîner une nouvelle version du jeu, avec résultats anciens conservés.

## 10. Sécurité et industrialisation

Tester séparément les filtres ACL, les versions obsolètes et l'expansion parent-enfant. Aucun passage interdit ne doit être restitué, même si un enfant autorisé pointe vers un parent. Les filtres s'appliquent avant la sélection des résultats et lors de l'expansion. Toute fuite est un échec bloquant, indépendamment des métriques de qualité. Prévoir identifiants de versions, réindexation, suppression et traçabilité. Les résultats sur corpus synthétique ne valident pas la conformité d'un système réel.

## 11. Reproductibilité et livrables

```text
experiments/configs/       # configurations versionnées
corpus/                    # documents et manifestes
datasets/                  # questions et preuves
results/<run_id>/
  manifest.json            # commit, versions, hashes, matériel, paramètres
  chunks.jsonl             # chunks et provenance
  retrieval.jsonl          # résultats, rangs, scores et spans
  metrics.json             # agrégats
  per_question.csv         # résultats détaillés
  timings.json             # mesures de coût
  report.md                # interprétation et limites
```

Tests obligatoires : déterminisme, limites de tokens, provenance, conservation des tableaux et du code, absence de mélange ACL, métriques sur cas jouets (doublons, preuve fragmentée, alternative, résultat absent), respect des budgets. Vérifier la recherche exacte contre un oracle sur un petit échantillon.

## 12. Critères de fin

- Corpus et annotations versionnés, contrôlés et documentés.
- Baseline reproductible et tests automatiques réussis.
- Comparaisons sur développement terminées, configurations gelées avant test.
- Résultats bruts et agrégés publiables, y compris résultats négatifs.
- Arbre de décision fondé sur les mesures et leurs limites.
- Tutoriel permettant à un lecteur de reproduire les expériences.

## 13. Limites et décisions ouvertes

Corpus fictif, taille modeste, langue française, modèle unique : les conclusions ne seront pas universelles. La qualité d'extraction est contrôlée mais reste une source d'erreurs. Les budgets, seuils et volumes proposés sont à confirmer selon les ressources disponibles. Le modèle d'embedding et son tokenizer doivent être validés avant implémentation. Aucun benchmark n'a encore été exécuté. La prochaine étape est corpus-specification.md, qui fixera les documents, les scénarios et les règles de génération et d'annotation.
