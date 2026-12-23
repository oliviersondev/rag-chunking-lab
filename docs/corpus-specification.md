# RAG Chunking Lab — Spécification du corpus

Version : 0.1 — 23 décembre 2026

Statut : spécification proposée, corpus non généré

Documents associés : [sources.md](sources.md), [methodology.md](methodology.md)

## 1. Objectif

Construire un corpus francophone synthétique permettant de comparer les six stratégies C01 à C06 et de tester les hypothèses H01 à H08 de la méthodologie. Le corpus doit représenter des difficultés documentaires réalistes, sans contenir de données d'entreprise réelles. Il ne doit pas être optimisé pour un chunker particulier.

## 2. Entreprise fictive

Novalys est une ESN fictive de 250 collaborateurs, répartis entre Lyon, Paris et Nantes. Elle réalise des prestations de développement, d'exploitation et de conseil. Elle souhaite déployer un assistant documentaire interne. Tous les noms, montants, politiques et événements sont inventés ; les règles RH et juridiques ne constituent pas des conseils applicables à une entreprise réelle.

Date de référence des questions : 23 décembre 2026. Fuseau : Europe/Paris. Les documents doivent distinguer date de publication, date d'effet et statut. Les versions archivées restent disponibles pour les questions historiques.

## 3. Inventaire des 60 documents

Chaque ligne représente un document physique, y compris les versions historiques. D = développement, T = test. Les versions d'un même document restent dans la même partition. Les liens nécessaires à une réponse multi-document restent internes à une partition.

| ID | Partition | Document | Format | Difficulté principale |
|---|---|---|---|---|
| RH-001 | D | Politique télétravail v1 archivée | PDF | Version ancienne |
| RH-002 | D | Politique télétravail v2 | DOCX | Exceptions et date d'effet |
| RH-003 | D | Procédure de demande de télétravail | MD | Étapes et validation |
| RH-004 | D | Politique de congés | PDF | Conditions cumulatives |
| RH-005 | D | Guide d'intégration | DOCX | Sections longues |
| RH-006 | D | FAQ congés | HTML | Réponses proches |
| RH-007 | T | Politique notes de frais | PDF | Plafonds et exceptions |
| RH-008 | T | Barème déplacements | XLSX | En-têtes et unités |
| RH-009 | T | Procédure remboursement | DOCX | Délais et justificatifs |
| RH-010 | T | Note mobilité interne | TXT | Prose non structurée |
| IT-001 | D | Installation VPN v1 archivée | PDF | Obsolescence |
| IT-002 | D | Installation VPN v2 | MD | Commandes et étapes |
| IT-003 | D | Dépannage VPN | HTML | Symptômes proches |
| IT-004 | D | Documentation API interne | MD | Code et paramètres |
| IT-005 | D | Politique sauvegarde | PDF | Fréquences et rétention |
| IT-006 | D | Procédure restauration | MD | Prérequis et ordre |
| IT-007 | T | Runbook rotation des certificats | MD | Blocs de code |
| IT-008 | T | Politique habilitations | DOCX | Rôles et exceptions |
| IT-009 | T | Inventaire des environnements | XLSX | Correspondances colonnes |
| IT-010 | T | Retour d'incident certificats | TXT | Chronologie et prose |
| COM-001 | D | Catalogue prestations v1 archivé | PDF | Anciennes offres |
| COM-002 | D | Catalogue prestations v2 | PDF | Sections similaires |
| COM-003 | D | Grille tarifaire | XLSX | Lignes, devises, unités |
| COM-004 | D | Règles de remise | DOCX | Seuils et conditions |
| COM-005 | D | FAQ commerciale | HTML | Synonymes métier |
| COM-006 | D | Processus de devis | MD | Étapes et approbations |
| COM-007 | T | Catalogue formation | PDF | Titres répétés |
| COM-008 | T | Tarifs formation | XLSX | En-têtes multiples |
| COM-009 | T | Conditions de réservation | DOCX | Exceptions |
| COM-010 | T | Compte rendu négociation fictive | TXT | Informations dispersées |
| JUR-001 | D | CGV v1 archivées | PDF | Version ancienne |
| JUR-002 | D | CGV v2 | PDF | Renvois entre clauses |
| JUR-003 | D | Annexe niveaux de service | DOCX | Seuils et exceptions |
| JUR-004 | D | Modèle contrat prestation | DOCX | Définitions et clauses |
| JUR-005 | D | Politique conservation | PDF | Durées par catégorie |
| JUR-006 | D | FAQ contractuelle | HTML | Reformulations |
| JUR-007 | T | Accord confidentialité fictif | PDF | Définitions et exclusions |
| JUR-008 | T | Annexe sous-traitance fictive | DOCX | Renvois et obligations |
| JUR-009 | T | Registre des obligations | XLSX | Dates et responsabilités |
| JUR-010 | T | Note interprétation contractuelle | TXT | Prose et ambiguïtés |
| PRJ-001 | D | Cadrage projet Atlas fictif | DOCX | Contexte hiérarchique |
| PRJ-002 | D | Compte rendu comité Atlas 1 | TXT | Décisions provisoires |
| PRJ-003 | D | Compte rendu comité Atlas 2 | TXT | Décisions révisées |
| PRJ-004 | D | Export tickets Atlas | JSON | Enregistrements structurés |
| PRJ-005 | D | Registre décisions Atlas | MD | Références croisées |
| PRJ-006 | D | Planning Atlas | XLSX | Jalons et dépendances |
| PRJ-007 | T | Cadrage projet Boréal fictif | DOCX | Sections longues |
| PRJ-008 | T | Compte rendu Boréal | TXT | Informations dispersées |
| PRJ-009 | T | Export tickets Boréal | JSON | Statuts et identifiants |
| PRJ-010 | T | Registre décisions Boréal | MD | Décisions et justification |
| SUP-001 | D | FAQ portail interne | HTML | Questions proches |
| SUP-002 | D | Procédure réinitialisation | MD | Étapes conditionnelles |
| SUP-003 | D | Catalogue codes erreur | XLSX | Références exactes |
| SUP-004 | D | Base de connaissances portail | HTML | Titres répétitifs |
| SUP-005 | D | Export incidents portail | JSON | Symptômes et résolutions |
| SUP-006 | D | Guide escalade support | PDF | Seuils et délais |
| SUP-007 | T | FAQ messagerie | HTML | Ambiguïtés lexicales |
| SUP-008 | T | Procédure dépannage messagerie | MD | Arbre de diagnostic |
| SUP-009 | T | Export incidents messagerie | JSON | Cas similaires |
| SUP-010 | T | Retour d'expérience support | TXT | Prose non structurée |

