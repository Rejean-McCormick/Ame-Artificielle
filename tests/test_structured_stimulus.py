from types import MappingProxyType

import pytest

from src.activation import ActivationConfig, anchor_stimulus
from src.models import SoulGraph, SoulNode, Stimulus


@pytest.mark.parametrize("status", [None, "anticipated", "remembered", "negated"])
def test_event_status_cannot_be_bypassed_by_text_or_unqualified_ids(status):
    event = SoulNode("event:arrival", "Event", "arrival", properties={"event_statuses": ["actual"]})
    concept = SoulNode("concept:arrival", "Concept", "arrival")
    reference = {"node_id": event.node_id}
    occurrence = reference if status is None else {**reference, "status": status}
    stimulus = Stimulus(
        text="arrival",
        concepts=(reference,),
        actors=(reference,),
        events=(occurrence,),
        context={"entry_node_ids": [event.node_id]},
    )

    entries = anchor_stimulus(SoulGraph((event, concept)), stimulus, ActivationConfig())

    assert [(entry["node_id"], entry["method"]) for entry in entries] == [(concept.node_id, "lexical")]


@pytest.mark.parametrize("status", ["actual", "anticipated", "remembered", "negated"])
def test_structured_event_preserves_matching_status_and_participant_provenance(status):
    event = SoulNode("event:arrival", "Event", "arrival", properties={"event_statuses": status})
    actor = SoulNode("person:a", "Person")
    target = SoulNode("person:b", "Person")
    matched_event = {"status": status, "actor_id": actor.node_id, "target_id": target.node_id}
    other_status = "remembered" if status == "actual" else "actual"
    stimulus = Stimulus.coerce({
        "events": [
            {"id": event.node_id, "status": other_status},
            {"node_id": event.node_id, **matched_event},
        ],
        "context": {"entry_node_ids": [event.node_id]},
    })

    entries = anchor_stimulus(SoulGraph((event, actor, target)), stimulus, ActivationConfig())

    assert entries == [{"node_id": event.node_id, "score": 1.0, "method": "event", "events": [matched_event]}]


def test_hypothesis_ablation_excludes_all_anchor_modes_and_propagation_only_nodes_have_no_seeds():
    hypothesis = SoulNode("hypothesis", "Disposition", "hypothesis", origin="hypothesized_innate")
    inferred = SoulNode("inferred", "InterpretationPattern", "inferred", properties={"propagation_only": True})
    graph = SoulGraph((hypothesis, inferred))
    references = tuple({"node_id": node.node_id} for node in graph.nodes)
    stimulus = Stimulus(
        text="hypothesis inferred",
        concepts=references,
        actors=references,
        events=tuple({**ref, "status": "actual"} for ref in references),
        context={"entry_node_ids": [node.node_id for node in graph.nodes]},
    )

    assert not anchor_stimulus(graph, stimulus, ActivationConfig(include_hypothesized=False))
    included = anchor_stimulus(graph, stimulus, ActivationConfig(include_hypothesized=True))
    assert [entry["node_id"] for entry in included] == [hypothesis.node_id]


def test_legacy_event_reference_remains_an_explicit_anchor_without_a_status_gate():
    node = SoulNode("event:arrival", "Event")
    stimulus = Stimulus(events=({"id": node.node_id},))

    assert anchor_stimulus(SoulGraph((node,)), stimulus, ActivationConfig()) == [
        {"node_id": node.node_id, "score": 1.0, "method": "explicit_id"}
    ]


def test_unknown_structured_event_status_is_rejected():
    with pytest.raises(ValueError, match="unknown stimulus event status"):
        Stimulus.coerce({"events": [{"node_id": "event:arrival", "status": "possible"}]})


def _situation_cue(node_id, features, *, event_id="event:arrival", status="actual"):
    rule = {"event_id": event_id, "status": status, "features": features}
    return SoulNode(node_id, "Context", "situation cue", properties={"situation_cue": rule})


