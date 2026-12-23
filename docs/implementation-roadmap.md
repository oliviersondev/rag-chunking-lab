# RAG Chunking Lab — Feuille de route d'implémentation

Version : 0.1 — 23 décembre 2026

Statut : socle M0 vérifié en local ; validation de la pile expérimentale en attente. Voir [le suivi](progress.md).

## 1. Mission confiée à l'agent de développement

Construire un laboratoire reproductible permettant de comparer les stratégies de chunking sur un patrimoine documentaire d'entreprise francophone fictif (Novalys). Le résultat doit alimenter un guide opérationnel pour Peaks, en réponse à la demande de Léo : comment choisir et valider une stratégie de chunking avant d'importer un contexte d'entreprise dans un RAG.

Documents normatifs à lire avant toute modification :
- [sources.md](sources.md) : références, stratégies et hypothèses H01–H08.
- [methodology.md](methodology.md) : protocole, métriques, sélection et sécurité.
- [corpus-specification.md](corpus-specification.md) : inventaire, formats, vérité métier et annotations.

En cas de contradiction, signaler le problème et proposer une décision documentée dans un ADR ; ne pas modifier silencieusement le protocole. Ne jamais inventer des résultats. Le projet est un laboratoire de retrieval, pas un chatbot de production.

## 2. Règles de travail pour OpenCode / Codex

- Inspecter le repository et son état Git avant de créer des fichiers ; préserver les travaux existants.
- Traiter un ticket à la fois, avec tests et critères de sortie. Ne pas lancer le benchmark complet avant validation du pilote.
- Maintenir `docs/progress.md` : tickets, décisions, commandes exécutées, résultats réels, blocages et prochaine tâche.
- Versionner code, configurations, corpus synthétique, annotations et lockfile. Ne pas versionner poids de modèles, caches, secrets ou gros artefacts intermédiaires.
- Aucun push, téléchargement volumineux ou service externe payant sans accord explicite. Aucun secret ni document réel dans le corpus.
- Ne pas lire les questions test pour optimiser les paramètres ; réserver leur accès au runner final. Cette séparation est procédurale, pas une frontière de sécurité contre un agent ayant accès au dépôt.
- Chaque ticket se termine par un bilan et une proposition de commit atomique. Ne pas annoncer un test réussi sans l'avoir exécuté.

## 3. Architecture proposée

Python 3.12 (à confirmer par compatibilité), uv et lockfile, pytest, Ruff, contrôle de types, Pydantic pour les contrats, Docling pour l'extraction, BGE-M3 pour les embeddings denses, NumPy comme oracle exact, Qdrant en recherche exacte, Pandas et Matplotlib pour l'analyse. Docker Compose pour Qdrant. Ollama reste optionnel : ne pas introduire deux backends d'embedding dans une même comparaison.

```text
Documents natifs -> Extraction -> Blocs + mapping canonique
                                      |
                                      v
                              Chunker configurable
                                      |
                                      v
                              Embedding -> Index exact
                                              |
Questions -> Embedding -> Filtre ACL -> Retrieval -> Budget/Expansion
                                                        |
Preuves annotées sur le canonique -----------------> Evaluation
                                                        |
                                                 Rapport + graphiques
```

Séparer les fonctions métier pures des adaptateurs IO. Le tokenizer, l'embedder et l'index sont injectés. Aucun accès réseau implicite pendant les tests unitaires. Ne pas confondre texte canonique de référence et texte réellement extrait : le premier sert aux annotations, le second au retrieval.

```text
rag-chunking-lab/
  README.md
  AGENTS.md
  pyproject.toml
  uv.lock
  docker-compose.yml
  .gitignore
  docs/{sources,methodology,corpus-specification,implementation-roadmap,progress}.md
  docs/adr/
  src/rag_chunking_lab/
    domain/             # modèles, spans, contrats
    extraction/         # adaptateurs par format, alignement
    cleaning/
    chunking/           # C01 à C06
    embeddings/
    indexing/
    retrieval/
    evaluation/
    reporting/
    cli.py
  corpus/{raw,canonical,extracted,generation}/
  corpus/manifest.jsonl
  corpus/facts.jsonl
  datasets/{dev,test,acl}.jsonl
  experiments/configs/
  tests/{unit,integration,fixtures}/
  results/
```

## 4. Contrats d'interface

Les signatures suivantes sont indicatives ; les implémenter sous forme de Protocol et modèles validés. Sérialisation JSON/JSONL versionnée, encodage UTF-8, dates ISO 8601, offsets Unicode Python semi-ouverts.

