import pytest

from examples.john_doe_snapshots import GROUP_MEETING, john_at_20, john_at_35
from src.engine import ArtificialSoulEngine
from src.models import SoulSnapshot


def test_scene_keeps_the_retracted_report_and_the_reason_for_the_changed_appraisal():
    engine = ArtificialSoulEngine()
    snapshot = john_at_35()
    beginning = engine.advance_scene(
        snapshot=snapshot,
        scene=engine.start_scene(snapshot=snapshot),
        stimulus={"events": [{
            "occurrence_id": "meeting-1",
            "node_id": GROUP_MEETING,
            "status": "actual",
            "features": {"threatening_gesture": True},
        }]},
        render=False,
    )
    first = beginning.latest
    first_entry = next(
        entry for entry in first.reaction["trace"]["entries"] if entry["node_id"] == GROUP_MEETING
    )
    assert first_entry["events"][0]["occurrence_id"] == "meeting-1"
    assert first.reaction["reaction_state"]["appraisals"]

    revised = engine.advance_scene(
        snapshot=snapshot,
        scene=beginning,
        stimulus={"events": [{"occurrence_id": "meeting-1", "status": "negated"}]},
        render=False,
    )
    latest = revised.latest
    assert latest.event_changes[0]["fields"]["status"] == {"before": "actual", "after": "negated"}
    assert latest.appraisal_changes[0]["status"] == "disappeared"
    assert latest.reaction["reaction_state"]["appraisals"] == ()
    assert revised.events[0]["features"]["threatening_gesture"] is True
    assert first.stimulus.events[0]["status"] == "actual"
    assert beginning.events[0]["status"] == "actual"
    assert revised.events[0]["status"] == "negated"
    assert latest.reaction["snapshot_unchanged"]


def test_scene_is_bound_to_its_snapshot():
    engine = ArtificialSoulEngine()
    early = john_at_20()
    scene = engine.start_scene(snapshot=early)

    with pytest.raises(ValueError, match="original snapshot"):
        engine.advance_scene(snapshot=john_at_35(), scene=scene, stimulus={})

    assert scene.latest is None


def test_declared_home_level_and_affect_are_part_of_snapshot_identity():
    engine = ArtificialSoulEngine()
    profile = {
        "home_level": 9,
        "levels": {"5": {"baseline_activation": 0.2, "affect": {"valence": 0.4}}},
    }
    rooted = engine.build_snapshot(person_id="person:demo", nodes=[], edges=[], inner_profile=profile)
    connected = engine.build_snapshot(
        person_id="person:demo", nodes=[], edges=[], inner_profile={**profile, "home_level": 5},
    )
    assert rooted.snapshot_id != connected.snapshot_id

    restored = SoulSnapshot.from_dict(rooted.to_dict())
    inner = engine.react(snapshot=restored, stimulus={})["reaction_state"]["inner_state"]
    assert restored.snapshot_id == rooted.snapshot_id
    assert inner["home_level"] == inner["focus_level"] == 9
    assert len(inner["levels"]) == 9
    fifth_level = next(level for level in inner["levels"] if level["level"] == 5)
    assert fifth_level["activation"] == 0.2
    assert fifth_level["affect"]["valence"] == pytest.approx(0.4)
    assert fifth_level["conscious"] is False


def test_invalid_focus_leaves_the_scene_at_its_prior_turn():
    engine = ArtificialSoulEngine()
    snapshot = john_at_35()
    scene = engine.start_scene(snapshot=snapshot)

    for focus in (True, 0, 10, "5"):
        with pytest.raises(ValueError, match="focus_level"):
            engine.advance_scene(snapshot=snapshot, scene=scene, stimulus={"context": {"focus_level": focus}})

    assert scene.latest is None
    assert scene.events == ()
