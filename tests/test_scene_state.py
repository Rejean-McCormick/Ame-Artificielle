import json

import pytest

from src.models import Stimulus
from src.scene import SceneState


SNAPSHOT = "snapshot:person:35"
OCCURRENCE = "meeting:1"


def _reaction(*appraisals):
    return {
        "snapshot_id": SNAPSHOT,
        "text": "reaction",
        "reaction_state": {
            "snapshot_id": SNAPSHOT,
            "appraisals": [{"node_id": node_id, "activation": activation} for node_id, activation in appraisals],
        },
    }


def _advance(scene, stimulus, reaction=None):
    effective, changes = scene.prepare_turn(stimulus)
    return scene.with_turn(effective, _reaction() if reaction is None else reaction, changes)


def _initial_scene():
    return _advance(SceneState(SNAPSHOT), Stimulus(
        text="first observation",
        concepts=({"node_id": "concept:group"},),
        actors=({"node_id": "person:other"},),
        context={"entry_node_ids": ["context:turn-1"]},
        events=(
            {
                "occurrence_id": OCCURRENCE,
                "id": "event:meeting",
                "status": "actual",
                "actor_id": "person:other",
                "features": {"concrete_risk": True, "location": "street"},
            },
            {"occurrence_id": "call:1", "node_id": "event:call", "status": "remembered"},
            {"node_id": "event:legacy", "status": "actual"},
        ),
    ))


def test_patch_carries_explicit_occurrences_and_builds_independent_branches():
    original = _initial_scene()
    before = original.to_dict()
    safe = _advance(original, Stimulus(text="new evidence", events=({
        "occurrence_id": OCCURRENCE,
        "features": {"concrete_risk": False, "companion": None},
    },)))
    risky = _advance(original, Stimulus(events=({
        "occurrence_id": OCCURRENCE,
        "features": {"concrete_risk": True, "severity": 2},
    },)))

    assert safe.latest.number == risky.latest.number == 2
    assert [event["occurrence_id"] for event in safe.events] == [OCCURRENCE, "call:1"]
    assert safe.events[0] == {
        "occurrence_id": OCCURRENCE,
        "node_id": "event:meeting",
        "status": "actual",
        "actor_id": "person:other",
        "features": {"concrete_risk": False, "location": "street", "companion": None},
    }
    assert safe.latest.event_changes == ({
        "occurrence_id": OCCURRENCE,
        "node_id": "event:meeting",
        "added": False,
        "fields": {},
        "features": {"concrete_risk": {"before": True, "after": False}, "companion": {"after": None}},
    },)
    assert original.latest.event_changes[0]["added"] is True
    assert original.latest.event_changes[0]["fields"]["status"] == {"after": "actual"}
    assert safe.latest.stimulus.text == "new evidence"
    assert not safe.latest.stimulus.context
    assert safe.latest.stimulus.concepts == safe.latest.stimulus.actors == ()
    assert len(original.latest.stimulus.events) == 3
    assert len(safe.latest.stimulus.events) == 2
    assert original.to_dict() == before
    assert risky.events[0]["features"] == {"concrete_risk": True, "location": "street", "severity": 2}


def test_updates_to_fields_and_observations_preserve_false_null_and_numeric_zero():
    original = _initial_scene()
    second = _advance(original, Stimulus(events=({
        "occurrence_id": OCCURRENCE,
        "node_id": "event:meeting",
        "status": "remembered",
        "actor_id": None,
        "features": {"concrete_risk": 0, "location": None},
    },)))
    assert second.latest.event_changes[0]["fields"] == {
        "status": {"before": "actual", "after": "remembered"},
        "actor_id": {"before": "person:other", "after": None},
    }
    third = _advance(second, Stimulus(events=({
        "occurrence_id": OCCURRENCE,
        "features": {"concrete_risk": False, "location": None},
    },)))

    changes = third.latest.event_changes[0]["features"]
    assert type(changes["concrete_risk"]["before"]) is int
    assert changes["concrete_risk"]["after"] is False
    assert "location" not in changes
    assert _advance(third, Stimulus(events=({"occurrence_id": OCCURRENCE},))).latest.event_changes == ()


@pytest.mark.parametrize("reports, message", [
    (({"occurrence_id": OCCURRENCE}, {"occurrence_id": OCCURRENCE}), "duplicate occurrence_id"),
    (({"occurrence_id": "new"},), "requires node_id"),
    (({"occurrence_id": None, "node_id": "event:meeting"},), "occurrence_id must"),
    (({"occurrence_id": "new", "node_id": "  "},), "node_id must"),
    (({"occurrence_id": OCCURRENCE, "node_id": "event:different"},), "node_id cannot change"),
    (({"occurrence_id": OCCURRENCE, "node_id": "event:meeting", "id": "event:different"},), "conflicting event IDs"),
])
def test_invalid_event_report_batches_preserve_the_prior_scene(reports, message):
    original = _initial_scene()
    before = original.to_dict()
    valid_report = {"occurrence_id": "call:1", "features": {"brief": True}}

    with pytest.raises(ValueError, match=message):
        original.prepare_turn(Stimulus(events=(valid_report, *reports)))

    assert original.to_dict() == before


def test_appraisal_history_and_reaction_provenance_are_frozen_and_serializable():
    prior_reaction = _reaction(("demeanor", 0.4), ("threat", 0.0))
    prior = _advance(_initial_scene(), Stimulus(), prior_reaction)
    current_reaction = _reaction(("demeanor", 0.3), ("welcome", 0.8))
    current = _advance(prior, Stimulus(), current_reaction)

    assert current.latest.appraisal_changes == (
        {"node_id": "demeanor", "status": "changed", "before": 0.4, "after": 0.3},
        {"node_id": "threat", "status": "disappeared", "before": 0.0, "after": None},
        {"node_id": "welcome", "status": "appeared", "before": None, "after": 0.8},
    )
    prior_reaction["reaction_state"]["appraisals"][0]["activation"] = 1
    assert prior.latest.reaction["reaction_state"]["appraisals"][0]["activation"] == 0.4
    with pytest.raises(TypeError):
        current.latest.reaction["reaction_state"]["appraisals"][0]["activation"] = 1
    assert json.loads(json.dumps(current.to_dict())) == current.to_dict()


def test_scene_rejects_a_reaction_for_a_different_snapshot():
    original = _initial_scene()
    before = original.to_dict()
    reaction = _reaction()
    reaction["reaction_state"]["snapshot_id"] = "snapshot:other"
    effective, changes = original.prepare_turn(Stimulus())

    with pytest.raises(ValueError, match="reaction snapshot_id does not match"):
        original.with_turn(effective, reaction, changes)

    assert original.to_dict() == before
