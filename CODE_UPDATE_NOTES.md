# Code update — Soul Graph runtime

## Migration réalisée

Le prototype a été migré du modèle mutable `TraitVector + axis + mood` vers :

```text
SoulSnapshot immuable
  + Stimulus
  -> ancrage sémantique
  -> propagation psycho-causale bornée
  -> interprétations
  -> affect transitoire
  -> intentions / tendances de réaction
  -> renderer
```

## Nouveaux modules

- `src/models.py`
- `src/soul_graph.py`
- `src/activation.py`
- `src/evolution.py`
- `src/hypotheses.py`
- `src/projections.py`
- `src/kristal.py`
- `src/renderer.py`
- `src/safety.py`
- `src/io.py`

## Modules migrés / conservés

- `src/engine.py` : réécrit autour de `SoulSnapshot`.
- `src/ethics.py` : shim déprécié; ne reçoit plus la personnalité dans la décision.
- `src/ontology.py` : lecture réparée du JSON historique, y compris code fences Markdown.
- `src/numerology.py` : conservé; produit maintenant des hypothèses via le builder legacy de l'engine.
- `src/interpolation.py` : conservé comme projection secondaire 1→9.

## Exemples et schéma

- `examples/john_doe_snapshots.py`
- `examples/data/john-doe-age-20.snapshot.json`
- `examples/data/john-doe-age-35.snapshot.json`
- `schemas/soul-graph.schema.json`

## Validation

`pytest` : 22 tests passent.

Les tests couvrent notamment : immuabilité, déterminisme, inhibition, non-propagation des relations sémantiques, projections, Kristal, évolution biographique explicite, hypothèses natal chart et séparation de la sécurité.
