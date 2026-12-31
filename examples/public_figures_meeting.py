"""List public templates, export their Kristals or replay the Obama–Putin example."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.engine import ArtificialSoulEngine, EngineConfig
from src.models import thaw
from src.public_figures import PublicFigureTemplate, load_public_figure


TEMPLATES = ROOT / "examples" / "data" / "public_figures"
FIGURES = tuple(sorted(path.stem for path in TEMPLATES.glob("*.json") if not path.name.endswith(".kristal.json")))
MEETING_DATE = "2015-09-28"


def load_example(name: str, *, materialized: bool = True) -> PublicFigureTemplate:
    if name not in FIGURES:
        raise ValueError(f"unknown public figure template: {name!r}")
    corpus_path = TEMPLATES / f"{name}.kristal.json" if materialized else None
    return load_public_figure(TEMPLATES / f"{name}.json", corpus_path=corpus_path)


def export_examples() -> None:
    artifacts = []
    for name in FIGURES:
        template = load_example(name, materialized=False)
        target = TEMPLATES / f"{name}.kristal.json"
        artifacts.append((target, json.dumps(thaw(template.kristal), ensure_ascii=False, indent=2) + "\n"))
    for target, content in artifacts:
        target.write_text(content, encoding="utf-8")


def run_meeting(
    engine: ArtificialSoulEngine, obama: PublicFigureTemplate, putin: PublicFigureTemplate,
) -> list[dict[str, Any]]:
    if obama.cutoff != MEETING_DATE or putin.cutoff != MEETING_DATE:
        raise ValueError(f"this fictional discussion uses only the two profiles at {MEETING_DATE}")

    participants = ((obama, putin), (putin, obama))
    scenes = {figure.snapshot.person_id: engine.start_scene(snapshot=figure.snapshot) for figure in (obama, putin)}
    previous_moves: dict[str, str] = {}
    turns = []
    for agenda in ("syria", "deescalation"):
        for figure, interlocutor in participants:
            person_id, other_id = figure.snapshot.person_id, interlocutor.snapshot.person_id
            scene, consultable = figure.advance_discussion(
                engine, scenes[person_id], occurrence_id="un-dialogue-fictif",
                agenda=agenda, interlocutor_id=other_id, interlocutor_move=previous_moves.get(other_id),
            )
            scenes[person_id] = scene
            result = scene.latest.reaction["reaction_state"]
            tendencies = result["reaction_tendencies"]
            if not tendencies:
                continue

            # Each scenario turn has one leading response. Keep the selected graph evidence.
            chosen = tendencies[0]
            reaction_node = figure.snapshot.graph.node_map()[chosen["evidence_nodes"][0]]
            assertion_ids = set(reaction_node.properties["assertion_ids"])
            mobilized = [item for item in consultable if item["assertion_id"] in assertion_ids]
            if {item["assertion_id"] for item in mobilized} != assertion_ids:
                raise ValueError("all references for a response must be available in its own Kristal")
            turns.append({
                "person": figure.name,
                "person_id": person_id,
                "agenda": agenda,
                "proposition": reaction_node.label,
                "tendency": chosen["tendency"],
                "kristal_id": figure.kristal["state_id"],
                "references": mobilized,
                "trace": thaw(result["trace"]),
            })
            previous_moves[person_id] = chosen["tendency"]
        if agenda == "syria" and len(set(previous_moves.values())) < 2:
            break
    return turns


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--export-kristals", action="store_true", help="rebuild the versioned local corpora")
    mode.add_argument("--list", action="store_true", help="list public figure templates and historical cutoffs")
    args = parser.parse_args()
    if args.export_kristals:
        export_examples()
        return
    if args.list:
        for name in FIGURES:
            template = load_example(name)
            print(f"{name:16} {template.cutoff}  {template.name}  ({len(template.kristal['assertions'])} assertions)")
        return

    engine = ArtificialSoulEngine(EngineConfig(include_hypothesized=False))
    print("Simulation fictive — New York, 28 septembre 2015, après les discours à l’ONU.")
    print("Chaque proposition est générée par un gabarit public et cite les entrées mobilisées dans son propre Kristal.")
    for turn in run_meeting(engine, load_example("obama"), load_example("putin")):
        print(f"\n{turn['person']} [{turn['agenda']}] — {turn['proposition']}")
        for reference in turn["references"]:
            source = reference["source"]
            print(f"  Corpus : {reference['statement']}")
            print(f"  {source['title']} | {source['url']}")


if __name__ == "__main__":
    main()
