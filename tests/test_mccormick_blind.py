import pytest

from examples.john_doe_snapshots import AMBIGUOUS_MEETING, meeting_stimulus
from experiments.mccormick_blind import predict
from src.soul_graph import content_id


def _packet():
    return {
        "dataset_version": "test-v1",
        "scenarios": {"ambiguous": meeting_stimulus(AMBIGUOUS_MEETING)},
        "profiles": {
            "profile-a": {"ambiguous": 0.33},
            "profile-b": {"ambiguous": 0.16},
            "profile-c": {"ambiguous": 0.33},
        },
        "trials": [
            {
                "trial_id": f"trial-{digit}",
                "digit": digit,
                "candidate_ids": ["profile-c", "profile-a", "profile-b"],
            }
            for digit in (3, 7, 4)
        ],
    }


def test_predict_uses_digit_specific_arms_and_preserves_ties():
    packet = _packet()
    result = predict(packet)
    off = [["profile-b"], ["profile-a", "profile-c"]]
    on = [["profile-a", "profile-c"], ["profile-b"]]

    assert result["dataset_version"] == packet["dataset_version"]
    assert result["digit_source"] == "expression"
    assert result["input_digest"] == content_id("mccormick-input", packet)
    assert result["graph_id"].startswith("soul:snapshot:sha256:")
    assert result["mode_scores"]["on"]["ambiguous"] > result["mode_scores"]["off"]["ambiguous"]
    assert result["trials"] == [
        {"trial_id": "trial-3", "rankings": {"none": off, "standard": off, "inverted": on}},
        {"trial_id": "trial-7", "rankings": {"none": off, "standard": on, "inverted": off}},
        {"trial_id": "trial-4", "rankings": {"none": off, "standard": off, "inverted": off}},
    ]


def test_life_path_uses_the_same_graph_and_arm_rules():
    packet = _packet()
    expression_result = predict(packet)
    packet["digit_source"] = "life_path"

    life_path_result = predict(packet)

    assert life_path_result["digit_source"] == "life_path"
    assert life_path_result["graph_id"] == expression_result["graph_id"]
    assert life_path_result["trials"] == expression_result["trials"]
    assert life_path_result["input_digest"] != expression_result["input_digest"]


def test_predict_rejects_truth_labels_and_unequal_candidate_counts():
    packet = _packet()
    packet["trials"][0]["true_profile_id"] = "profile-a"

    with pytest.raises(ValueError, match="requires exactly"):
        predict(packet)

    packet["trials"][0].pop("true_profile_id")
    packet["trials"][0]["candidate_ids"].pop()
    with pytest.raises(ValueError, match="same number of candidates"):
        predict(packet)


@pytest.mark.parametrize("value", [True, -0.01, 1.01, float("nan"), float("inf")])
def test_predict_rejects_invalid_observed_fractions(value):
    packet = _packet()
    packet["profiles"]["profile-a"]["ambiguous"] = value

    with pytest.raises(ValueError, match="observed fractions"):
        predict(packet)
