import pytest

from src.engine import ArtificialSoulEngine
from src.models import SoulEdge, SoulNode, SoulSnapshot
from src.soul_graph import make_edge_id


def _snapshot(engine, *, primary_weight=1.0, secondary_weight=0.5, **kwargs):
    cue = SoulNode("concept:choice", "Concept")
    reactions = (
        SoulNode("reaction:inspect", "ReactionPattern", properties={
            "tendency": "inspect", "weight": primary_weight,
        }),
        SoulNode("reaction:step_back", "ReactionPattern", properties={
            "tendency": "step_back", "weight": secondary_weight,
        }),
    )
    edges = [
        SoulEdge(make_edge_id(cue.node_id, "activates", node.node_id), cue.node_id, "activates", node.node_id)
        for node in reactions
    ]
    return engine.build_snapshot(person_id="person:timing", nodes=[cue, *reactions], edges=edges, **kwargs)


def _react(engine, snapshot, **context):
    return engine.react(
        snapshot=snapshot,
        stimulus={"concepts": [{"node_id": "concept:choice"}], "context": context},
        render=False,
    )["reaction_state"]


def test_delay_rises_smoothly_as_live_alternatives_approach_a_tie():
    engine = ArtificialSoulEngine()
    weights = (0.0, 0.25, 0.9, 0.9999, 1.0)
    states = [_react(engine, _snapshot(engine, secondary_weight=weight)) for weight in weights]
    timings = [state["response_timing"] for state in states]
    delays = [timing["delay_seconds"] for timing in timings]

    assert [timing["competition"] for timing in timings] == pytest.approx(weights)
    assert all(earlier < later for earlier, later in zip(delays, delays[1:]))
    assert delays[0] == pytest.approx(timings[0]["base_delay_seconds"])
    assert delays[-2] == pytest.approx(delays[-1], abs=0.0001)
    tied = states[-1]["reaction_tendencies"]
    assert {item["tendency"] for item in tied} == {"inspect", "step_back"}
    assert tied[0]["score"] == tied[1]["score"]
    assert states[-1]["integrated_response"] is None


def test_profiles_change_the_base_pace_and_sensitivity_without_reordering_tendencies():
    engine = ArtificialSoulEngine()
    quick = _snapshot(engine, response_profile={"deliberation": 0, "competition_sensitivity": 1})
    deliberate = _snapshot(engine, response_profile={"deliberation": 1, "competition_sensitivity": 1})
    indifferent = _snapshot(engine, response_profile={"deliberation": 1, "competition_sensitivity": 0})
    states = [_react(engine, snapshot) for snapshot in (quick, deliberate, indifferent)]
    timings = [state["response_timing"] for state in states]

    assert states[0]["reaction_tendencies"] == states[1]["reaction_tendencies"] == states[2]["reaction_tendencies"]
    assert [timing["base_delay_seconds"] for timing in timings] == pytest.approx([0.4, 1.6, 1.6])
    assert [timing["competition_sensitivity"] for timing in timings] == [1.0, 1.0, 0.0]
    assert [timing["delay_seconds"] for timing in timings] == pytest.approx([0.6, 2.4, 1.6])


def test_context_complexity_slows_and_urgency_shortens_the_response():
    engine = ArtificialSoulEngine()
    snapshot = _snapshot(engine)
    baseline = _react(engine, snapshot)
    complex_scene = _react(engine, snapshot, response_context={"complexity": 0.4})
    urgent_scene = _react(engine, snapshot, response_context={"urgency": 0.6})
    combined = _react(engine, snapshot, response_context={"urgency": 0.6, "complexity": 0.4})
    base_delay = baseline["response_timing"]["delay_seconds"]

    for state in (complex_scene, urgent_scene, combined):
        assert state["reaction_tendencies"] == baseline["reaction_tendencies"]
    assert complex_scene["response_timing"]["delay_seconds"] == pytest.approx(base_delay * 1.4)
    assert urgent_scene["response_timing"]["delay_seconds"] == pytest.approx(base_delay * 0.7)
    assert combined["response_timing"]["delay_seconds"] == pytest.approx(base_delay * 0.98)
    assert combined["response_timing"]["complexity"] == 0.4
    assert combined["response_timing"]["urgency"] == 0.6


def test_no_delay_is_produced_without_a_positive_tendency():
    engine = ArtificialSoulEngine()
    snapshot = _snapshot(engine)
    inactive = engine.react(snapshot=snapshot, stimulus={})["reaction_state"]
    zero_weight = _react(engine, _snapshot(engine, primary_weight=0.0, secondary_weight=0.0))

    assert inactive["reaction_tendencies"] == []
    assert inactive["response_timing"] is None
    assert zero_weight["response_timing"] is None


def test_legacy_snapshot_uses_default_response_timing_after_loading():
    engine = ArtificialSoulEngine()
    legacy_data = _snapshot(engine).to_dict()
    legacy_data["graph"]["metadata"].pop("response_profile", None)
    legacy_data["metadata"].pop("response_profile", None)
    restored = SoulSnapshot.from_dict(legacy_data)
    result = _react(engine, restored)

    assert result["response_timing"] == pytest.approx({
        "delay_seconds": 1.375,
        "base_delay_seconds": 1.0,
        "competition": 0.5,
        "competition_sensitivity": 0.75,
        "urgency": 0.0,
        "complexity": 0.0,
    })
    assert restored.to_dict() == legacy_data


@pytest.mark.parametrize("profile", [[], {"deliberation": True}, {"competition_sensitivity": float("nan")}])
def test_invalid_response_profile_is_rejected(profile):
    with pytest.raises(ValueError):
        _snapshot(ArtificialSoulEngine(), response_profile=profile)


@pytest.mark.parametrize("context", [[], {"complexity": "0.5"}, {"urgency": -0.1}, {"urgency": 1.1}])
def test_invalid_response_context_is_rejected(context):
    engine = ArtificialSoulEngine()
    with pytest.raises(ValueError):
        _react(engine, _snapshot(engine), response_context=context)
