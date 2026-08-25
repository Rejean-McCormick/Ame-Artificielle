from copy import deepcopy

from src.activation import ActivationConfig, anchor_stimulus, propagate
from src.engine import ArtificialSoulEngine, EngineConfig
from src.models import SoulEdge, SoulGraph, SoulNode, Stimulus
from src.soul_graph import make_edge_id, make_snapshot


def edge(source, predicate, target, strength=1.0):
    return SoulEdge(make_edge_id(source, predicate, target), source, predicate, target, {"strength": strength})


def simple_snapshot():
    nodes = (
        SoulNode("concept:dog", "Concept", "chien", properties={"aliases": ["dog"]}),
        SoulNode("assoc:danger", "Association", "danger", origin="acquired"),
        SoulNode("affect:fear", "AffectiveTendency", "peur", properties={"affect": {"threat_activation": 1.0, "valence": -1.0}}),
        SoulNode("reaction:avoid", "ReactionPattern", "éviter", properties={"tendency": "avoid"}),
    )
    edges = (
        edge("concept:dog", "activates", "assoc:danger", .9),
        edge("assoc:danger", "activates", "affect:fear", .9),
        edge("affect:fear", "predisposes_to", "reaction:avoid", .9),
    )
    return make_snapshot(person_id="person:test", graph=SoulGraph(nodes, edges), valid_during={"age": 20})


def test_react_does_not_mutate_snapshot():
    engine = ArtificialSoulEngine(EngineConfig(safety_enabled=False))
    snapshot = simple_snapshot()
    before = snapshot.to_dict()
    result = engine.react(snapshot=snapshot, stimulus="Un chien arrive.")
    assert snapshot.to_dict() == before
    assert result["snapshot_unchanged"] is True


def test_deterministic_same_input_same_reaction_state():
    engine = ArtificialSoulEngine(EngineConfig(safety_enabled=False))
    snapshot = simple_snapshot()
    a = engine.react(snapshot=snapshot, stimulus="Un chien arrive.")["reaction_state"]
    b = engine.react(snapshot=snapshot, stimulus="Un chien arrive.")["reaction_state"]
    assert a == b


def test_semantic_relation_does_not_propagate():
    graph = SoulGraph(
        nodes=(SoulNode("a", "Concept", "alpha"), SoulNode("b", "Belief", "beta")),
        edges=(edge("a", "related_to", "b"),),
    )
    entries = [{"node_id": "a", "score": 1.0}]
    active, paths, _ = propagate(graph, entries, ActivationConfig())
    ids = {x.node_id for x in active}
    assert "a" in ids
    assert "b" not in ids
    assert not paths


def test_inhibition_reduces_active_target():
    graph = SoulGraph(
        nodes=(
            SoulNode("target", "Association", "target"),
            SoulNode("inhibitor", "IntellectualRule", "inhibitor"),
        ),
        edges=(edge("inhibitor", "inhibits", "target", 1.0),),
    )
    entries = [{"node_id": "target", "score": 1.0}, {"node_id": "inhibitor", "score": 1.0}]
    active, _, _ = propagate(graph, entries, ActivationConfig(default_decay=.8, activation_threshold=.01))
    scores = {x.node_id: x.activation for x in active}
    assert scores["target"] < 1.0


def test_hypothesized_nodes_can_be_excluded_from_anchoring():
    graph = SoulGraph(
        nodes=(SoulNode("hyp", "Disposition", "leadership", origin="hypothesized_innate"),),
        edges=(),
    )
    stimulus = Stimulus(text="leadership")
    assert anchor_stimulus(graph, stimulus, ActivationConfig(include_hypothesized=True))
    assert not anchor_stimulus(graph, stimulus, ActivationConfig(include_hypothesized=False))


def test_reaction_path_reaches_reaction_pattern():
    engine = ArtificialSoulEngine(EngineConfig(safety_enabled=False))
    result = engine.react(snapshot=simple_snapshot(), stimulus="chien")
    tendencies = result["reaction_state"]["reaction_tendencies"]
    assert tendencies
    assert tendencies[0]["tendency"] == "avoid"
