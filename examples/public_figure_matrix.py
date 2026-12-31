"""Run the public-template scenario matrix and export reproducible results."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import gzip
from itertools import combinations, product
import json
from pathlib import Path
from typing import Any

from examples.public_figures_meeting import FIGURES, TEMPLATES, load_example
from src.engine import ArtificialSoulEngine, EngineConfig

FOCUSES = (None, *range(1, 10))
_COVERAGE = ("bilateral", "unilateral", "silent")
_ERAS = ("same_cutoff", "cross_period")


class _Simulator:
    def __init__(self, names: tuple[str, ...]) -> None:
        if len(set(names)) < 2 or len(set(names)) != len(names):
            raise ValueError("the matrix requires at least two distinct library figures")
        self.figures = {name: load_example(name) for name in sorted(names)}
        self.mechanisms = {
            name: json.loads((TEMPLATES / f"{name}.json").read_text(encoding="utf-8"))["mechanisms"]
            for name in self.figures
        }
        self.engine = ArtificialSoulEngine(EngineConfig(include_hypothesized=False))
        self.evaluations: dict[tuple, dict[str, Any]] = {}

    def routes(self, left: str, right: str) -> list[tuple[str, ...]]:
        # The generic matrix supplies no scenario facts.
        rules = {
            person: [rule for rule in self.mechanisms[person] if "when" not in rule]
            for person in (left, right)
        }
        programs = {(rule["agenda"],) for person_rules in rules.values() for rule in person_rules}
        for speaker, other in ((left, right), (right, left)):
            for rule in rules[speaker]:
                for prompt in rules[other]:
                    if rule.get("reply_to") == prompt["tendency"] and rule["agenda"] != prompt["agenda"]:
                        programs.add((prompt["agenda"], rule["agenda"]))
        return sorted(programs)

    def evaluate(
        self, name: str, other: str, focus: int | None, history: tuple[tuple[str, str | None], ...],
    ) -> dict[str, Any]:
        key = (name, other, focus, history)
        known = self.evaluations.get(key)
        if known is not None:
            return known

        figure = self.figures[name]
        other_id = self.figures[other].snapshot.person_id
        scene = self.engine.start_scene(snapshot=figure.snapshot)
        for agenda, observed in history:
            scene, consulted = figure.advance_discussion(
                self.engine, scene, occurrence_id="discussion-simulee",
                agenda=agenda, interlocutor_id=other_id, interlocutor_move=observed, focus_level=focus,
            )
        state = scene.latest.reaction["reaction_state"]
        scores = state["reaction_tendencies"]
        leaders = [item for item in scores if item["score"] == scores[0]["score"]]
        turn = {
            "figure": name,
            "name": figure.name,
            "agenda": agenda,
            "observed_move": observed,
            "focus": state["inner_state"]["focus_level"],
            "tendency": None,
            "score": None,
            "proposition": None,
            "references": [],
            "alternatives": [item["tendency"] for item in leaders] if len(leaders) > 1 else [],
            "status": "tie" if leaders else "no_response",
        }
        if len(leaders) == 1:
            chosen = leaders[0]
            node_map = figure.snapshot.graph.node_map()
            nodes = [node_map[identifier] for identifier in chosen["evidence_nodes"]]
            needed = {identifier for node in nodes for identifier in node.properties["assertion_ids"]}
            references = [claim for claim in consulted if claim["assertion_id"] in needed]
            if {claim["assertion_id"] for claim in references} != needed:
                raise ValueError("the proposal requires assertions from its own corpus")
            turn.update(
                tendency=chosen["tendency"], score=round(chosen["score"], 8), status="responded",
                proposition=" / ".join(dict.fromkeys(node.label for node in nodes)), references=references,
            )

        self.evaluations[key] = turn
        return turn

    def scenario(
        self, pair: tuple[str, str], openings: tuple[str, str], stages: tuple[tuple[str, str], ...],
        focuses: tuple[int | None, int | None],
    ) -> list[dict[str, Any]]:
        histories: dict[str, list[tuple[str, str | None]]] = {person: [] for person in pair}
        last_moves: dict[str, str] = {}
        turns = []
        focus_by_name = dict(zip(pair, focuses, strict=True))
        first, second = openings

        def speak(person: str, other: str, agenda: str) -> dict[str, Any]:
            histories[person].append((agenda, last_moves.get(other)))
            response = self.evaluate(person, other, focus_by_name[person], tuple(histories[person]))
            turns.append(response)
            if response["tendency"] is not None:
                last_moves[person] = response["tendency"]
            return response

        for stage in stages:
            agenda_by_name = dict(zip(pair, stage, strict=True))
            opening = speak(first, second, agenda_by_name[first])
            response = speak(second, first, agenda_by_name[second])
            if opening["tendency"] is None and response["tendency"] and any(
                rule["agenda"] == agenda_by_name[first] and rule.get("reply_to") == response["tendency"]
                for rule in self.mechanisms[first]
            ):
                speak(first, second, agenda_by_name[first])

        return turns

    def era(self, pair: tuple[str, str]) -> str:
        return "same_cutoff" if self.figures[pair[0]].cutoff == self.figures[pair[1]].cutoff else "cross_period"


def _output_signature(turns: list[dict], *, with_scores: bool) -> tuple:
    return tuple(
        (turn["figure"], turn["agenda"], turn["tendency"], turn["score"] if with_scores else None)
        for turn in turns
        if turn["tendency"] is not None
    )


def _run(simulator: _Simulator, focus_values: tuple[int | None, ...]) -> tuple[dict, list[dict]]:
    if not focus_values or any(
        value is not None and (type(value) is not int or not 1 <= value <= 9) for value in focus_values
    ) or len(set(focus_values)) != len(focus_values):
        raise ValueError("focus levels must be a nonempty set of distinct values from None or 1–9")
    rows = []
    coverage = Counter(dict.fromkeys(_COVERAGE, 0))
    eras = Counter(dict.fromkeys(_ERAS, 0))
    coverage_by_era: dict[str, Counter] = {era: Counter(dict.fromkeys(_COVERAGE, 0)) for era in _ERAS}
    pair_states: dict[tuple[str, str], set[str]] = defaultdict(set)
    pairs = list(combinations(simulator.figures, 2))
    focus_score_effects = focus_tendency_effects = agenda_routes = total_turns = 0
    for pair in pairs:
        left, right = pair
        era = simulator.era(pair)
        routes = simulator.routes(left, right)
        agenda_routes += len(routes)
        for route in routes:
            stages = tuple((agenda, agenda) for agenda in route)
            for opening in (pair, (right, left)):
                natural = simulator.scenario(pair, opening, stages, (None, None))
                natural_scores = _output_signature(natural, with_scores=True)
                natural_moves = _output_signature(natural, with_scores=False)
                for focuses in product(focus_values, repeat=2):
                    turns = natural if focuses == (None, None) else simulator.scenario(pair, opening, stages, focuses)
                    speakers = {turn["figure"] for turn in turns if turn["tendency"] is not None}
                    status = _COVERAGE[2 - len(speakers)]
                    score_change = _output_signature(turns, with_scores=True) != natural_scores
                    tendency_change = _output_signature(turns, with_scores=False) != natural_moves
                    focus_score_effects += score_change
                    focus_tendency_effects += tendency_change
                    coverage[status] += 1
                    coverage_by_era[era][status] += 1
                    eras[era] += 1
                    pair_states[pair].add(status)
                    total_turns += len(turns)
                    rows.append({
                        "id": len(rows) + 1, "left": left, "right": right, "opening": opening[0],
                        "left_focus": focuses[0], "right_focus": focuses[1], "route": ">".join(route),
                        "era": era, "coverage": status, "score_change": score_change,
                        "tendency_change": tendency_change, "turns": turns,
                    })
    return {
        "simulations": len(rows),
        "pairs": len(pairs),
        "agenda_routes": agenda_routes,
        "coverage": dict(coverage),
        "coverage_by_era": {era: dict(counts) for era, counts in coverage_by_era.items()},
        "pairs_with_bilateral": sum("bilateral" in states for states in pair_states.values()),
        "eras": dict(eras),
        "reply_profiles": sum(any("reply_to" in rule for rule in rules) for rules in simulator.mechanisms.values()),
        "focus_score_effects": focus_score_effects,
        "focus_tendency_effects": focus_tendency_effects,
        "unique_evaluations": len(simulator.evaluations),
        "figures": len(simulator.figures),
        "turns": total_turns,
        "focus_options": list(focus_values),
        "corpora": {
            name: {"cutoff": figure.cutoff, "snapshot_id": figure.snapshot.snapshot_id,
                   "kristal_id": figure.kristal["state_id"]}
            for name, figure in simulator.figures.items()
        },
    }, rows


def run_matrix(
    *, focus_values: tuple[int | None, ...] = FOCUSES, figures: tuple[str, ...] | None = None,
) -> tuple[dict, list[dict]]:
    """Run all unordered pairs, both openings and all requested focus combinations."""
    return _run(_Simulator(FIGURES if figures is None else figures), focus_values)


def _showcases(simulator: _Simulator) -> list[dict]:
    cards = json.loads((TEMPLATES.parent / "public_figure_scenarios.json").read_text(encoding="utf-8"))
    showcased = []
    for card in cards:
        pair = tuple(card["participants"])
        showcased.append({
            "title": card["title"],
            "prompt": card["prompt"],
            "era": simulator.era(pair),
            "cutoffs": {simulator.figures[name].name: simulator.figures[name].cutoff for name in pair},
            "turns": simulator.scenario(pair, pair, (tuple(card["agendas"]),), (None, None)),
        })
    for pair, stages, focuses, title, prompt in (
        (("obama", "putin"), (("syria", "syria"), ("deescalation", "deescalation")), (None, None),
         "Un premier désaccord ouvre une deuxième proposition",
         "Sur la Syrie, que propose chacun après avoir entendu la position de l’autre ?"),
        (("gates", "jobs"), (("personal_computing", "personal_computing"),), (None, 8),
         "Le même sujet avec un focus différent",
         "Sur l’informatique personnelle, Jobs porte son attention au niveau 8. Gates garde son focus par défaut."),
    ):
        showcased.append({
            "title": title, "prompt": prompt, "era": simulator.era(pair),
            "cutoffs": {simulator.figures[name].name: simulator.figures[name].cutoff for name in pair},
            "turns": simulator.scenario(pair, pair, stages, focuses),
        })
    return showcased


def _export(output: Path, summary: dict, rows: list[dict], showcases: list[dict]) -> None:
    from examples.public_figure_matrix_report import write_report

    output.mkdir(parents=True, exist_ok=True)
    with gzip.open(output / "scenarios.csv.gz", "wt", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, "turns": json.dumps(row["turns"], ensure_ascii=False, separators=(",", ":"))})
    (output / "bilan.json").write_text(
        json.dumps({"summary": summary, "showcases": showcases}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    write_report(output / "rapport.md", summary, showcases)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="directory for the report and compressed CSV")
    args = parser.parse_args()
    simulator = _Simulator(FIGURES)
    summary, rows = _run(simulator, FOCUSES)
    showcases = _showcases(simulator)
    summary["curated_cases"] = len(showcases)
    _export(args.output, summary, rows, showcases)
    print(json.dumps({key: summary[key] for key in ("simulations", "pairs", "coverage", "unique_evaluations")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
