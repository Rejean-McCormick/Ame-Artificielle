from pathlib import Path

import pytest

from examples.john_doe_snapshots import (
    GROUP_MEETING, REASSURING_MEETING, RISKY_MEETING, john_at_20, john_at_35, meeting_stimulus,
)
from src.engine import ArtificialSoulEngine, EngineConfig
from src.evolution import derive_snapshot
from src.io import load_snapshot


def _reaction(snapshot, stimulus):
    engine = ArtificialSoulEngine(EngineConfig(max_steps=8, include_hypothesized=False))
    return engine.react(snapshot=snapshot, stimulus=stimulus)["reaction_state"]


def test_johns_later_reappraisal_integrates_caution_only_in_the_reassuring_context():
    early, later = john_at_20(), john_at_35()
    reassuring = meeting_stimulus(REASSURING_MEETING)
    risky = meeting_stimulus(RISKY_MEETING)
    assert later.source_snapshot_ref == early.snapshot_id

    first = _reaction(early, reassuring)
    assert first["reaction_tendencies"][0]["tendency"] == "avoid"
    assert first["integrated_response"] is None

    second = _reaction(later, reassuring)
    combined = second["integrated_response"]
    assert combined["tendency"] == "cautious_approach"
    assert combined["primary"] == second["reaction_tendencies"][0]
    assert combined["secondary"] == second["reaction_tendencies"][1]
    assert combined["secondary"]["tendency"] == "avoid"
    assert combined["secondary"]["score"] < first["reaction_tendencies"][0]["score"]
    assert any(
        path["source"] == combined["rule_node_id"]
        and path["operation"] == "reappraisal"
        and path["effective_contribution"] < 0
        for path in second["active_paths"]
    )

    for snapshot in (early, later):
        danger = _reaction(snapshot, risky)
        assert danger["reaction_tendencies"][0]["tendency"] == "avoid"
        assert danger["integrated_response"] is None


def test_the_same_facts_have_different_appraisals_at_two_ages():
    stimulus = meeting_stimulus(REASSURING_MEETING)
    younger = _reaction(john_at_20(), stimulus)
    older = _reaction(john_at_35(), stimulus)
    observed = stimulus["events"]
    assert observed[0]["node_id"] == GROUP_MEETING
    assert younger["trace"]["reported_events"] == older["trace"]["reported_events"] == observed
    assert older["trace"]["reported_events"][0]["features"] == {
        "threatening_gesture": False,
        "witnesses_present": True,
    }

    early_appraisals = {item["node_id"]: item for item in younger["appraisals"]}
    later_appraisals = {item["node_id"]: item for item in older["appraisals"]}
    threat = "interpretation:immediate-threat"
    manageable = later_appraisals["interpretation:manageable-contact"]
    assert GROUP_MEETING in early_appraisals[threat]["source_ids"]
    assert manageable["source_ids"] == ["context:witnesses-without-gesture"]
    assert early_appraisals[threat]["dimensions"]["threat"]["weighted_value"] > (
        later_appraisals[threat]["dimensions"]["threat"]["weighted_value"]
    )
    assert 0 < manageable["dimensions"]["coping_potential"]["weighted_value"] < 0.8


def test_removing_the_memory_removes_reappraisal_from_the_same_situation():
    later = john_at_35()
    without_memory = derive_snapshot(
        later,
        valid_during={"age": 35},
        remove_node_ids=("memory:bob-friendship",),
    )
    stimulus = meeting_stimulus(REASSURING_MEETING)
    initial = _reaction(john_at_20(), stimulus)
    ablated = _reaction(without_memory, stimulus)
    assert ablated["reaction_tendencies"] == initial["reaction_tendencies"]
    assert ablated["integrated_response"] is None
    assert all(path["operation"] != "reappraisal" for path in ablated["active_paths"])


def test_negated_meeting_leaves_an_association_without_a_situational_reaction():
    result = _reaction(john_at_35(), meeting_stimulus(REASSURING_MEETING, "negated"))
    assert [item["node_id"] for item in result["interpretations"]] == ["association:group-x-threat"]
    assert result["reaction_tendencies"] == []
    assert result["appraisals"] == []


def test_signature_uses_reaction_scores_for_the_same_snapshot():
    engine = ArtificialSoulEngine(EngineConfig(include_hypothesized=False))
    snapshot = john_at_35()
    before = snapshot.to_dict()
    situations = {
        "without_gesture": meeting_stimulus(REASSURING_MEETING),
        "with_gesture": meeting_stimulus(RISKY_MEETING),
    }

    signature = engine.behavioral_signature(snapshot=snapshot, situations=situations)

    assert signature["snapshot_id"] == snapshot.snapshot_id
    assert signature["scenario_count"] == 2
    assert signature["dominant_counts"] == {"approach": 1, "avoid": 1}
    moderate, strong = (case["tendency_scores"]["avoid"] for case in signature["scenarios"])
    assert signature["tendencies"]["avoid"]["mean"] == pytest.approx((moderate + strong) / 2)
    assert signature["tendencies"]["avoid"]["stddev"] == pytest.approx((strong - moderate) / 2)
    assert signature["scenarios"][0]["integrated_tendency"] == "cautious_approach"
    assert signature["scenarios"][1]["tendency_scores"]["approach"] == 0
    assert snapshot.to_dict() == before


def test_example_snapshot_files_match_the_python_demo():
    fixture_dir = Path(__file__).resolve().parents[1] / "examples" / "data"
    for snapshot in (john_at_20(), john_at_35()):
        age = snapshot.valid_during["age"]
        loaded = load_snapshot(fixture_dir / f"john-doe-age-{age}.snapshot.json")
        assert loaded.to_dict() == snapshot.to_dict()
