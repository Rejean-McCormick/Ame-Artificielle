import pytest

from src.inner_state import AFFECT_DIMENSIONS, describe_inner_state, focus_gains, normalize_inner_profile, resolve_focus
from src.models import ActivationRecord, SoulGraph, SoulNode


def test_profile_normalizes_level_keys_and_keeps_the_original_independent():
    profile = {"home_level": 9, "levels": {9: {"baseline_activation": 1, "affect": {"valence": -1}}, "2": {"awareness": 0.6}}}

    normalized = normalize_inner_profile(profile)
    profile["levels"][9]["affect"]["valence"] = 1.0

    assert normalized == {"home_level": 9, "levels": {
        "9": {"baseline_activation": 1.0, "affect": {"valence": -1.0}}, "2": {"awareness": 0.6},
    }}
    assert normalize_inner_profile({}) == {}


@pytest.mark.parametrize("profile", [
    None,
    {"other": 5},
    {"home_level": None},
    {"home_level": True},
    {"home_level": 0},
    {"levels": []},
    {"levels": {1: {}, "1": {}}},
    {"levels": {"01": {}}},
    {"levels": {True: {}}},
    {"levels": {10: {}}},
    {"levels": {3: {"activation": 1.0}}},
    {"levels": {3: {"baseline_activation": False}}},
    {"levels": {3: {"baseline_activation": -0.1}}},
    {"levels": {3: {"awareness": float("nan")}}},
    {"levels": {3: {"affect": {"anger_activation": float("inf")}}}},
    {"levels": {3: {"affect": {"arousal": -1.01}}}},
    {"levels": {3: {"affect": {"arousal": True}}}},
    {"levels": {3: {"affect": {"unknown": 1.0}}}},
])
def test_invalid_explicit_profiles_are_rejected(profile):
    with pytest.raises(ValueError):
        normalize_inner_profile(profile)


def test_focus_is_a_separate_turn_value_with_a_home_fallback():
    profile = {"home_level": 9}
    assert resolve_focus(profile, {"focus_level": 5}) == 5
    assert resolve_focus(profile, {"focus_level": None}) == 9
    assert resolve_focus(profile, {}) == 9
    assert resolve_focus({}, {}) is None
    assert profile == {"home_level": 9}


@pytest.mark.parametrize("invalid", [True, "5", 5.0, 0, 10])
def test_focus_rejects_noninteger_and_out_of_range_levels(invalid):
    with pytest.raises(ValueError, match="focus_level"):
        resolve_focus({"home_level": 9}, {"focus_level": invalid})


def _node(node_id, node_type, layers, **properties):
    return SoulNode(node_id, node_type, properties={"processing_layers": layers, **properties})


def test_focused_gains_apply_to_each_matching_cognitive_node_once():
    graph = SoulGraph((
        _node("interpretation", "InterpretationPattern", [3, 5, 5]),
        _node("belief", "Belief", [5]),
        _node("association", "Association", [5]),
        _node("rule", "IntellectualRule", [5]),
        _node("emotion", "AffectiveTendency", [5]),
        _node("reaction", "ReactionPattern", [5]),
        _node("context", "Context", [5]),
        _node("other", "Belief", [1, "5", False]),
        _node("unsupported", "Belief", 5),
    ))

    assert focus_gains(graph, 5) == dict.fromkeys(("interpretation", "belief", "association", "rule"), 1.35)
    assert focus_gains(graph, 3) == {"interpretation": 1.35}
    assert focus_gains(graph, None) == {}


def test_all_local_levels_are_visible_and_share_tagged_evidence_by_activation():
    graph = SoulGraph((
        _node("evaluation", "InterpretationPattern", (2, 5, 5, 10, "3"), affect={"valence": 0.5}),
        _node("threat", "AffectiveTendency", [9], affect={"valence": -0.7}),
        _node("unclassified", "Belief", [], affect={"valence": -1}),
    ))
    profile = {"home_level": 9, "levels": {
        2: {"baseline_activation": 0.2, "awareness": 0.60, "affect": {"valence": -1}},
        3: {"awareness": 1, "affect": {"valence": 1}},
        5: {"baseline_activation": 0.1, "affect": {"arousal": 0.8}},
    }}
    active = (ActivationRecord("evaluation", 0.8, 2), ActivationRecord("threat", 0.8, 3), ActivationRecord("unclassified", 1, 1))

    state = describe_inner_state(graph, profile, 5, active, [{"node_id": "evaluation"}])
    levels = {row["level"]: row for row in state["levels"]}

    assert state["home_level"] == 9 and state["focus_level"] == 5
    assert state["conscious_levels"] == [2, 5]
    assert list(levels) == list(range(1, 10))
    assert [levels[level]["region"] for level in levels] == [
        "cerveau", "front", "gorge haute", "poitrine haute", "cœur", "plexus", "ventre", "bassin", "racine",
    ]
    assert levels[2]["activation"] == pytest.approx(0.6)
    assert levels[2]["affect"]["valence"] == pytest.approx(0.0)
    assert levels[5]["activation"] == pytest.approx(0.5)
    assert levels[5]["awareness"] == 1.0
    assert levels[5]["affect"]["valence"] == pytest.approx(0.5)
    assert levels[5]["affect"]["arousal"] == pytest.approx(0.8)
    assert levels[2]["active_nodes"] == levels[5]["active_nodes"] == ["evaluation"]
    assert levels[2]["appraisal_ids"] == levels[5]["appraisal_ids"] == ["evaluation"]
    assert levels[9]["activation"] == pytest.approx(0.8)
    assert levels[9]["awareness"] == 0.25
    assert levels[9]["affect"]["valence"] == pytest.approx(-0.7)
    assert levels[9]["conscious"] is False
    assert levels[3]["activation"] == 0.0
    assert levels[3]["affect"] == dict.fromkeys(AFFECT_DIMENSIONS, 0.0)
    assert levels[3]["conscious"] is False


def test_identical_evidence_can_be_experienced_with_different_local_affect():
    graph = SoulGraph((_node("moment", "AffectiveTendency", [6], affect={"valence": 0.5}),))
    active = (ActivationRecord("moment", 0.75, 0),)

    def describe(valence):
        profile = {"levels": {6: {"baseline_activation": 0.75, "affect": {"valence": valence}}}}
        return describe_inner_state(graph, profile, 6, active, [])["levels"][5]

    unpleasant = describe(-1.0)
    pleasant = describe(1.0)
    assert unpleasant["activation"] == pleasant["activation"] == 1.0
    assert unpleasant["affect"]["valence"] == -0.25
    assert pleasant["affect"]["valence"] == 0.75
    assert unpleasant["active_nodes"] == pleasant["active_nodes"] == ["moment"]
