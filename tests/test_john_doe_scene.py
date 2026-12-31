import pytest

from examples.john_doe_scene import (
    BOB_MEMORY, CORROBORATED_CUE, OCCURRENCE, THREAT, VAGUE_CUE, john_scene_snapshot,
    run_scene_branches,
)
from src.engine import ArtificialSoulEngine, EngineConfig
from src.evolution import derive_snapshot


@pytest.fixture
def engine():
    return ArtificialSoulEngine(EngineConfig(max_steps=8, include_hypothesized=False))


def reaction(scene):
    return scene.latest.reaction["reaction_state"]


def tendencies(scene):
    return {item["tendency"]: item["score"] for item in reaction(scene)["reaction_tendencies"]}


def threat(scene):
    appraisal = next(item for item in reaction(scene)["appraisals"] if item["node_id"] == THREAT)
    return appraisal["dimensions"]["threat"]["weighted_value"]


def test_both_updates_start_with_the_same_judgement_and_preserve_the_original_report(engine):
    snapshot = john_scene_snapshot()
    before = snapshot.to_dict()
    initial, corroborated, vague = run_scene_branches(engine, snapshot)

    assert len(initial.turns) == 1
    assert corroborated.turns[:1] == vague.turns[:1] == initial.turns
    assert list(tendencies(initial)) == ["avoid"]
    assert "witness_verified" not in initial.events[0]["features"]
    for branch in (corroborated, vague):
        assert len(branch.turns) == 2
        assert branch.snapshot_id == initial.snapshot_id == snapshot.snapshot_id
        assert len(branch.events) == 1
        assert branch.events[0]["occurrence_id"] == OCCURRENCE
        assert branch.events[0]["status"] == "actual"
        assert branch.events[0]["features"]["hand_raised"] is True
        assert branch.events[0]["features"]["witnesses_present"] is True
        assert "threatening_gesture" not in branch.events[0]["features"]
        assert branch.latest.reaction["snapshot_unchanged"] is True
        change, = branch.latest.event_changes
        assert change["occurrence_id"] == OCCURRENCE
        assert change["added"] is False
        assert not change["fields"]
        assert "hand_raised" not in change["features"]
        assert "witnesses_present" not in change["features"]
    assert corroborated.latest.event_changes[0]["features"]["witness_verified"] == {"after": True}
    assert vague.latest.event_changes[0]["features"]["witness_verified"] == {"after": False}
    assert snapshot.to_dict() == before


def test_verified_witness_evidence_reappraises_threat_and_vague_evidence_prompts_a_question(engine):
    initial, corroborated, vague = run_scene_branches(engine, john_scene_snapshot())

    integrated = reaction(corroborated)["integrated_response"]
    assert integrated["tendency"] == "cautious_approach"
    assert integrated["primary"]["tendency"] == "approach"
    assert integrated["secondary"]["tendency"] == "avoid"
    assert 0 < threat(corroborated) < threat(initial)
    change = next(change for change in corroborated.latest.appraisal_changes if change["node_id"] == THREAT)
    assert change["before"] == pytest.approx(threat(initial))
    assert change["after"] == pytest.approx(threat(corroborated))
    evidence = next(entry for entry in reaction(corroborated)["trace"]["entries"] if entry["node_id"] == CORROBORATED_CUE)
    assert evidence["events"][0]["occurrence_id"] == OCCURRENCE
    assert evidence["events"][0]["features"]["gesture_target"] == "another_person"
    assert any(
        path["source"] == CORROBORATED_CUE and path["target"] == BOB_MEMORY
        for path in reaction(corroborated)["active_paths"]
    )
    assert any(
        path["operation"] == "reappraisal" and path["target"] == THREAT and path["effective_contribution"] < 0
        for path in reaction(corroborated)["active_paths"]
    )

    assert list(tendencies(vague)) == ["seek_information", "avoid"]
    assert reaction(vague)["integrated_response"] is None
    assert threat(vague) == pytest.approx(threat(initial))
    assert VAGUE_CUE in {
        entry["node_id"] for entry in reaction(vague)["trace"]["entries"] if entry["method"] == "situation_cue"
    }
    assert all(path["operation"] != "reappraisal" for path in reaction(vague)["active_paths"])


def test_ablating_bobs_memory_changes_only_the_corroborated_branch(engine):
    full = john_scene_snapshot()
    without_memory = derive_snapshot(full, valid_during=full.valid_during, remove_node_ids=(BOB_MEMORY,))
    before = without_memory.to_dict()
    initial, corroborated, vague = run_scene_branches(engine, full)
    ablated_initial, ablated_corroborated, ablated_vague = run_scene_branches(engine, without_memory)

    assert BOB_MEMORY in full.graph.node_map()
    assert BOB_MEMORY not in without_memory.graph.node_map()
    assert without_memory.source_snapshot_ref == full.snapshot_id
    assert tendencies(initial) == tendencies(ablated_initial)
    assert tendencies(vague) == tendencies(ablated_vague)
    assert threat(vague) == pytest.approx(threat(ablated_vague))
    assert corroborated.events == ablated_corroborated.events
    assert vague.events == ablated_vague.events
    assert tendencies(ablated_corroborated) == tendencies(ablated_initial)
    assert threat(ablated_corroborated) == pytest.approx(threat(ablated_initial))
    assert reaction(ablated_corroborated)["integrated_response"] is None
    assert all(path["operation"] != "reappraisal" for path in reaction(ablated_corroborated)["active_paths"])
    assert without_memory.to_dict() == before
