import pytest

from examples.john_doe_focus import (
    APPROACH, AVOID, INVITATION, OCCURRENCE, RELATIONSHIP, THREAT, john_focus_snapshot, run_focus_scene,
)
from src.engine import ArtificialSoulEngine, EngineConfig


@pytest.fixture
def focus_example():
    engine = ArtificialSoulEngine(EngineConfig(include_hypothesized=False))
    snapshot = john_focus_snapshot(engine)
    original = snapshot.to_dict()
    scene = run_focus_scene(engine, snapshot)
    return snapshot, original, scene


def state(turn):
    return turn.reaction["reaction_state"]


def test_focus_moves_persists_and_returns_home_without_editing_the_event_or_snapshot(focus_example):
    snapshot, original, scene = focus_example
    first, shift, hold, reset = scene.turns
    assert scene.snapshot_id == snapshot.snapshot_id
    assert [state(turn)["inner_state"]["home_level"] for turn in scene.turns] == [9, 9, 9, 9]
    assert [state(turn)["inner_state"]["focus_level"] for turn in scene.turns] == [9, 5, 5, 9]
    assert [turn.focus_change for turn in scene.turns] == [
        {"before": None, "after": 9}, {"before": 9, "after": 5}, None, {"before": 5, "after": 9},
    ]
    assert state(shift)["inner_state"] == state(hold)["inner_state"]
    assert state(reset)["inner_state"] == state(first)["inner_state"]
    assert first.event_changes[0]["occurrence_id"] == OCCURRENCE
    assert first.event_changes[0]["added"] is True
    assert all(not turn.event_changes for turn in (shift, hold, reset))
    assert len(scene.events) == 1
    assert scene.events[0]["node_id"] == INVITATION
    assert all(turn.stimulus.events == scene.events for turn in scene.turns)
    assert all(state(turn)["trace"]["reported_events"] == scene.events for turn in scene.turns)
    assert all(turn.reaction["snapshot_unchanged"] for turn in scene.turns)
    assert snapshot.to_dict() == original


def test_shifted_attention_reweights_both_appraisals_and_flips_the_dominant_reaction(focus_example):
    _, _, scene = focus_example
    assert [state(turn)["reaction_tendencies"][0]["tendency"] for turn in scene.turns] == [
        "avoid", "approach", "approach", "avoid",
    ]
    first, shifted = (state(turn) for turn in scene.turns[:2])
    before = {item["node_id"]: item["activation"] for item in first["appraisals"]}
    after = {item["node_id"]: item["activation"] for item in shifted["appraisals"]}
    assert before[THREAT] > after[THREAT] > 0.0
    assert after[RELATIONSHIP] > before[RELATIONSHIP] > 0.0
    for reaction, focused in ((first, THREAT), (shifted, RELATIONSHIP)):
        focused_path = next(
            path for path in reaction["active_paths"] if path["source"] == INVITATION and path["target"] == focused
        )
        assert focused_path["focus_gain"] == pytest.approx(1.35)


def test_nonconscious_appraisal_remains_active_and_supports_a_reaction(focus_example):
    _, _, scene = focus_example
    for turn, focus, visible, hidden, hidden_target in (
        (scene.turns[0], 9, THREAT, RELATIONSHIP, APPROACH),
        (scene.turns[1], 5, RELATIONSHIP, THREAT, AVOID),
    ):
        reaction = state(turn)
        inner = reaction["inner_state"]
        levels = {level["level"]: level for level in inner["levels"]}
        assert list(levels) == list(range(1, 10))
        hidden_level = 5 if focus == 9 else 9
        assert focus in inner["conscious_levels"]
        assert hidden_level not in inner["conscious_levels"]
        assert levels[focus]["conscious"]
        assert not levels[hidden_level]["conscious"]
        assert visible in levels[focus]["appraisal_ids"]
        assert hidden in levels[hidden_level]["appraisal_ids"]
        assert hidden in levels[hidden_level]["active_nodes"]
        assert levels[hidden_level]["activation"] > 0.0
        assert levels[5]["affect"]["valence"] > 0.0 > levels[9]["affect"]["valence"]
        assert any(
            path["source"] == hidden and path["target"] == hidden_target and path["effective_contribution"] > 0.0
            for path in reaction["active_paths"]
        )
