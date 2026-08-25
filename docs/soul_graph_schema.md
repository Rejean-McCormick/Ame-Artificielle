# Soul Graph Schema — profil psycho-causal

## 1. Statut

Spécification de travail pour le profil applicatif proposé :

```text
kristal.v5:soul-graph
```

Ce profil appartient au projet Âme Artificielle. Il ne modifie pas le cœur de Kristal v5.

---

## 2. Objectif

Définir un vocabulaire suffisamment petit pour représenter un sujet sous forme de graphe sémantique tout en permettant :

- la propagation d’activation ;
- la provenance ;
- les snapshots temporels ;
- la distinction hypothèse / observation ;
- les projections de traits ;
- l’explication des réactions.

---

## 3. Nœud

Forme logique :

```json
{
  "node_id": "soul:node:...",
  "node_type": "Belief",
  "label": "...",
  "description": "...",
  "origin": "acquired",
  "properties": {}
}
```

### `node_type`

Valeurs de base :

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
Person
Group
Object
Event
Context
```

### `origin`

```text
innate
acquired
mixed
unknown
hypothesized_innate
```

`hypothesized_innate` est utile lorsqu’une disposition provient d’une couche comme la carte natale ou la numérologie et n’est pas encore confirmée par d’autres observations.

---

## 4. Relation

Forme logique :

```json
{
  "edge_id": "soul:edge:...",
  "source": "soul:node:a",
  "predicate": "soul:activates",
  "target": "soul:node:b",
  "qualifiers": {
    "strength": 0.72,
    "polarity": "facilitating",
    "activation_threshold": 0.25,
    "processing_layers": [4, 5],
    "conditions": []
  }
}
```

### Relations sémantiques

```text
is_a
part_of
related_to
represents
concerns
```

### Relations cognitives

```text
believes
expects
interprets_as
generalizes_to
compares_with
contradicts
confirms
```

### Relations de propagation

```text
activates
inhibits
reinforces
weakens
predisposes_to
contributes_to
triggers_reappraisal_of
```

### Relations biographiques

```text
formed_by
strengthened_by
weakened_by
revised_by
resolved_through
supersedes
```

---

## 5. Qualificateurs psycho-causaux

Ces champs ne sont **pas** des niveaux de certitude Kristal :

```text
strength
polarity
activation_threshold
decay
context_weight
processing_layers
valid_during
```

`strength` décrit la force dans la personnalité modélisée.

La confiance que nous avons dans cette description appartient aux métadonnées épistémiques Kristal.

---

## 6. Représentation Kristal

Le mapping recommandé utilise un `Structured Epistemic State`.

Chaque nœud, relation ou proposition importante peut être représenté par une assertion dont `statement` est défini par ce profil.

Exemple conceptuel :

```json
{
  "assertion_id": "sha256:...",
  "statement": {
    "subject": {"id": "person:john@25"},
    "predicate": {"id": "soul:holds_belief"},
    "object": {"id": "belief:b17"},
    "qualifiers": [
      {"predicate": {"id": "soul:strength"}, "object": {"kind": "number", "value": 0.9}}
    ]
  },
  "assertion_status": "sourced",
  "certainty_level": "medium",
  "scope": {
    "domain": "research",
    "subdomain": "artificial-soul",
    "time_window": "age:25"
  },
  "provenance_refs": ["source:bio:42"]
}
```

Les noms exacts d’IRI/IDs devront être stabilisés avant implémentation.

---

## 7. Couches symboliques

Une assertion dérivée d’un modèle symbolique doit conserver sa source de dérivation.

Exemple :

```text
source_model = natal_chart
assertion_status = hypothesis
validated_as = symbolic_model
```

ou l’équivalent permis par le profil Kristal actif.

Le moteur peut choisir d’inclure ou d’exclure ces hypothèses selon sa configuration.

---

## 8. Projection de traits

Un trait est calculé à partir d’un ensemble de motifs du graphe :

```text
trait_score = projection(graph, trait_definition)
```

Une définition de trait peut référencer :

- types de nœuds ;
- relations ;
- forces ;
- conditions ;
- importance de certains chemins.

Le `TraitVector` n’est donc pas source de vérité du snapshot.

---

## 9. Contraintes

- Les relations sémantiques ne doivent pas être parcourues comme causales sans règle explicite.
- Les cycles sont autorisés dans le graphe, mais l’algorithme d’activation doit être borné.
- Les émotions de session ne sont pas persistées dans le snapshot par défaut.
- Un nouveau snapshot reçoit une nouvelle identité lorsque son contenu stable change.