Total : 36 documents dev et 24 test. Les groupes de provenance incluent les versions, dérivés et quasi-doublons ; vérifier leur isolation avant gel. Ne pas dupliquer une FAQ dans l'autre partition.

## 4. Caractéristiques à générer

Par famille : 3 documents courts (environ 150–500 tokens), 5 moyens (500–2000), 2 longs (2000–6000). Pour les tableaux et JSON, mesurer la représentation canonique plutôt que la taille du fichier. Ces plages sont des cibles, pas des contraintes imposant du remplissage artificiel. Utiliser le tokenizer retenu par la méthodologie une fois validé.

Introduire de façon naturelle : titres génériques, sections imbriquées, acronymes, synonymes, négations, conditions éloignées de la règle, références croisées, étapes ordonnées, cellules multilignes, en-têtes répétés, pieds de page, sauts de page, documents sans titres, versions et distracteurs. Inclure des paragraphes plus longs que 1024 tokens lorsque cela reste réaliste. Ne pas positionner les preuves volontairement sur des frontières calculées par un chunker.

PDF : texte sélectionnable pour le benchmark principal ; scans et OCR dans une extension séparée. DOCX : vrais styles de titres et tableaux. XLSX : plusieurs feuilles, unités, en-têtes et quelques cellules fusionnées. HTML : contenu principal et navigation parasite. JSON : tickets avec identifiant, statut, dates, description et résolution. Markdown : titres, listes et blocs de code. TXT : prose et comptes rendus peu structurés.

## 5. Vérité métier et cohérence

Créer d'abord un registre de faits indépendant des documents : identifiant, valeur, unité, conditions, date d'effet, périmètre, sources prévues, statut et éventuelles valeurs historiques. Exemple fictif : télétravail v1 = 1 jour hebdomadaire ; v2 = 2 jours après validation du responsable, applicable depuis le 1er septembre 2026. Une exception documentée peut modifier cette règle. Les contradictions non intentionnelles doivent être corrigées avant publication.