```python
class Extractor(Protocol):
    def extract(self, entry: ManifestEntry) -> ExtractedDocument: ...

class Tokenizer(Protocol):
    def count(self, text: str) -> int: ...

class Chunker(Protocol):
    def chunk(self, doc: ExtractedDocument, config: ChunkConfig) -> list[Chunk]: ...

class Embedder(Protocol):
    def encode_documents(self, texts: list[str]) -> NDArray: ...
    def encode_queries(self, texts: list[str]) -> NDArray: ...

class VectorIndex(Protocol):
    def build(self, chunks: list[Chunk], vectors: NDArray) -> None: ...
    def search(self, query: NDArray, k: int, access: AccessContext) -> list[Hit]: ...

class Evaluator(Protocol):
    def evaluate(self, question: Question, hits: list[Hit], context: Context) -> QuestionMetrics: ...
```

### Données et invariants

| Objet | Champs principaux et invariants |
|---|---|
| ManifestEntry | document_id physique, logical_document_id, version, provenance_group, split, family, format, ACL, classification, statut, dates, chemins, SHA-256 |
| CanonicalDocument | texte NFC/LF gelé, blocs ordonnés, offsets, titres, pages/cellules |
| ExtractedDocument | blocs réellement extraits, mapping vers spans canoniques, erreurs d'alignement, ACL effectives |
| SourceSpan | document_id, version, start, end ; bornes valides, aucune provenance inventée |
| Chunk | id déterministe, config_id, texte, token_count, spans, section_path, ACL, parent_id optionnel ; titres synthétiques distingués |
| Question | id, split, family, type, tags, question, answerable, expected_answer, acceptable_evidence_sets, as_of optionnel |
| Hit | chunk_id, rang, score, provenance, ACL ; ordre déterministe |
| Context | unités effectivement restituées, spans dédupliqués, texte sérialisé, budget et tokens consommés |

Le mapping doit permettre de retrouver les portions exactes d'un bloc après découpage, y compris les répétitions d'en-têtes de tableaux. Un alignement ambigu est signalé, pas estimé arbitrairement. Un passage non aligné ne compte pas comme preuve couverte. Conserver un diagnostic de plafond de couverture lié à l'extraction.

IDs de chunks : hash stable de la version de schéma, document/version, configuration canonique, ordre, texte et provenance. Utiliser un identifiant Qdrant compatible (UUID déterministe par exemple), conserver l'identifiant métier. Le tokenizer compte le texte réellement transmis au modèle, préfixes et tokens spéciaux compris selon son contrat ; aucune troncature silencieuse.

## 5. Backlog ordonné

### M0 — Initialisation et faisabilité

- [x] T01 Initialiser le dépôt, intégrer les quatre documents, créer AGENTS.md et progress.md.
- [x] T02 Créer le package, uv.lock, commandes lint/typecheck/test et CI sans modèle lourd.
- [ ] T03 Mesurer RAM, CPU, disque et vérifier compatibilité Python/Docling/BGE-M3/Qdrant ; fixer les révisions et licences. Tester quelques textes français, dimension des vecteurs, normalisation et tokenizer. Documenter les limites du modèle et la politique de cache. **Partiel :** matériel, tokenizer, HTML et Qdrant en mémoire vérifiés ; reste l’exécution du modèle, du pipeline Docling complet et du serveur Qdrant.
- [ ] T04 Écrire ADR-001 (stack, matériel, backend d'embedding, choix de l'oracle). Évaluer le temps d'un petit lot avant tout benchmark. **Partiel :** [ADR-001](adr/001-stack-et-oracle-exact.md) rédigé et lot de tokenisation mesuré ; temps d’inférence restant à relever.

**Sortie :** installation reproductible, tests minimaux verts, modèle et tokenizer compatibles ou blocage explicite. Pas de substitution silencieuse du modèle. Un changement impose une mise à jour du protocole avant mesure.

### M1 — Corpus pilote et contrats

- [ ] T05 Implémenter modèles, schémas, hashes, validation des partitions et des ACL.
- [ ] T06 Créer un pilote de six documents (un par famille), avec procédure, exception, tableau, code, renvoi et distracteur ; couvrir Markdown, PDF, DOCX, XLSX, HTML et JSON si faisable. Utiliser les IDs de l'inventaire existant ou documenter un namespace pilote séparé.
- [ ] T07 Créer 18 questions pilotes (3 par famille), dont au moins 2 sans réponse, et quelques cas ACL distincts. Annoter les spans après génération du canonique. Pilote réservé au développement, hors test final.
- [ ] T08 Valider les faits, les annotations et la génération des formats natifs. Ajouter des fixtures minuscules pour les tests.

