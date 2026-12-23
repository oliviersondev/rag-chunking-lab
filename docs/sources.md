# RAG Chunking Lab — Étude des sources

**Version :** 0.1 — 23 décembre 2026

**Statut :** cadrage documentaire initial, avant expérimentation.

## 1. Objectif

Produire un guide opérationnel pour les entreprises souhaitant intégrer leur patrimoine documentaire dans un RAG. Le guide doit permettre d'auditer un corpus, de choisir une stratégie de chunking, de l'implémenter et de vérifier sa pertinence par des mesures reproductibles.

Ce travail prolonge l'article Peaks consacré au RAG à la suite du DevFest Lyon. Il s'appuie sur la formation de Stéphane Robert, sans en reproduire les exemples de code ni présenter ses recommandations comme des résultats de notre propre benchmark.

## 2. Sources principales consultées

Auteur : Stéphane Robert. Consultation : 23 décembre 2026.

| ID | Source | Périmètre |
|---|---|---|
| S01 | [Introduction au RAG](https://www.stephane-robert.info/docs/developper/programmation/python/rag-introduction/) | Architecture, décisions de conception |
| S02 | [Nettoyer les textes](https://www.stephane-robert.info/docs/developper/programmation/python/traitement-texte/) | Prétraitement et segmentation |
| S03 | [Chunking & indexation](https://www.stephane-robert.info/docs/developper/programmation/python/rag-chunking/) | Découpage par taille, phrases et sections |
| S04 | [Chunking sémantique](https://www.stephane-robert.info/docs/developper/programmation/python/chunking-semantique/) | Frontières sémantiques et coût |

### S01 — Introduction au RAG

**Enseignements de la source.** L'indexation et la recherche constituent deux phases distinctes. La granularité documentaire, le modèle vectoriel, le nombre de résultats et le mode de recherche influencent la qualité du système. L'auteur préconise un modèle adapté à la langue, un découpage initial de quelques centaines de mots et une évaluation sur des questions. La recherche lexicale complète utilement la recherche dense pour les références exactes.

**Application au laboratoire.** Isoler le retrieval avant d'introduire la génération. Fixer le modèle, la distance et les questions. Ne pas confondre mots et tokens. Tester ultérieurement l'interaction entre chunking et recherche hybride.

### S02 — Nettoyage des textes

**Enseignements de la source.** Le cours propose une normalisation Unicode NFC, l'élimination des fragments HTML et caractères invisibles, puis la réduction des espaces superflus. Il présente une segmentation déterministe par ponctuation et majuscule, avec recours possible à un segmenteur NLP lorsque les textes sont plus complexes.

**Application au laboratoire.** Conserver une représentation structurée avant nettoyage. Ne pas supprimer indistinctement les espaces, tabulations, balises ou caractères invisibles : ils peuvent être significatifs dans du code, des tableaux ou certaines langues. Une regex HTML peut supprimer des génériques de code ou des comparaisons. Tester les abréviations françaises, listes, décimaux et blocs techniques. Conserver la provenance et une correspondance vers le document original.

### S03 — Chunking et indexation

**Enseignements de la source.** Le cours détaille trois méthodes : fenêtres de mots, regroupement de phrases et sections Markdown. Il propose un recouvrement initial de 10 à 20 % pour les fenêtres, et l'ajout du titre de section au texte indexé. Le choix dépend du document : structure exploitable, prose ou contenu hétérogène. Le sémantique est présenté comme une optimisation supplémentaire.

**Application au laboratoire.** Les exemples pédagogiques ne constituent pas un parseur Markdown complet. Préserver la hiérarchie des titres, les blocs de code et les tableaux. Imposer une limite compatible avec le tokenizer du modèle, même pour les phrases ou sections très longues. Le recouvrement réduit certaines ruptures mais ne garantit pas la conservation de toute idée. Mesurer aussi la redondance des résultats.

### S04 — Chunking sémantique

**Enseignements de la source.** La méthode vectorise les phrases et compare les phrases adjacentes. Les frontières sont déterminées par un seuil relatif au document : moyenne des similarités moins leur écart-type population. L'auteur privilégie cette approche pour la prose dépourvue de structure et souligne le coût des embeddings supplémentaires. Il propose de privilégier les sections lorsqu'elles existent.

**Application au laboratoire.** Ce seuil est une heuristique, non une preuve statistique de changement de sujet. Tester sa sensibilité, les documents courts, les textes homogènes et les changements de thème progressifs. Ajouter des limites de taille minimale et maximale, et comptabiliser séparément les embeddings utilisés pour découper et ceux utilisés pour indexer. Le batching et le cache peuvent réduire les coûts pratiques.

## 3. Stratégies candidates — propositions du projet

| ID | Stratégie | Principe | Risque principal |
|---|---|---|---|
| C01 | Fixe | Fenêtres de tokens avec overlap configurable | Rupture d'une unité logique |
| C02 | Phrases | Regrouper des phrases sous un budget | Segmentation incorrecte |
| C03 | Structurelle | Exploiter titres, sections et blocs | Sections trop grandes ou mal extraites |
| C04 | Récursive | Séparateurs hiérarchisés jusqu'au budget | Perte de structure selon les séparateurs |
| C05 | Sémantique | Détecter des transitions entre unités de sens | Coût et seuil instable |
| C06 | Parent-enfant | Rechercher de petits segments, restituer un contexte parent | Bruit et budget de contexte |

C04 et C06 sont des extensions proposées par le projet. C06 modifie également la restitution du retrieval : elle devra faire l'objet d'une comparaison séparée à budget de contexte équivalent.

## 4. Hypothèses à vérifier

| ID | Hypothèse (non démontrée) | Mesure proposée |
|---|---|---|
| H01 | Le découpage structurel améliore la récupération des procédures bien structurées | Couverture des preuves et précision |
| H02 | Un overlap modéré réduit les pertes aux frontières | Couverture, duplication, volume indexé |
| H03 | Le sémantique apporte un gain sur les comptes rendus sans titres | Couverture, MRR, coût de préparation |
| H04 | L'ajout du chemin des titres aide à désambiguïser les sections similaires | MRR et précision |
| H05 | Les petits chunks améliorent la localisation mais peuvent perdre des conditions et exceptions | Couverture des preuves multiples |
| H06 | Le parent-enfant améliore la restitution du contexte sans trop de bruit | Couverture à budget de tokens égal |
| H07 | Un découpage spécialisé des tableaux préserve mieux les relations ligne-colonne | Exactitude des preuves tarifaires |
| H08 | Une stratégie par famille documentaire surpasse une configuration unique | Résultats macro par famille sur test indépendant |

## 5. Conséquences pour le protocole expérimental

- Corpus et questions identiques entre configurations ; extraction commune et versionnée.
- Jeu de développement distinct du jeu de test pour éviter de sélectionner les paramètres sur les résultats finaux.
- Annoter les preuves attendues par document et passages sources, jamais par identifiants de chunks propres à une stratégie.
- Définir la pertinence d'un chunk par son apport à une preuve annotée ; calculer Precision@K sur les résultats et Recall des preuves sur les unités sources distinctes. Ne pas compter deux fois une preuve dupliquée par overlap.
- MRR : inverse du rang du premier résultat pertinent, zéro en cas d'échec.
- Mesurer également la couverture complète des preuves nécessaires aux questions multi-passages, le volume indexé, la duplication, le temps de préparation et la latence.
- Comparer à K constant et à budget de contexte constant : des chunks de tailles différentes ne représentent pas la même quantité de texte.
- Commencer par une recherche dense exacte pour isoler le chunking ; évaluer ensuite l'index approximatif et l'hybride séparément.
- Tester initialement 256 et 512 tokens, avec 0 et 10 % de recouvrement pour les méthodes compatibles. Étendre à 128, 1024 et 20 % si utile. Ne pas imposer une grille identique à des stratégies dont les paramètres diffèrent.
- Mesurer les tokens avec le tokenizer réel, titres et métadonnées textuelles inclus ; interdire la troncature silencieuse.
- Enregistrer versions, paramètres, empreintes du corpus, modèle et environnement matériel.

## 6. Spécificités du contexte d'entreprise

| Document | Unité logique à préserver | Point de vigilance |
|---|---|---|
| Politique RH | Règle, conditions et exceptions | Versions et dates d'effet |
| Procédure IT | Étapes et prérequis | Commandes, erreurs, blocs de code |
| Catalogue tarifaire | Ligne et en-têtes associés | Unités, devises, cellules fusionnées |
| Contrat | Clause et références associées | Exceptions, renvois, confidentialité |
| Compte rendu | Décision, responsable, échéance | Changements de sujet |
| FAQ | Question et réponse | Questions proches mais différentes |

Métadonnées proposées : document_id, version, source_uri, page, section_path, source_span, langue, classification, droits d'accès, chunking_version. Les droits doivent être appliqués avant restitution, y compris pour les parents et voisins. Ne pas fusionner des contenus de périmètres d'accès différents.

Ces choix sont des propositions du laboratoire, pas des prescriptions attribuées à la formation.

## 7. Lectures complémentaires à effectuer

Le sommaire de la formation mentionne les chapitres suivants, non analysés en détail à ce stade : récupération avec Trafilatura, embeddings et similarité, Qdrant, RAG pratique, RAG avancé, re-ranking et RAG en production.

Références complémentaires candidates, non vérifiées dans cette étude :

- Documentation Docling : https://docling-project.github.io/docling/ — extraction structurée et chunking.
- Documentation Qdrant : https://qdrant.tech/documentation/ — recherche et filtrage.
- BGE-M3 : https://huggingface.co/BAAI/bge-m3 — modèle multilingue candidat.
- Documentation spaCy : https://spacy.io/ — segmentation linguistique.

Vérifier leurs versions, licences, limites et adéquation au corpus avant de les retenir. La stack Python/uv/Docling/BGE-M3/Ollama/Qdrant reste provisoire ; un prototype de recherche exacte peut fonctionner sans serveur vectoriel.

## 8. Règles éditoriales

- Attribuer explicitement les enseignements empruntés à Stéphane Robert.
- Écrire des exemples et implémentations originaux ; vérifier les licences avant toute réutilisation de code.
- Séparer recommandations initiales, hypothèses et résultats mesurés.
- Publier les limites et les résultats négatifs, pas uniquement la meilleure configuration.
- Ne pas présenter un corpus synthétique comme représentatif de toutes les entreprises.
- Ne pas utiliser de données internes réelles sans autorisation et règles de confidentialité adaptées.

## 9. Suite du projet

1. Rédiger `methodology.md` : protocole détaillé, métriques, critères de succès, plan de comparaison.
2. Rédiger `corpus-specification.md` : entreprise fictive, documents, preuves et questions.
3. Créer le repository et un premier pipeline minimal avec C01.
4. Valider le pipeline sur quelques documents avant d'étendre les stratégies.
5. Exécuter les benchmarks et construire l'arbre de décision à partir des résultats.

**Limites de cette version :** étude initiale de quatre chapitres, sans exécution des exemples ni revue bibliographique exhaustive. Aucun résultat expérimental disponible. Les paramètres et technologies proposés devront être validés.
