# Snapshots biographiques

## 1. But

Représenter la même personne à différents âges sans apprentissage automatique en session.

---

## 2. Structure

```json
{
  "person_id": "person:john-doe",
  "snapshot_id": "sha256:...",
  "valid_during": {
    "from_age": 30,
    "to_age": 39
  },
  "source_snapshot_ref": "sha256:..."
}
```

---

## 3. Transformation

Plusieurs épisodes datés peuvent étayer une hypothèse de transformation. Le cadre TESSERA décrit ce passage de séquences répétées en situation à des changements plus durables. Dans les données d’un snapshot, le fait documenté, le récit qu’en donne le sujet et la modification proposée par l’auteur du graphe ont chacun leur provenance. Le snapshot fictif de John à 35 ans illustre ces trois entrées dans `metadata.biographical_evidence`. [Wrzus et Roberts, 2017](https://journals.sagepub.com/doi/10.1177/1088868316652279) · [McAdams et Pals, 2006](https://pubmed.ncbi.nlm.nih.gov/16594837/)

Une transformation doit décrire séparément :

- événements ;
- mécanismes affectés ;
- direction du changement ;
- sources ;
- degré de confiance ;
- justification éditoriale.

Exemple :

```json
{
  "event": "event:friendship-bob",
  "changes": [
    {
      "target": "association:group-x-threat",
      "operation": "weaken",
      "magnitude": 0.4,
      "reason": "repeated contradictory experience"
    }
  ]
}
```

Ce format décrit une **décision de modélisation**. Il ne prétend pas mesurer directement la psychologie réelle avec une précision numérique.

---

## 4. Types de changement

```text
add_node
remove_node
strengthen_edge
weaken_edge
add_inhibition
revise_belief
supersede_belief
add_memory
change_context_rule
change_intellectual_rule
```

Pour un artefact content-addressed, le résultat est un nouveau snapshot.

---

## 5. Maturation

La maturation peut être représentée comme un ensemble de transformations documentées, par exemple :

- meilleure inhibition d’une réaction impulsive ;
- augmentation d’une règle de réévaluation ;
- abandon d’une croyance absolue ;
- complexification d’une catégorie sociale ;
- déplacement d’une valeur prioritaire.

Le système ne doit pas utiliser « maturité » comme explication opaque lorsqu’une transformation plus précise peut être décrite.

---

## 6. Reconstruction d’une personne historique

Lorsqu’une personne n’est plus disponible pour validation directe, les snapshots peuvent être construits à partir de :

- écrits datés ;
- entrevues ;
- témoignages ;
- décisions ou comportements documentés ;
- biographies ;
- sources primaires et secondaires.

La provenance et le désaccord entre sources sont essentiels.

---

## 7. Identité simulée

Même avec plusieurs snapshots très fidèles, le système représente une **reconstruction**.

Il ne doit pas présenter le modèle comme une continuité réelle de la personne.
