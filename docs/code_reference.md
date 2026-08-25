# Référence du code — implémentation Soul Graph

## Statut

La migration du prototype vers le modèle Soul Graph est maintenant implémentée dans `src/`.

Le code demeure une **implémentation de référence minimale** : il fournit le modèle de données, la propagation déterministe, les snapshots, les transformations biographiques explicites, les hypothèses symboliques et l'adaptateur Kristal. Il ne contient pas encore de parseur sémantique avancé ni de moteur de rendu capable d'imiter finement la voix d'une personne.

## Modules

- `src/models.py` — `SoulNode`, `SoulEdge`, `SoulGraph`, `SoulSnapshot`, `Stimulus`, `ReactionState`.
- `src/soul_graph.py` — prédicats causaux, validation, IDs déterministes, construction des snapshots.
- `src/activation.py` — ancrage lexical/explicite, propagation bornée, inhibition, affect et tendances de réaction.
- `src/engine.py` — orchestration `SoulSnapshot + Stimulus -> ReactionState`; le snapshot reste inchangé.
- `src/evolution.py` — création **explicite** d'un snapshot ultérieur; jamais appelée automatiquement par `react()`.
- `src/hypotheses.py` — propositions symboliques, dont natal chart, marquées `hypothesized_innate`.
- `src/numerology.py` — calculs numérologiques historiques, utilisés comme source d'hypothèses.
- `src/projections.py` — `TraitVector` dérivé du graphe.
- `src/kristal.py` — projection vers un `Structured Epistemic State` de forme Kristal v5 et retour.
- `src/renderer.py` — renderer déterministe minimal de debug.
- `src/safety.py` — couche de sécurité externe à la personnalité.
- `src/ethics.py` — shim de compatibilité déprécié; ignore les traits du personnage.
- `src/interpolation.py` — utilitaires historiques 1→9, conservés comme projection secondaire.
- `src/ontology.py` — lecture robuste de l'ontologie historique `pi_ontology.json`.

## API minimale

```python
from src.engine import ArtificialSoulEngine
from src.models import SoulNode, SoulEdge
from src.soul_graph import make_edge_id

engine = ArtificialSoulEngine()

nodes = [
    SoulNode("concept:dog", "Concept", "chien"),
    SoulNode("assoc:danger", "Association", "danger", origin="acquired"),
    SoulNode("reaction:avoid", "ReactionPattern", "évitement",
             properties={"tendency": "avoid"}),
]

edges = [
    SoulEdge(make_edge_id("concept:dog", "activates", "assoc:danger"),
             "concept:dog", "activates", "assoc:danger", {"strength": 0.8}),
    SoulEdge(make_edge_id("assoc:danger", "predisposes_to", "reaction:avoid"),
             "assoc:danger", "predisposes_to", "reaction:avoid", {"strength": 0.8}),
]

snapshot = engine.build_snapshot(
    person_id="person:example",
    nodes=nodes,
    edges=edges,
    valid_during={"age": 30},
)

result = engine.react(snapshot=snapshot, stimulus="Un chien arrive.")
```

La sortie comprend `reaction_state`, la trace d'activation, le texte de debug optionnel et l'information de sécurité externe.

## Évolution biographique

```python
from src.evolution import derive_snapshot

later = derive_snapshot(
    snapshot,
    valid_during={"age": 40},
    add_nodes=[...],
    remove_node_ids=[...],
    biographical_causes=[...],
)
```

Cette opération crée un nouvel objet et place `snapshot.snapshot_id` dans `source_snapshot_ref`.

## Hypothèses natal chart

Le projet ne définit pas encore de calcul astrologique normatif. Il fournit plutôt une frontière explicite : un calculateur externe peut produire des `SymbolicProposal`, qui restent des hypothèses identifiables et peuvent être exclues du moteur par `EngineConfig(include_hypothesized=False)`.

## Tests

```bash
pytest
```

Les tests vérifient notamment l'immuabilité, le déterminisme, l'inhibition, la non-propagation des liens sémantiques, la séparation de la sécurité, les transformations biographiques, les hypothèses symboliques et l'adaptateur Kristal.