Les faits et les preuves ne doivent jamais être exposés au moteur de retrieval sous forme de corrigé. Les identifiants d'annotation ne doivent pas apparaître artificiellement dans les documents. Prévoir des distracteurs plausibles mais non équivalents, par exemple un délai de remboursement distinct du délai de dépôt.

## 6. Jeu d'évaluation : 180 questions

Répartition identique dans chaque famille, soit 30 questions par famille. D/T = 18/12 par famille, total 108/72.

| Type | Dev/famille | Test/famille | Total global |
|---|---:|---:|---:|
| Fait simple | 3 | 2 | 30 |
| Condition ou exception | 3 | 2 | 30 |
| Procédure | 2 | 2 | 24 |
| Tableau ou donnée structurée | 2 | 1 | 18 |
| Référence exacte | 2 | 1 | 18 |
| Multi-passages | 2 | 1 | 18 |
| Multi-documents | 2 | 2 | 24 |
| Sans réponse | 2 | 1 | 18 |
| Total | 18 | 12 | 180 |

Les questions sans réponse représentent 10 %. Elles doivent rester sans réponse dans l'index correspondant, y compris après examen des versions et des distracteurs. Les questions de procédure doivent pouvoir être résolues par les documents disponibles, sans connaissance externe. Prévoir des formulations naturelles et des paraphrases, sans copier systématiquement les titres.

Exemples illustratifs (réponses à valider après génération) :

| Question | Type | Sources prévues |
|---|---|---|
| Combien de jours de télétravail sont autorisés aujourd'hui et sous quelle condition ? | Condition | RH-002 |
| Quelle règle s'appliquait en juin 2026 ? | Version historique | RH-001 |
| Quels justificatifs et plafonds s'appliquent à un déplacement donné ? | Multi-documents | RH-007, RH-008, RH-009 |
| Dans quel ordre renouveler le certificat et vérifier le service ? | Procédure | IT-007 |
| Quel tarif correspond à une formation de deux jours pour le profil demandé ? | Tableau | COM-008 |
| Quelle décision a remplacé celle du premier comité Atlas ? | Multi-documents | PRJ-002, PRJ-003 |
| Quel est le numéro de téléphone personnel du directeur ? | Sans réponse | Aucune |

Les questions historiques sont rattachées à un type principal (fait ou condition) et portent un tag temporel. Les tags secondaires permettent des analyses transversales : version, frontière naturelle, titre ambigu, tableau, code, ACL, négation.

## 7. Représentation canonique et annotations

Produire une représentation structurée de référence indépendante du chunker : texte UTF-8 normalisé NFC, fins de ligne LF, blocs ordonnés, chemin de titres, pages ou coordonnées de cellules. Conserver les sources brutes et leurs hashes SHA-256. Pour les tableaux, définir une sérialisation canonique déterministe conservant les coordonnées et en-têtes ; toute répétition d'en-tête dans un chunk doit pointer vers sa provenance originale. Le texte de référence est gelé avant chunking.

Les preuves utilisent des offsets Unicode semi-ouverts [start,end), comptés en points de code Python, jamais en octets. Annoter les passages minimaux suffisants, les conditions, les en-têtes et unités nécessaires. Une preuve peut être composée de plusieurs passages distincts représentés par plusieurs entrées dans un ensemble acceptable. Ne pas inventer d'offsets avant génération.

Schéma de question : id, family, split, type, tags, question, answerable, expected_answer, acceptable_evidence_sets, as_of (optionnel). Chaque preuve contient document_id, version, start, end. Pour une question sans réponse : expected_answer = null et acceptable_evidence_sets = []. Les ensembles alternatifs correspondent à des preuves réellement suffisantes, pas à des documents seulement similaires.

Contrôler automatiquement les bornes, la version, la partition et la correspondance avec le texte ; vérifier manuellement la suffisance et la minimalité. Si l'extracteur perd une preuve, enregistrer l'échec d'extraction au lieu de supprimer silencieusement la question. Comparer les chunkers sur la même extraction ; rapporter aussi le plafond de couverture atteignable.

## 8. Sécurité et versions

Classifications proposées : internal, restricted_hr, restricted_legal, restricted_it, restricted_commercial, restricted_project. Les ACL s'appliquent au niveau document ou bloc ; un parent ne peut pas mélanger des périmètres différents. Les documents sensibles restent fictifs. Le benchmark principal utilise un profil de laboratoire autorisé à lire tous les documents de sa partition. Les tests ACL sont séparés.

