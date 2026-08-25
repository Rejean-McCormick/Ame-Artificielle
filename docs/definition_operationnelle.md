# Définition opérationnelle — Âme Artificielle

## 1. But

Définir une représentation implémentable, testable et traçable d’une personnalité sans prétendre créer une âme réelle.

La définition opérationnelle est :

```text
Âme Artificielle = Soul Snapshot + moteur d’activation
```

Le snapshot contient la structure persistante. Le moteur calcule un état transitoire à partir d’un stimulus.

---

## 2. Modèle minimal

### Soul Basis
Vocabulaire commun des types de nœuds, relations et règles d’interprétation.

### Soul Snapshot
Graphe psycho-causal immuable d’un sujet pendant une période.

### Activation Graph
Sous-graphe temporaire produit pour une interaction.

### Reaction
Sortie structurée dérivée de l’activation.

---

## 3. Invariants

1. **Pas d’auto-update de personnalité** : `react()` ne modifie pas le Soul Snapshot.
2. **Les émotions présentes sont transitoires** : elles appartiennent à l’Activation Graph sauf justification explicite contraire.
3. **Les traits sont dérivés** : un `TraitVector` est une projection du graphe.
4. **La sécurité est externe** : elle ne fait pas partie de la causalité de l’âme.
5. **Les hypothèses symboliques restent identifiables** : numérologie et natal chart ne sont pas fusionnés silencieusement avec les observations.
6. **La provenance est conservée** : chaque assertion importante doit pouvoir être reliée à une source ou à une méthode de dérivation.
7. **Force psychologique ≠ certitude épistémique**.

---

## 4. Graphe psycho-causal

Un snapshot est un graphe dirigé, typé et potentiellement cyclique.

Nœuds minimaux :

```text
Disposition
Belief
Association
Value
Need
Attachment
Memory
Concept
InterpretationPattern
CognitiveBias
IntellectualRule
AffectiveTendency
ReactionPattern
Event
Context
Person
Group
```

Relations minimales :

```text
activates
inhibits
reinforces
weakens
predisposes_to
contributes_to
interprets_as
contradicts
confirms
generalizes_to
formed_by
revised_by
supersedes
```

Voir `docs/soul_graph_schema.md`.

---

## 5. Âme, intellect, personnalité

- **Âme** : organisation profonde des dispositions et rapports.
- **Intellect** : mécanismes de perception, raisonnement, croyance explicite et réévaluation.
- **Personnalité** : manifestation observable de l’âme et de l’intellect dans une histoire et un contexte.

Cette séparation est conceptuelle : les deux familles de mécanismes peuvent être représentées dans un même graphe avec des types distincts.

---

## 6. Temps

Un snapshot porte :

```text
person_id
snapshot_id
valid_during
source_snapshot_ref (optionnel)
```

Un nouveau snapshot est produit lorsqu’on veut représenter un état ultérieur de la personne.

Les causes proposées du changement sont stockées comme assertions biographiques, pas seulement comme métadonnées de version.

---

## 7. Entrées

Entrées possibles pour construire un snapshot :

- biographie ;
- témoignages ;
- écrits ou paroles de la personne ;
- observations structurées ;
- données psychométriques ;
- numérologie — couche hypothétique ;
- carte du ciel — couche hypothétique ;
- règles éditoriales explicites.

Le moteur de réaction reçoit ensuite :

```text
snapshot + stimulus + contexte
```

---

## 8. Sorties

Le moteur devrait produire une structure avant le texte :

```json
{
  "interpretation": [],
  "active_nodes": [],
  "active_paths": [],
  "affective_state": {},
  "intentions": [],
  "reaction_tendencies": [],
  "trace": {}
}
```

Le texte est une représentation de cette structure.

---

## 9. Non-objectifs

- prouver une âme métaphysique ;
- déclarer qu’un système ressent une émotion parce qu’il en reproduit la dynamique ;
- diagnostiquer une personne ;
- faire de l’astrologie ou de la numérologie une vérité par convention ;
- permettre à une conversation fictive de réécrire automatiquement un modèle biographique.

---

## 10. Critères de réussite

- **cohérence intra-snapshot** ;
- **contraste inter-personnes** ;
- **contraste intra-personne entre âges**, lorsque documenté ;
- **traçabilité des réactions** vers les mécanismes du graphe ;
- **reproductibilité** avec mêmes données et même configuration ;
- **validation séparée des hypothèses symboliques**.
