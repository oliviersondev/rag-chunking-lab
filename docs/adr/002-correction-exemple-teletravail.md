# ADR-002 — Aligner l'exemple RH de la méthodologie sur la spécification du corpus

**Statut :** accepté

## Contexte

L'exemple d'annotation de `methodology.md` §4 illustre la question « Dans quelles conditions le télétravail est-il autorisé ? » avec la réponse « Deux jours par semaine après validation du responsable » mais pointe `document_id: "RH-001", version: "1"`. Or `corpus-specification.md` établit la vérité métier suivante : télétravail **v1 = 1 jour hebdomadaire** (politique archivée, `RH-001`) et **v2 = 2 jours après validation du responsable** (applicable depuis le 1er septembre 2026, `RH-002`). La question étant au présent, la bonne source est la v2. La contradiction doit être tranchée avant toute annotation du corpus (M1), conformément à la règle de la feuille de route : signaler et documenter, ne pas corriger silencieusement.

## Décision

Nous alignons l'exemple de `methodology.md` §4 sur la spécification (option A) : la preuve pointe désormais

```json
"acceptable_evidence_sets": [[{"document_id": "RH-002", "version": "2", "start": 120, "end": 195}]]
```

La question et la réponse restent inchangées (« Deux jours par semaine après validation du responsable »). Les offsets `[120, 195)` demeurent illustratifs et seront régénérés à l'annotation réelle, comme indiqué dans le document.

## Rationale

- `corpus-specification.md` est le document le plus avancé du cadrage : il fige l'inventaire des 60 documents (§3), la vérité métier (§5) et les exemples de questions (§6, qui rattache « aujourd'hui » à `RH-002`). Il est donc la référence.
- La question emploie le présent (« est-il autorisé ») : elle porte sur la règle en vigueur, c'est-à-dire la v2.
- `methodology.md` se présente comme un protocole dont l'exemple porte la mention « offsets à générer réellement » ; c'est lui qui doit être mis en conformité.

## Alternatives considérées

- **Option B** — conserver `RH-001`/v1 et changer la réponse en « Un jour hebdomadaire » en ajoutant `as_of` passé : transforme l'exemple en question historique, moins fidèle à l'intention (question au présent). Écartée.
- **Ne rien modifier** — laisser la contradiction cohabiter : inacceptable, elle se propagerait au registre de faits et aux questions de version (RH-001/RH-002).

## Conséquences

- L'exemple de `methodology.md` §4 est désormais cohérent avec la spécification. Aucun autre document normatif n'est modifié.
- Le registre de faits (M1) devra coder : `RH-001` v1 = 1 jour hebdomadaire (archivée) ; `RH-002` v2 = 2 jours après validation du responsable (depuis le 1er septembre 2026). Les questions historiques pointeront la v1 ; les questions au présent, la v2.