Prévoir au moins 12 scénarios ACL additionnels hors des 180 questions : accès autorisé, refus, enfant autorisé/parent mixte, filtre avant top-K, révocation, document archivé, suppression, changement de rôle. Répartir les scénarios entre les familles. Aucun span interdit ne doit être restitué. Les questions historiques explicitent leur date ; pour les questions courantes, les versions obsolètes sont des distracteurs dans le benchmark principal. Une expérience séparée peut appliquer un filtre de validité temporelle identique à tous les chunkers.

## 9. Organisation du repository

```text
corpus/
  manifest.jsonl
  facts.jsonl
  raw/{rh,it,commercial,juridique,projets,support}/
  canonical/<document_id>.json
  extracted/<document_id>.json
  generation/
    templates/
    generate.py
    validate.py
    config.yaml
datasets/
  dev.jsonl
  test.jsonl
  acl.jsonl
  annotation-guide.md
  validation-report.json
```

Le manifeste contient document_id, family, provenance_group, split, logical_document_id, version, status, published_at, effective_from, effective_to, classification, acl, format, raw_path, canonical_path, raw_sha256, canonical_sha256 et taille mesurée. Les versions physiques ont des document_id distincts mais partagent un logical_document_id. Les chemins de fichiers ne doivent pas être incorporés au texte indexé sauf expérience explicitement prévue.

## 10. Processus de génération

1. Figer les règles métier, les groupes et les partitions.
2. Rédiger les documents et leurs distracteurs à partir du registre de faits, sans consulter de résultats de chunking.
3. Produire les formats natifs avec scripts et dépendances versionnés. Conserver les textes de référence et les paramètres de génération ; une graine seule ne garantit pas la reproductibilité d'un LLM.
4. Extraire et contrôler les documents. Établir la correspondance des blocs extraits avec les preuves canoniques.
5. Rédiger les questions, annoter les preuves et vérifier les réponses. Faire relire un échantillon si un second annotateur est disponible.
6. Valider les quotas, les hashes, les références, les ACL et l'isolation des partitions.
7. Geler une version du corpus et du dataset. Ne pas utiliser les questions test pour régler les chunkers.

## 11. Couverture des hypothèses

| Hypothèse | Matériel prévu |
|---|---|
| H01 Structure | Procédures IT, RH et support |
| H02 Overlap | Conditions et étapes séparées naturellement |
| H03 Sémantique | Notes TXT et comptes rendus |
| H04 Titres | Sections homonymes dans catalogues et FAQ |
| H05 Taille | Faits courts, exceptions et synthèses longues |
| H06 Parent-enfant | Clauses, runbooks et sections hiérarchiques |
| H07 Tableaux | Barèmes, tarifs, codes erreur et plannings |
| H08 Stratégie par famille | Six familles et test indépendant |

## 12. Critères d'acceptation

- 60 documents physiques lisibles, 10 par famille, 36 dev et 24 test.
- 180 questions, 108 dev et 72 test, dont 18 sans réponse ; quotas par type respectés.
- Au moins 12 scénarios ACL distincts.
- Aucun groupe de provenance partagé entre dev et test ; aucune question multi-document traversant les partitions.
- Tous les fichiers et représentations canoniques référencés et hashés.
- Toutes les preuves répondables valides et vérifiées manuellement ; absence de réponse contrôlée.
- Difficultés documentaires présentes et inventoriées, sans optimisation a posteriori des frontières.
- Aucun secret ni donnée personnelle réelle.
- Rapport d'extraction, validation et limites disponible avant lancement de P0.

## 13. Limites et décisions ouvertes

Novalys, les effectifs, l'inventaire, les quotas détaillés et les classifications sont des choix de conception proposés. Le corpus reste synthétique, francophone et modeste ; il ne valide pas les performances sur un patrimoine réel. Les formats natifs, questions, offsets, ACL et faits ne sont pas encore générés ni vérifiés. Les questions test seront versionnées mais devront rester hors du contexte de réglage, y compris celui des agents de développement. Les tailles réelles et la faisabilité de Docling/BGE-M3 seront vérifiées lors du prototype. Prochaine étape : initialiser le repository et implémenter un premier lot pilote avant de générer les 60 documents.
