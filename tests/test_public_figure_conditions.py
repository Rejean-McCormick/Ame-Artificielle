import json

import pytest

from examples.public_figures_meeting import TEMPLATES, load_example
from src.engine import ArtificialSoulEngine
from src.public_figures import load_public_figure


def _with_conditions(tmp_path, when):
    data = json.loads((TEMPLATES / "obama.json").read_text(encoding="utf-8"))
    data["mechanisms"][0]["when"] = when
    path = tmp_path / "conditional-obama.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return load_public_figure(path)


def _tendencies(scene):
    return [item["tendency"] for item in scene.latest.reaction["reaction_state"]["reaction_tendencies"]]


def test_editorial_conditions_match_observations_of_the_same_occurrence(tmp_path):
    template = _with_conditions(tmp_path, {"phase": "review", "field_confirmed": True})
    engine = ArtificialSoulEngine()
    initial = engine.start_scene(snapshot=template.snapshot)
    arguments = {"occurrence_id": "timeline", "agenda": "syria", "interlocutor_id": "person:vladimir-putin"}

    missing, claims = template.advance_discussion(engine, initial, **arguments)
    assert claims
    assert _tendencies(missing) == []

    numeric, _ = template.advance_discussion(
        engine, missing, observations={"phase": "review", "field_confirmed": 1}, **arguments,
    )
    assert _tendencies(numeric) == []

    matched, _ = template.advance_discussion(engine, numeric, observations={"field_confirmed": True}, **arguments)
    held, _ = template.advance_discussion(engine, matched, observations={}, **arguments)
    assert _tendencies(matched) == _tendencies(held) == ["propose_political_transition"]
    assert held.events[0]["features"]["fact:phase"] == "review"

    retracted, _ = template.advance_discussion(engine, held, observations={"field_confirmed": False}, **arguments)
    unresolved, _ = template.advance_discussion(engine, retracted, observations={"field_confirmed": None}, **arguments)
    assert _tendencies(retracted) == _tendencies(unresolved) == []
    assert retracted.latest.event_changes[0]["features"]["fact:field_confirmed"] == {"before": True, "after": False}
    assert unresolved.events[0]["features"]["fact:field_confirmed"] is None
    assert held.events[0]["features"]["fact:field_confirmed"] is True


def test_observations_cannot_override_system_fields_or_unlock_an_unheard_move():
    engine = ArtificialSoulEngine()
    template = load_example("obama")
    scene = engine.start_scene(snapshot=template.snapshot)
    arguments = {"occurrence_id": "discussion", "interlocutor_id": "person:vladimir-putin"}
    observations = {
        "agenda": "syria",
        "interlocutor_move": "include_syrian_authorities",
        "available:obama_inclusive_transition": True,
    }

    turn, claims = template.advance_discussion(engine, scene, agenda="deescalation", observations=observations, **arguments)
    features = turn.events[0]["features"]

    assert claims
    assert features["agenda"] == "deescalation"
    assert features["interlocutor_move"] is None
    assert features["available:obama_inclusive_transition"] is False
    assert {name: value for name, value in features.items() if name.startswith("fact:")} == {
        f"fact:{name}": value for name, value in observations.items()
    }
    assert _tendencies(turn) == []

    replied, _ = template.advance_discussion(
        engine, turn, agenda="deescalation", interlocutor_move="include_syrian_authorities", **arguments,
    )
    assert _tendencies(replied) == ["explore_diplomatic_cooperation"]


@pytest.mark.parametrize("invalid", [{}, None, ["phase"], {"phase": ["review"]}])
def test_invalid_editorial_conditions_are_rejected(tmp_path, invalid):
    with pytest.raises(ValueError, match="mechanism obama_frame_transition when"):
        _with_conditions(tmp_path, invalid)


@pytest.mark.parametrize("invalid", [{"phase": {"name": "review"}}, {"value": float("nan")}, {1: "review"}])
def test_invalid_runtime_observations_are_rejected(invalid):
    engine = ArtificialSoulEngine()
    template = load_example("obama")
    scene = engine.start_scene(snapshot=template.snapshot)

    with pytest.raises(ValueError, match="observations must map"):
        template.advance_discussion(
            engine, scene, occurrence_id="discussion", agenda="syria", interlocutor_id="person:vladimir-putin",
            observations=invalid,
        )

    assert scene.latest is None