**Sortie :** corpus lisible, manifestes et preuves valides, aucun offset fictif. Le pilote ne constitue pas un benchmark représentatif.

### M2 — Extraction et baseline P0

- [ ] T09 Adapter Docling et les parseurs nécessaires ; conserver titres, tableaux, code, pages/cellules. Normaliser NFC/LF et tracer l'alignement.
- [ ] T10 Mesurer la couverture extractible des preuves ; enregistrer les pertes sans retirer les questions.
- [ ] T11 Implémenter C01 (fenêtres fixes de tokens, 512 sans overlap) avec mapping exact ; tester accents, Unicode, texte vide, bloc long et frontières ACL.
- [ ] T12 Implémenter BGE-M3 dense, batching, cache par hash texte/modèle/config, vérification des dimensions et valeurs finies.
- [ ] T13 Implémenter NumPy exact (cosinus, filtre avant top-K, ordre stable) puis Qdrant exact ; vérifier la parité sur fixtures et pilote, avec tolérance numérique documentée et traitement explicite des égalités au rang K.
- [ ] T14 Implémenter le runner et exporter chunks, hits, timings, manifestes. Tester une exécution de bout en bout.

**Sortie :** baseline exécutable localement, provenance traçable, aucune fuite ACL. Ne pas lancer P1 avant M3.

### M3 — Évaluation et budgets

- [ ] T15 Implémenter union d'intervalles par document/version et couverture intégrale/partielle des preuves. Gérer les ensembles alternatifs.
- [ ] T16 Implémenter Precision@K, Evidence Recall@K, MRR@K, Hit@K, Complete Evidence Rate et redondance conformément à methodology.md.
- [ ] T17 Implémenter la restitution à budgets 1024/2048/4096 tokens : ordre des résultats, déduplication des spans, unités complètes, ignorer une unité trop grande et poursuivre. Compter le texte final sérialisé avec séparateurs et titres ; préciser la politique de déduplication partielle avant benchmark.
- [ ] T18 Calibrer le mécanisme d'abstention sur développement seulement ; rapporter fausses acceptations et taux d'acceptation des questions répondables. Ne pas intégrer les questions sans réponse aux métriques de retrieval ordinaires.
- [ ] T19 Produire résultats par question et agrégats ; contrôler les métriques sur cas calculés à la main.

**Sortie :** métriques vérifiées, budget jamais dépassé, aucun double comptage des preuves. Le critère principal reste Complete Evidence Rate à 2048 tokens.

### M4 — Stratégies de chunking

- [ ] T20 C02 : phrases regroupées sous budget, overlap de phrases, fallback pour phrase trop longue.
- [ ] T21 C03 : sections et blocs, subdivision des sections longues, titres optionnels et provenance.
- [ ] T22 C04 : découpage récursif, séparateurs ordonnés (sections, paragraphes, phrases, tokens), fallback déterministe.
- [ ] T23 C05 : similarité des phrases adjacentes, seuil initial moyenne moins écart-type, bornes min/max, gestion des textes courts et homogènes ; coût d'embedding sémantique mesuré séparément.
- [ ] T24 C06 : enfants 256 tokens, parents jusqu'à 1024 initialement ; recherche enfant, expansion parent, déduplication, ordre du meilleur enfant, ACL vérifiées avant et après expansion.
- [ ] T25 Variantes H04 (chemin de titres) et H07 (lignes de tableaux avec en-têtes et unités), sans changer le reste du pipeline.

**Sortie :** six stratégies testées sur le pilote ; limites de taille, provenance et ACL respectées. Mesurer les tailles et overlaps effectifs plutôt que supposer les valeurs cibles atteintes.

### M5 — Corpus complet et gel des données

- [ ] T26 Générer les 60 documents et le registre de vérité selon l'inventaire, avec groupes de versions et distracteurs. Produire formats natifs et hashes.
- [ ] T27 Rédiger 180 questions (30 par famille), au moins 18 sans réponse ; créer au moins 12 scénarios ACL additionnels. Ne pas générer les questions à partir des chunks.
- [ ] T28 Annoter et relire les preuves, vérifier suffisance, minimalité, versions, dates et alternatives. Relecture humaine indispensable ; second annotateur si disponible.
- [ ] T29 Partitionner par groupes de provenance (~60/40), garder les questions multi-documents dans une seule partition ; vérifier absence de quasi-doublons inter-partitions et équilibre des distracteurs.
- [ ] T30 Geler les hashes du corpus, des annotations et des partitions. Exécuter P0 sur développement ; documenter les pertes d'extraction.

**Sortie :** validation automatique et humaine, dataset versionné, test réservé. Si une annotation est corrigée après gel, créer une nouvelle version et conserver les résultats précédents.

