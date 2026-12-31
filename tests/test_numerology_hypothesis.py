import pytest

from src.engine import ArtificialSoulEngine, EngineConfig
from src.hypotheses import apply_numerology_hypothesis
from src.models import SoulEdge, SoulNode
from src.numerology import NumerologyConfig, build_signature
from src.soul_graph import make_edge_id, make_graph, make_snapshot


CUE = "event:ambiguous-request"
OTHER_CUE = "event:unfamiliar-noise"
REACTION = "reaction:seek-information"


def _base_snapshot():
    return make_snapshot(
        person_id="person:test",
        graph=make_graph(
            nodes=(
                SoulNode(CUE, "Event", "demande ambiguë", properties={"event_statuses": ["actual"]}),
                SoulNode(OTHER_CUE, "Event", "bruit inconnu", properties={"event_statuses": ["actual"]}),
                SoulNode(REACTION, "ReactionPattern", properties={"tendency": "seek_information"}),
                SoulNode("person:test", "Person"),
                SoulNode("person:other", "Person"),
            ),
            edges=(
                SoulEdge(make_edge_id(CUE, "predisposes_to", REACTION), CUE, "predisposes_to", REACTION, {"strength": 0.2}),
            ),
        ),
        valid_during={"age": 30},
    )


def _with_hypothesis(snapshot, signature=None, cue_id=CUE, reaction_id=REACTION):
    return apply_numerology_hypothesis(
        snapshot,
        signature=build_signature(name="Alice") if signature is None else signature,
        ambiguous_event_id=cue_id,
        seek_information_id=reaction_id,
    )


def _event(cue_id=CUE, status="actual"):
    return {"events": [{"node_id": cue_id, "status": status, "actor_id": "person:other", "target_id": "person:test"}]}


def _react(snapshot, stimulus, *, include_hypothesized):
    engine = ArtificialSoulEngine(EngineConfig(include_hypothesized=include_hypothesized))
    return engine.react(snapshot=snapshot, stimulus=stimulus, render=False)["reaction_state"]


def test_expression_rule_is_versioned_and_adds_only_one_binding():
    base = _base_snapshot()
    before = base.to_dict()
    derived = _with_hypothesis(base)
    hypotheses = [node for node in derived.graph.nodes if node.origin == "hypothesized_innate"]
    assert len(hypotheses) == 1
    properties = hypotheses[0].properties
    assert properties["rule_id"] == "numerology.expression-7.seek-information"
    assert properties["rule_version"] == 1
    assert properties["signature_encoding"] == "inverted"
    assert properties["signature_digit"] == 7
    assert properties["epistemic_certainty"] == "speculative"
    assert properties["proposed_strength"] == 0.25
    assert properties["minimum_effect_percentage_points"] == 5
    assert properties["observable"] and properties["falsification_criterion"]
    assert base.to_dict() == before
    assert derived.source_snapshot_ref == base.snapshot_id
    assert derived.valid_during == base.valid_during
    assert _with_hypothesis(base).snapshot_id == derived.snapshot_id
    assert _with_hypothesis(derived) is derived
    with pytest.raises(ValueError, match="conflicting graph binding"):
        _with_hypothesis(derived, cue_id=OTHER_CUE)
    with pytest.raises(ValueError, match="compare signatures"):
        _with_hypothesis(derived, build_signature(name="Alba"))


def test_only_the_inverted_expression_7_signature_matches():
    base = _base_snapshot()
    for signature in (
        build_signature(name="Alba"),
        build_signature(name="Alice", cfg=NumerologyConfig(apply_inversion=False)),
        build_signature(dob="1990-07-14"),
        build_signature(name="Jade"),
    ):
        assert _with_hypothesis(base, signature) is base


def test_expression_hypothesis_requires_the_actual_cue_and_reaction_roles():
    base = _base_snapshot()
    with pytest.raises(ValueError, match="actual occurrences"):
        _with_hypothesis(base, cue_id="person:other")
    with pytest.raises(ValueError, match="seek_information ReactionPattern"):
        _with_hypothesis(base, reaction_id=OTHER_CUE)


def test_enabled_expression_hypothesis_increases_information_seeking_for_actual_cue():
    base = _base_snapshot()
    enriched = _with_hypothesis(base)
    baseline = _react(base, _event(), include_hypothesized=True)
    disabled = _react(enriched, _event(), include_hypothesized=False)
    enabled = _react(enriched, _event(), include_hypothesized=True)
    assert disabled["active_nodes"] == baseline["active_nodes"]
    assert disabled["reaction_tendencies"] == baseline["reaction_tendencies"]
    assert enabled["reaction_tendencies"][0]["tendency"] == "seek_information"
    assert enabled["reaction_tendencies"][0]["score"] > baseline["reaction_tendencies"][0]["score"]
    hypothesis_edge_ids = {edge.edge_id for edge in enriched.graph.edges if edge.qualifiers.get("hypothesis")}
    assert len(hypothesis_edge_ids) == 2
    assert hypothesis_edge_ids <= {path["edge_id"] for path in enabled["active_paths"]}
    assert hypothesis_edge_ids.isdisjoint(path["edge_id"] for path in disabled["active_paths"])


def test_expression_hypothesis_cannot_be_activated_without_a_matching_actual_event():
    enriched = _with_hypothesis(_base_snapshot())
    hypothesis_id = next(node.node_id for node in enriched.graph.nodes if node.origin == "hypothesized_innate")
    for stimulus in (
        "demande ambiguë",
        _event(status="negated"),
        _event(status="anticipated"),
        _event(status="remembered"),
        _event(OTHER_CUE),
        {"concepts": [{"node_id": hypothesis_id}]},
        {"context": {"entry_node_ids": [hypothesis_id, CUE]}},
    ):
        state = _react(enriched, stimulus, include_hypothesized=True)
        assert state["reaction_tendencies"] == [], stimulus
        assert all(node["node_id"] != hypothesis_id for node in state["active_nodes"]), stimulus
