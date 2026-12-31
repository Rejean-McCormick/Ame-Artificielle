import pytest

from src.activation import run_activation
from src.engine import ArtificialSoulEngine
from src.models import SoulEdge, SoulNode, Stimulus
from src.projections import project_behavioral_signature


def reaction(snapshot_id="snapshot:shared", **scores):
    return {
        "snapshot_id": snapshot_id,
        "reaction_tendencies": [
            {"tendency": name, "score": score}
            for name, score in scores.items()
        ],
    }


def test_signature_summarizes_every_scenario_and_zero_fills_missing_tendencies():
    reactions = {
        "ambiguous": reaction(seek_information=0.75),
        "safe": reaction(approach=0.5, seek_information=0.25),
        "neutral": reaction(),
    }
    signature = project_behavioral_signature(reactions)

    assert signature["snapshot_id"] == "snapshot:shared"
    assert signature["scenario_count"] == 3
    assert signature["scenarios"] == [
        {
            "scenario_id": "ambiguous",
            "tendency_scores": {"approach": 0.0, "seek_information": 0.75},
            "dominant_tendency": "seek_information",
        },
        {
            "scenario_id": "safe",
            "tendency_scores": {"approach": 0.5, "seek_information": 0.25},
            "dominant_tendency": "approach",
        },
        {
            "scenario_id": "neutral",
            "tendency_scores": {"approach": 0.0, "seek_information": 0.0},
            "dominant_tendency": None,
        },
    ]
    summary = signature["tendencies"]["seek_information"]
    assert summary["count"] == 3
    assert summary["present_count"] == 2
    assert summary["mean"] == pytest.approx(1 / 3)
    assert summary["variance"] == pytest.approx(7 / 72)
    assert summary["stddev"] == pytest.approx((7 / 72) ** 0.5)
    assert summary["min"] == 0.0
    assert summary["max"] == 0.75
    assert signature["dominant_counts"] == {"approach": 1, "seek_information": 1}
    assert reactions["neutral"]["reaction_tendencies"] == []


def test_signature_has_no_unique_dominant_tendency_for_ties_or_zero_scores():
    signature = project_behavioral_signature({
        "tie": reaction(approach=0.5, avoid=0.5),
        "zero": reaction(approach=0.0),
    })

    assert [row["dominant_tendency"] for row in signature["scenarios"]] == [None, None]
    assert signature["dominant_counts"] == {"approach": 0, "avoid": 0}
    assert signature["tendencies"]["approach"]["present_count"] == 2


def test_signature_accepts_reaction_state_objects_and_serialized_engine_outputs():
    engine = ArtificialSoulEngine()
    snapshot = engine.build_snapshot(
        person_id="person:demo",
        nodes=(SoulNode("cue", "Concept", "curiosité"), SoulNode("ask", "ReactionPattern", "questionner")),
        edges=(SoulEdge("cue-ask", "cue", "activates", "ask"),),
    )
    stimulus = Stimulus(text="curiosité")
    structured = run_activation(snapshot, stimulus, engine.config.activation_config())
    serialized = engine.react(snapshot=snapshot, stimulus=stimulus)["reaction_state"]
    signature = project_behavioral_signature({"structured": structured, "serialized": serialized})

    assert signature["snapshot_id"] == snapshot.snapshot_id
    assert signature["dominant_counts"] == {"questionner": 2}
    summary = signature["tendencies"]["questionner"]
    assert summary["mean"] == pytest.approx(0.82)
    assert summary["stddev"] == 0.0


def test_signature_allows_scenarios_without_any_tendencies():
    signature = project_behavioral_signature({"neutral": reaction()})

    assert signature["scenario_count"] == 1
    assert signature["scenarios"] == [{
        "scenario_id": "neutral", "tendency_scores": {}, "dominant_tendency": None,
    }]
    assert signature["tendencies"] == {}


def test_signature_requires_nonempty_scenarios_for_the_same_snapshot():
    with pytest.raises(ValueError, match="at least one scenario"):
        project_behavioral_signature({})
    with pytest.raises(ValueError, match="same snapshot ID"):
        project_behavioral_signature({"earlier": reaction("snapshot:1"), "later": reaction("snapshot:2")})
    with pytest.raises(ValueError, match="valid snapshot ID"):
        project_behavioral_signature({"missing": {"reaction_tendencies": []}})


@pytest.mark.parametrize("invalid_score", [float("nan"), -0.1, 1.1, True, "0.5"])
def test_signature_rejects_invalid_scores(invalid_score):
    with pytest.raises(ValueError, match="score from zero to one"):
        project_behavioral_signature({"invalid": reaction(approach=invalid_score)})
