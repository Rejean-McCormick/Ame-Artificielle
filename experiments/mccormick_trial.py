"""Create synthetic controls and evaluate locked McCormick rankings."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from random import Random
from statistics import mean
import subprocess
import sys
from tempfile import TemporaryDirectory

from examples.john_doe_snapshots import AMBIGUOUS_MEETING, meeting_stimulus
from src.soul_graph import content_id


MODES = ("none", "standard", "inverted")
SYNTHETIC_PANELS = (("a", "no_signal", None), ("b", "standard_signal", 7), ("c", "inverted_signal", 3))
SEED = 20261230
REFERENCE_REPLIES = 24
K = 5
TRIALS_PER_SUBJECT = 3


def _write(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def synthetic_packet(panel: str, implanted_digit: int | None, digit_source: str) -> tuple[dict, dict]:
    """The generator holds the truth separately. Feature strata are balanced by construction."""
    design = Random(SEED)
    responses = Random(SEED + 1)
    dataset_version = f"synthetic-{digit_source}-v1-panel-{panel}"
    digit_groups = [3, 7, 5] * 30
    design.shuffle(digit_groups)
    codes = [f"p{design.getrandbits(64):016x}" for _ in digit_groups]
    profiles, trials, answers = {}, [], {}
    for profile_id, digit in zip(codes, digit_groups):
        rate = 0.42 if digit == implanted_digit else 0.12
        profiles[profile_id] = {
            "ambiguous": sum(responses.random() < rate for _ in range(REFERENCE_REPLIES)) / REFERENCE_REPLIES,
        }
        decoys = [candidate for candidate in codes if candidate != profile_id]
        subject_id = f"s{design.getrandbits(64):016x}"
        for _ in range(TRIALS_PER_SUBJECT):
            candidates = [profile_id, *design.sample(decoys, K - 1)]
            design.shuffle(candidates)
            trial_id = f"t{design.getrandbits(64):016x}"
            trials.append({"trial_id": trial_id, "digit": digit, "candidate_ids": candidates})
            answers[trial_id] = {
                "subject_id": subject_id,
                "correct_profile_id": profile_id,
                "candidate_ids": candidates,
            }
    design.shuffle(trials)
    packet = {
        "dataset_version": dataset_version,
        "digit_source": digit_source,
        "scenarios": {"ambiguous": meeting_stimulus(AMBIGUOUS_MEETING)},
        "profiles": profiles,
        "trials": trials,
    }
    key = {
        "dataset_version": dataset_version,
        "input_digest": content_id("mccormick-input", packet),
        "answers": answers,
    }
    return packet, key


def evaluate(predictions: dict, key: dict) -> dict:
    """Unblind locked predictions and average draws per subject before averaging subjects."""
    if (predictions["dataset_version"], predictions["input_digest"]) != (key["dataset_version"], key["input_digest"]):
        raise ValueError("predictions and key belong to different input packets")
    answers = key["answers"]
    trials = predictions["trials"]
    trial_ids = [trial["trial_id"] for trial in trials]
    if not trial_ids or len(set(trial_ids)) != len(trial_ids) or set(trial_ids) != set(answers):
        raise ValueError("predictions must cover each trial in the key exactly once")

    subject_credit = {mode: defaultdict(list) for mode in MODES}
    ties = dict.fromkeys(MODES, 0)
    chance = defaultdict(list)
    for trial in trials:
        answer = answers[trial["trial_id"]]
        correct = answer["correct_profile_id"]
        subject = answer["subject_id"]
        candidates = set(answer["candidate_ids"])
        if len(candidates) < 2 or len(candidates) != len(answer["candidate_ids"]) or correct not in candidates:
            raise ValueError("the key must list distinct candidates and include the true profile")
        chance[subject].append(1 / len(candidates))
        for mode in MODES:
            groups = trial["rankings"][mode]
            ranked = [profile for group in groups for profile in group]
            if not all(groups) or len(ranked) != len(candidates) or set(ranked) != candidates:
                raise ValueError("a ranking must include each candidate exactly once")
            top = groups[0]
            ties[mode] += len(top) > 1
            subject_credit[mode][subject].append((correct in top) / len(top))

    per_arm = {
        mode: {subject: mean(draws) for subject, draws in credits.items()}
        for mode, credits in subject_credit.items()
    }
    return {
        "dataset_version": predictions["dataset_version"],
        "digit_source": predictions["digit_source"],
        "graph_id": predictions["graph_id"],
        "input_digest": predictions["input_digest"],
        "subjects": len(chance),
        "trials": len(trials),
        "chance_top1_percent": round(100 * mean(map(mean, chance.values())), 2),
        "conditions": {
            mode: {
                "mean_top1_percent": round(100 * mean(per_arm[mode].values()), 2),
                "difference_vs_none_pp": round(100 * mean(
                    score - per_arm["none"][subject] for subject, score in per_arm[mode].items()
                ), 2),
                "first_rank_ties": ties[mode],
            }
            for mode in MODES
        },
    }


def run_synthetic(digit_source: str) -> dict:
    panels = {}
    with TemporaryDirectory(prefix="mccormick-synthetic-") as directory:
        temp = Path(directory)
        for panel, label, digit in SYNTHETIC_PANELS:
            packet, key = synthetic_packet(panel, digit, digit_source)
            packet_path, key_path, output_path = (temp / f"{panel}.{kind}.json" for kind in ("input", "key", "locked"))
            _write(packet_path, packet)
            _write(key_path, key)
            subprocess.run(
                [sys.executable, "-B", "-m", "experiments.mccormick_blind", str(packet_path), str(output_path)],
                check=True,
            )
            panels[label] = evaluate(_read(output_path), _read(key_path))
    return {
        "data_kind": "synthetic_software_control",
        "seed": SEED,
        "k": K,
        "reference_replies_per_subject": REFERENCE_REPLIES,
        "random_draws_per_subject": TRIALS_PER_SUBJECT,
        "panels": panels,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    synthetic = commands.add_parser("synthetic")
    synthetic.add_argument("output", type=Path)
    synthetic.add_argument("--digit-source", choices=("expression", "life_path"), default="expression")
    scoring = commands.add_parser("evaluate")
    scoring.add_argument("predictions", type=Path)
    scoring.add_argument("key", type=Path)
    scoring.add_argument("output", type=Path)
    args = parser.parse_args()
    result = (
        run_synthetic(args.digit_source)
        if args.command == "synthetic"
        else evaluate(_read(args.predictions), _read(args.key))
    )
    _write(args.output, result)


if __name__ == "__main__":
    main()
