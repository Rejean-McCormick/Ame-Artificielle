# Référence du code — implémentation Soul Graph

## Statut

La migration du prototype vers le modèle Soul Graph est maintenant implémentée dans `src/`.

Le code demeure une **implémentation de référence minimale** : il fournit le modèle de données, la propagation déterministe, les snapshots, les transformations biographiques explicites, les hypothèses symboliques et l'adaptateur Kristal. Il ne contient pas encore de parseur sémantique avancé ni de moteur de rendu capable d'imiter finement la voix d'une personne.

## Modules

- `src/models.py` — `SoulNode`, `SoulEdge`, `SoulGraph`, `SoulSnapshot`, `Stimulus`, `ReactionState`.
- `src/soul_graph.py` — prédicats causaux, validation, IDs déterministes, construction des snapshots.
- `src/activation.py` — ancrage lexical ou structuré, indices de situation, propagation bornée, réévaluation, affect et tendances de réaction.
- `src/inner_state.py` — état affectif des neuf niveaux, accès à la conscience et gain lié au focus.
- `src/engine.py` — orchestration `SoulSnapshot + Stimulus -> ReactionState`; le snapshot reste inchangé.
- `src/scene.py` — état temporaire de scène, registre des occurrences et changements par tour.
- `src/evolution.py` — création **explicite** d'un snapshot ultérieur; jamais appelée automatiquement par `react()`.
- `src/hypotheses.py` — propositions symboliques, dont natal chart, marquées `hypothesized_innate`.
- `src/numerology.py` — calculs numérologiques historiques, utilisés comme source d'hypothèses.
- `src/projections.py` — `TraitVector` dérivé du graphe et signature comportementale construite à partir de réactions simulées.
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

## Scène évolutive

`engine.start_scene(snapshot=...)` retourne un `SceneState` lié au `snapshot_id`. `engine.advance_scene(snapshot=..., scene=..., stimulus=...)` retourne un autre `SceneState`. L'appelant peut avancer plusieurs fois à partir du même état, par exemple pour comparer deux observations au tour suivant.

```python
from examples.john_doe_scene import john_scene_snapshot
from examples.john_doe_snapshots import GROUP_MEETING
from src.engine import ArtificialSoulEngine

engine = ArtificialSoulEngine()
snapshot = john_scene_snapshot()
start = engine.start_scene(snapshot=snapshot)
meeting = engine.advance_scene(
    snapshot=snapshot,
    scene=start,
    stimulus={
        "events": [{
            "occurrence_id": "meeting-1",
            "node_id": GROUP_MEETING,
            "status": "actual",
            "features": {"hand_raised": True, "witnesses_present": True, "witness_verified": None},
        }],
    },
)

corroborated = engine.advance_scene(
    snapshot=snapshot,
    scene=meeting,
    stimulus={"events": [{
        "occurrence_id": "meeting-1",
        "features": {
            "explanation": "greeting",
            "gesture_target": "another_person",
            "witness_verified": True,
        },
    }]},
)
unclear = engine.advance_scene(
    snapshot=snapshot,
    scene=meeting,
    stimulus={"events": [{
        "occurrence_id": "meeting-1",
        "features": {"explanation": "unclear", "witness_verified": False},
    }]},
)

for scene in (corroborated, unclear):
    turn = scene.latest
    print(turn.number, turn.reaction["text"])
    print(turn.event_changes, turn.appraisal_changes)
```

Le premier signalement d'une occurrence fournit `occurrence_id` et `node_id`. Au tour suivant, le même `occurrence_id` suffit pour adresser l'occurrence et fournir de nouvelles observations. Ici, chaque branche conserve la main levée et la présence du témoin, puis précise si le témoin corrobore l'explication. La menace apparaît dans l'évaluation du personnage. `.events` contient le tuple des occurrences courantes et `.turns` la séquence des tours. `.to_dict()` produit une représentation de la scène consultable sous forme de dictionnaire.

`.latest` donne le dernier tour, avec son `.number`, ses `.event_changes`, ses `.appraisal_changes`, son éventuel `.focus_change` et sa `.reaction`. La réaction contient la sortie complète du moteur, avec `reaction_state`, la trace, le texte de rendu et les informations de sécurité. Le dernier texte de l'interlocuteur, les concepts et les acteurs s'appliquent au tour auquel ils sont transmis. Le focus déclaré dans le contexte persiste jusqu'à une nouvelle indication. L'appelant formule et fournit explicitement les observations structurées tirées d'une réponse. [Spécification des mises à jour](engine_spec.md#91-scène-évolutive) · [Démo John Doe](../examples/john_doe_scene.py)

## Signature comportementale

```python
from examples.john_doe_snapshots import REASSURING_MEETING, RISKY_MEETING, john_at_35, meeting_stimulus

signature = engine.behavioral_signature(
    snapshot=john_at_35(),
    situations={
        "sans geste menaçant": meeting_stimulus(REASSURING_MEETING),
        "avec geste menaçant": meeting_stimulus(RISKY_MEETING),
    },
)
```

L’appel utilise le calcul causal avec la même configuration pour chaque scénario. La sortie contient les scores par scénario, la réponse intégrée lorsqu’elle s’applique, le nombre de dominances et la moyenne, la variance et l’écart-type par tendance. Une tendance absente vaut zéro pour le calcul de sa distribution. Les statistiques décrivent les situations fournies et les réactions du moteur.

## Ancrage et focus

```python
snapshot = engine.build_snapshot(
    person_id="person:example",
    nodes=nodes,  # Add processing_layers to the relevant graph nodes.
    edges=edges,
    inner_profile={
        "home_level": 9,
        "levels": {"5": {"baseline_activation": 0.18, "awareness": 0.25, "affect": {"valence": 0.4}}},
    },
)
result = engine.react(snapshot=snapshot, stimulus={"text": "Un chien arrive.", "context": {"focus_level": 5}})
levels = result["reaction_state"]["inner_state"]["levels"]
```

Le profil est enregistré dans les métadonnées du graphe et participe à l'identité du snapshot. Dans une scène, omettre `focus_level` conserve le dernier focus déclaré. Fournir `None` restaure le niveau d'ancrage du personnage. `SceneTurn.focus_change` indique les transitions de focus effectives.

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
