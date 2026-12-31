"""Rank anonymous candidate profiles using three arms of one fictional graph model."""

from argparse import ArgumentParser
from collections.abc import Mapping
from itertools import groupby
import json
from math import fsum
from pathlib import Path

from examples.john_doe_snapshots import AMBIGUOUS_MEETING, SEEK_INFORMATION, john_at_35
from src.engine import ArtificialSoulEngine, EngineConfig
from src.hypotheses import apply_numerology_hypothesis
from src.models import Stimulus, thaw
from src.soul_graph import content_id


_PACKET_FIELDS = {"dataset_version", "scenarios", "profiles", "trials"}


def _named_mapping(value, name: str) -> Mapping:
    if not isinstance(value, Mapping) or not value or any(not isinstance(key, str) or not key for key in value):
        raise ValueError(f"{name} must be a nonempty mapping with string IDs")
    return value


def _validate_trials(trials, profiles: Mapping) -> None:
    if not isinstance(trials, list) or not trials:
        raise ValueError("trials must be a nonempty list")
    trial_ids = set()
    candidate_count = None
    for trial in trials:
        if not isinstance(trial, Mapping) or set(trial) != {"trial_id", "digit", "candidate_ids"}:
            raise ValueError("each blind trial requires exactly trial_id, digit and candidate_ids")
        trial_id = trial["trial_id"]
        if not isinstance(trial_id, str) or not trial_id or trial_id in trial_ids:
            raise ValueError("trial IDs must be unique nonempty strings")
        trial_ids.add(trial_id)
        if type(trial["digit"]) is not int:
            raise ValueError(f"trial {trial_id}: digit must be an integer")
        candidates = trial["candidate_ids"]
        if not isinstance(candidates, list) or len(candidates) < 2:
            raise ValueError(f"trial {trial_id}: candidate_ids must list at least two profiles")
        if any(not isinstance(pid, str) or pid not in profiles for pid in candidates):
            raise ValueError(f"trial {trial_id}: every candidate must refer to a known profile")
        if len(set(candidates)) != len(candidates):
            raise ValueError(f"trial {trial_id}: candidate IDs must be unique")
        if candidate_count is not None and len(candidates) != candidate_count:
            raise ValueError("all trials must have the same number of candidates")
        candidate_count = len(candidates)


def _model_scores(scenarios: Mapping[str, Stimulus]) -> tuple[str, dict[str, dict[str, float]]]:
    snapshot = apply_numerology_hypothesis(
        john_at_35(),
        signature={"expression": {"pythagorean": 3, "inverted": 7}},
        ambiguous_event_id=AMBIGUOUS_MEETING,
        seek_information_id=SEEK_INFORMATION,
    )
    mode_scores = {}
    for mode, enabled in (("off", False), ("on", True)):
        engine = ArtificialSoulEngine(EngineConfig(include_hypothesized=enabled, render_text=False))
        scores = {}
        for scenario_id, stimulus in scenarios.items():
            reaction = engine.react(snapshot=snapshot, stimulus=stimulus)["reaction_state"]
            scores[scenario_id] = next(
                (item["score"] for item in reaction["reaction_tendencies"] if item["tendency"] == "seek_information"),
                0.0,
            )
        mode_scores[mode] = scores
    return snapshot.snapshot_id, mode_scores


def _rank(candidate_ids: list[str], profiles: Mapping, scores: Mapping[str, float]) -> list[list[str]]:
    distances = []
    for candidate_id in candidate_ids:
        observations = profiles[candidate_id]
        distance = fsum((observations[scenario] - score) ** 2 for scenario, score in scores.items()) / len(scores)
        distances.append((distance, candidate_id))
    tied_groups = groupby(sorted(distances), key=lambda row: row[0])
    return [[candidate_id for _, candidate_id in group] for _, group in tied_groups]


def predict(packet: Mapping) -> dict:
    """Rank profiles by distance from observed fractions to raw model strengths.

    John Doe at age 35 supplies the shared graph. Anonymous digits select the
    rule mode, and the model uses no participant identity. Using the life path
    digit transfers the fixed rule to an exploratory comparison.
    """
    if not isinstance(packet, Mapping) or set(packet) - {"digit_source"} != _PACKET_FIELDS:
        raise ValueError("a blind packet requires dataset_version, scenarios, profiles and trials, plus optional digit_source")
    version = packet["dataset_version"]
    if not isinstance(version, str) or not version:
        raise ValueError("dataset_version must be a nonempty string")
    digit_source = packet.get("digit_source", "expression")
    if digit_source not in ("expression", "life_path"):
        raise ValueError("digit_source must be expression or life_path")

    scenario_inputs = _named_mapping(packet["scenarios"], "scenarios")
    if any(not isinstance(stimulus, Mapping) for stimulus in scenario_inputs.values()):
        raise ValueError("every scenario must be a stimulus mapping")
    scenarios = {scenario_id: Stimulus.coerce(scenario_inputs[scenario_id]) for scenario_id in sorted(scenario_inputs)}

    profiles = _named_mapping(packet["profiles"], "profiles")
    for profile_id, observations in profiles.items():
        if not isinstance(observations, Mapping) or set(observations) != set(scenarios):
            raise ValueError(f"profile {profile_id}: observations must cover exactly the scenarios")
        if any(type(value) not in (int, float) or not 0 <= value <= 1 for value in observations.values()):
            raise ValueError(f"profile {profile_id}: observed fractions must be numbers between 0 and 1")

    trials = packet["trials"]
    _validate_trials(trials, profiles)
    graph_id, mode_scores = _model_scores(scenarios)
    off, on = mode_scores["off"], mode_scores["on"]
    predictions = []
    for trial in trials:
        digit = trial["digit"]
        scores_by_arm = {
            "none": off,
            "standard": on if digit == 7 else off,
            "inverted": on if digit == 3 else off,
        }
        rankings = {
            arm: _rank(trial["candidate_ids"], profiles, scores) for arm, scores in scores_by_arm.items()
        }
        predictions.append({"trial_id": trial["trial_id"], "rankings": rankings})

    return {
        "dataset_version": version,
        "digit_source": digit_source,
        "input_digest": content_id("mccormick-input", thaw(packet)),
        "graph_id": graph_id,
        "model": "John Doe at age 35 (same fictional snapshot for every trial and arm)",
        "ranking_metric": "mean_squared_distance_to_seek_information_strength",
        "mode_scores": mode_scores,
        "trials": predictions,
    }


def main() -> None:
    parser = ArgumentParser(description="Rank candidate profiles from a blind McCormick packet.")
    parser.add_argument("input", type=Path, help="anonymous input JSON with no truth labels")
    parser.add_argument("predictions", type=Path, help="destination JSON for prediction results")
    args = parser.parse_args()
    try:
        if args.input.resolve() == args.predictions.resolve():
            raise ValueError("input and predictions must be different files")
        predictions = predict(json.loads(args.input.read_text(encoding="utf-8")))
        args.predictions.write_text(json.dumps(predictions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, TypeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