@pytest.mark.parametrize("risk, cue_id", [(True, "context:risky"), (False, "context:reassuring")])
def test_same_event_selects_a_context_from_observed_features(risk, cue_id):
    event = SoulNode("event:arrival", "Event", properties={"event_statuses": ["actual"]})
    risky = _situation_cue("context:risky", {"risk": True})
    reassuring = _situation_cue("context:reassuring", {"risk": False, "speaker": None})
    graph = SoulGraph((event, risky, reassuring))
    observed = {"status": "actual", "features": {"risk": risk, "speaker": None}, "actor_id": "person:a"}
    stimulus = Stimulus(events=({"id": event.node_id, **observed},))

    entries = {entry["node_id"]: entry for entry in anchor_stimulus(graph, stimulus, ActivationConfig())}

    assert set(entries) == {event.node_id, cue_id}
    assert entries[event.node_id]["events"] == [observed]
    assert entries[cue_id] == {
        "node_id": cue_id,
        "score": 1.0,
        "method": "situation_cue",
        "events": [{"node_id": event.node_id, **observed}],
    }


@pytest.mark.parametrize("occurrence", [
    {"status": "actual", "features": {}},
    {"status": "actual", "features": {"risk": 0}},
    {"status": "anticipated", "features": {"risk": False}},
    {"status": "remembered", "features": {"risk": False}},
    {"status": "negated", "features": {"risk": False}},
    {"features": {"risk": False}},
])
def test_cue_requires_matching_status_and_explicit_scalar_values(occurrence):
    event = SoulNode("event:arrival", "Event")
    cue = _situation_cue("context:reassuring", {"risk": False})
    reference = {"node_id": cue.node_id}
    stimulus = Stimulus(
        text="situation cue",
        concepts=(reference,),
        actors=(reference,),
        events=(
            {"node_id": event.node_id, **occurrence},
            {**reference, "status": "actual", "features": {"risk": False}},
        ),
        context={"entry_node_ids": [cue.node_id]},
    )

    entries = anchor_stimulus(SoulGraph((event, cue)), stimulus, ActivationConfig())

    assert [entry["node_id"] for entry in entries] == [event.node_id]


def test_malformed_cue_and_unknown_event_do_not_fall_back_to_lexical_or_ids():
    event = SoulNode("event:arrival", "Event")
    empty = _situation_cue("context:empty", {})
    wrong_type = _situation_cue("context:malformed", {"risk": [False]})
    unavailable_event = _situation_cue("context:unknown", {"risk": False}, event_id="event:unknown")
    cues = (empty, wrong_type, unavailable_event)
    stimulus = Stimulus(
        text="situation cue",
        events=tuple(
            {"node_id": node_id, "status": "actual", "features": {"risk": False}}
            for node_id in (event.node_id, "event:unknown")
        ),
        context={"entry_node_ids": [cue.node_id for cue in cues]},
    )

    entries = anchor_stimulus(SoulGraph((event, *cues)), stimulus, ActivationConfig())

    assert [entry["node_id"] for entry in entries] == [event.node_id]


def test_event_observations_are_immutable_snapshots_of_the_input():
    features = {"safe": True, "visits": 2, "distance": 3.5, "description": "brief", "unknown": None}
    original = dict(features)
    event = MappingProxyType({"node_id": "event:arrival", "status": "actual", "features": MappingProxyType(features)})
    stimulus = Stimulus(events=(event,))

    features["safe"] = False
    assert dict(stimulus.events[0]["features"]) == original
    with pytest.raises(TypeError):
        stimulus.events[0]["features"]["safe"] = False


@pytest.mark.parametrize("features", [None, {"risk": [False]}, {"risk": float("nan")}, {"risk": float("inf")}, {5: False}])
def test_event_features_reject_nonscalar_or_unnamed_observations(features):
    with pytest.raises(ValueError, match="stimulus event features"):
        Stimulus(events=({"node_id": "event:arrival", "status": "actual", "features": features},))