### M6 — Expérimentations sur développement

- [ ] T31 P1 : C01–C04, budgets 256/512 et overlap 0/10 % lorsque pertinent ; C05 aux mêmes budgets maximaux sans overlap initial. Éviter les configurations identiques.
- [ ] T32 P2 : configurations prometteuses à 128/1024, overlap 20 %, seuils sémantiques alternatifs, titres et tableaux. Tracer les règles de sélection et les configurations écartées.
- [ ] T33 P3 : C06 contre meilleures configurations simples, à budget égal. Rapporter séparément retrieval enfant et restitution parent.
- [ ] T34 Tester ACL, révocation, suppression, versions, filtre avant top-K et parent mixte. Toute fuite bloque la suite.
- [ ] T35 Mesurer qualité/coût : temps de chunking, embeddings, indexation, mémoire, disque, latence p50/p95, tokens, redondance. Échauffement et au moins trois passages de mesure ; distinguer cache froid/chaud.
- [ ] T36 Sélectionner une configuration globale et une par famille sur développement : front de Pareto, à moins de 2 points du meilleur score principal privilégier simplicité puis tokens indexés. Figer la convention avant test et conserver la baseline.

**Sortie :** configurations sélectionnées et gelées, résultats bruts disponibles, aucune consultation des scores test. Pour H08, définir le routage par famille sans utiliser la famille oracle de la question : construire un index mixte avec configuration par famille documentaire et rechercher globalement avec le même embedder. Documenter toute autre variante séparément.

### M7 — Test indépendant et analyse

- [ ] T37 P4 : lancer uniquement baseline, configuration globale et configuration par famille gelées sur test. Aucun réglage après observation.
- [ ] T38 Produire agrégats par famille/type, écarts absolus, coûts relatifs, intervalles bootstrap appariés par groupe documentaire si effectifs suffisants (1000–5000 réplications, graine fixe). Définir les groupes des questions multi-documents avant calcul ; ne pas traiter les questions corrélées comme indépendantes.
- [ ] T39 Examiner les échecs (extraction, frontière, tableau, version, ambiguïté, classement, annotation). Associer exemples concrets aux hypothèses H01–H08.
- [ ] T40 Produire rapport, graphiques et arbre de décision ; distinguer observations, hypothèses non confirmées et limites.

**Sortie :** résultats reproductibles, conclusions proportionnées au corpus fictif et au modèle unique. P5 (hybride, HNSW, reranking, génération) reste facultative et séparée.

### M8 — Tutoriel et publication

- [ ] T41 Rédiger README quickstart et tutoriel pas à pas sur pilote ; vérifier depuis un clone propre.
- [ ] T42 Produire checklist d'import, arbre de décision par famille, exemples de chunks, graphiques qualité/coût et limites.
- [ ] T43 Rédiger l'article Peaks avec références à la formation de Stéphane Robert, lien vers dépôt si publication autorisée et résultats réels. Ne pas recopier le code ou les textes de la formation sans vérifier leur licence.

**Sortie :** guide opérationnel relu et démonstrateur reproductible.

## 6. Matrice de traçabilité

| Hypothèse | Tickets | Comparaison |
|---|---|---|
| H01 | T11,T21,T31 | Fixe vs structurel sur procédures |
| H02 | T11,T20–T22,T31–T32 | Overlap 0/10/20 % |
| H03 | T20,T23,T31 | Phrases vs sémantique sur prose |
| H04 | T25,T32 | Avec/sans titres |
| H05 | T31–T32 | Tailles 128–1024 |
| H06 | T24,T33 | Parent-enfant vs simple, budget égal |
| H07 | T25,T32 | Tableaux linéarisés vs structurés |
| H08 | T36–T38 | Globale vs par famille sur test |

## 7. CLI cible et configuration

Le [README](../README.md#vérifications-locales) donne les commandes de vérification disponibles. La CLI ci-dessous reste à implémenter :

```bash
uv run rag-lab doctor
uv run rag-lab corpus validate --profile pilot
uv run rag-lab extract --profile pilot
uv run rag-lab run --config experiments/configs/p0.yaml --profile pilot --split dev
uv run rag-lab report --run-id <run_id>
```

Exemple de configuration P0 à valider après M0 :

```yaml
schema_version: 1
seed: 42
chunking:
  strategy: fixed
  max_tokens: 512
  overlap_ratio: 0.0
  include_title_path: false
embedding:
  model: BAAI/bge-m3
  revision: null # obligatoire avant benchmark, jamais latest implicite
  mode: dense
  normalize: true
index:
  backend: qdrant
  exact: true
  distance: cosine
retrieval:
  top_k: [3, 5, 10]
  context_budgets: [1024, 2048, 4096]
  candidate_depth: 10 # proposition à figer, identique pour toutes les stratégies
  access_profile: lab_all
```

La profondeur candidate est distincte du K de mesure ; vérifier qu'elle ne limite pas artificiellement la restitution à budget égal. Fixer la profondeur avant P1 et publier une analyse de sensibilité sur développement si nécessaire. Pour parent-enfant, conserver la même profondeur de recherche enfant avant expansion. Valider la configuration et refuser une révision de modèle absente en mode benchmark.

## 8. Artefacts d'exécution

Chaque run écrit dans `results/<run_id>/` : manifest.json (commit, état dirty, hashes, révisions, configuration, matériel, seeds, versions), chunks.jsonl, retrieval.jsonl, metrics.json, per_question.csv, timings.json, report.md. Ajouter context.jsonl pour tracer les unités réellement restituées à chaque budget. Les résultats incluent les échecs et les questions sans réponse, pas seulement les succès. Écriture atomique ; marquer les runs incomplets ou échoués. Ne jamais écraser un run existant.

## 9. Plan de tests minimal obligatoire

| Cas | Résultat attendu |
|---|---|
| Preuve [10,20), hits [10,15) et [15,20) | Recall preuve = 1, aucun hit intégralement pertinent |
| Deux hits identiques couvrant une preuve sur deux | Recall = 0,5 ; redondance positive |
| Deux ensembles alternatifs, un entièrement couvert | Complete Evidence = 1 |
| Un seul hit pertinent pour K=3 | Precision = 1/3 |
| Premier hit pertinent au rang 2 | RR = 0,5 |
| Même offsets sur deux versions distinctes | Pas de couverture croisée |
| Unité dépassant budget, suivante admissible | Première ignorée, seconde restituée |
| Enfant autorisé, parent interdit | Aucun span interdit restitué |
| Meilleur score interdit | Filtre avant top-K, résultat autorisé suivant |
| Question sans réponse | Exclue des moyennes ordinaires, évaluée pour abstention |
| Texte Unicode NFC, emoji, accents | Offsets exacts en points de code |
| Extraction perdant une preuve | Échec conservé, plafond de couverture rapporté |
| Cache modèle/révision modifié | Invalidation correcte |
| Même entrée/configuration | IDs et résultats déterministes hors mesures temporelles |

Tests unitaires sans réseau ; intégration Qdrant sur service local ; tests modèle réel marqués séparément. CI rapide par défaut, benchmark explicite. Ajouter tests de régression à chaque anomalie corrigée.

## 10. Risques et décisions ouvertes

- Matériel inconnu pour l'exécution : mesurer avant de choisir batch size et parallélisme. Préférer un pilote CPU séquentiel ; pas d'hypothèse GPU.
- Docling ne garantit pas une extraction fidèle de tous les formats ; vérifier chaque format et ajouter un adaptateur si nécessaire.
- BGE-M3 et son tokenizer réel doivent être validés ; ne pas utiliser un tokenizer approximatif pour les budgets.
- Les règles de déduplication partielle, la profondeur candidate, le seuil de sélection de 2 points et le traitement des égalités numériques doivent être fixés avant les expériences concernées.
- La vérité métier et les preuves exigent une validation humaine ; une génération automatique ne garantit pas la cohérence.
- Les données synthétiques, petits effectifs et modèle unique limitent la généralisation. Aucun résultat n'est disponible à ce stade.

## 11. Premier ordre de mission à transmettre à l'agent

> Lis les quatre documents de cadrage dans docs/. Inspecte le dépôt et son état Git. Exécute uniquement M0 (T01 à T04), en commençant par l'initialisation et les tests légers. Vérifie les ressources et demande confirmation avant un téléchargement volumineux. Documente les choix dans ADR-001, mets à jour docs/progress.md et fournis les commandes réellement exécutées, leurs résultats, les fichiers modifiés et les blocages. Ne génère pas le corpus complet, ne lance pas de benchmark et ne pousse rien sur un dépôt distant. Arrête-toi à la validation de M0 et propose la suite M1.

## 12. Définition de terminé

Un ticket est terminé si son code, ses tests, ses critères d'acceptation, sa documentation et son bilan sont présents et vérifiés. Une étape est terminée seulement si tous ses tickets bloquants sont validés. Le projet est terminé lorsque le lecteur peut reproduire les expériences, comprendre les limites des mesures et appliquer l'arbre de décision à son propre corpus sans confondre recommandations expérimentales et garanties de production.
