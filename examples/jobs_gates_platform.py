"""Rejouer une négociation fictive avec les profils publics de Jobs et Gates."""

from __future__ import annotations

import argparse
import json
from typing import Any, Mapping

from examples.public_figures_meeting import load_example
from src.engine import ArtificialSoulEngine, EngineConfig
from src.public_figures import PublicFigureTemplate
from src.scene import SceneState

AGENDA = "platform_opening"
CUTOFF = "2007-05-29"
OCCURRENCE = "demande-acces-plateforme"
PREMISE = (
    "Un partenaire demande un accès plus large à une plateforme. "
    "Un prototype limité peut préserver l’interface existante."
)


def _describe_turn(
    figure: PublicFigureTemplate, scene: SceneState, consulted: tuple[dict, ...],
) -> dict[str, Any]:
    turn = scene.latest.to_dict()
    state = turn["reaction"]["reaction_state"]
    node_map = figure.snapshot.graph.node_map()
    candidates = []
    for candidate in state["reaction_tendencies"]:
        nodes = [node_map[node_id] for node_id in candidate["evidence_nodes"]]
        required = {ref for node in nodes for ref in node.properties["assertion_ids"]}
        references = [claim for claim in consulted if claim["assertion_id"] in required]
        if {claim["assertion_id"] for claim in references} != required:
            raise ValueError("every candidate must be grounded in its own Kristal")
        candidates.append({
            **candidate,
            "proposal": " / ".join(dict.fromkeys(node.label for node in nodes)),
            "references": references,
        })
    leaders = [candidate["tendency"] for candidate in candidates if candidate["score"] == candidates[0]["score"]]
    return {
        "person": figure.name,
        "kristal_id": figure.kristal["state_id"],
        "focus": state["inner_state"]["focus_level"],
        "choice": leaders[0] if len(leaders) == 1 else None,
        "candidates": candidates,
        "response_timing": state["response_timing"],
        "turn": turn,
    }


def run_platform_scene(
    engine: ArtificialSoulEngine,
    jobs: PublicFigureTemplate,
    gates: PublicFigureTemplate,
    *,
    response_context: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """Vary Gates's focus, then relay the resulting move to the same Jobs state."""
    if (jobs.snapshot.person_id, gates.snapshot.person_id) != ("person:steve-jobs", "person:bill-gates"):
        raise ValueError("the platform scene requires the Jobs and Gates templates")
    if jobs.cutoff != CUTOFF or gates.cutoff != CUTOFF:
        raise ValueError(f"the platform scene uses profiles at {CUTOFF}")

    context = {"urgency": 0.0, "complexity": 0.0, **(response_context or {})}
    discussion = {"agenda": AGENDA, "occurrence_id": OCCURRENCE, "response_context": context}
    opening_facts = {
        "phase": "opening",
        "partner_requests_access": True,
        "interface_preserved": True,
        "prototype_possible": True,
    }
    jobs_opening, jobs_refs = jobs.advance_discussion(
        engine, engine.start_scene(snapshot=jobs.snapshot), **discussion,
        interlocutor_id=gates.snapshot.person_id, observations=opening_facts,
    )
    gates_opening, gates_refs = gates.advance_discussion(
        engine, engine.start_scene(snapshot=gates.snapshot), **discussion,
        interlocutor_id=jobs.snapshot.person_id, observations=opening_facts,
    )

    def jobs_reply(move: str | None) -> dict[str, Any]:
        reply, refs = jobs.advance_discussion(
            engine, jobs_opening, **discussion, interlocutor_id=gates.snapshot.person_id,
            interlocutor_move=move, observations={"phase": "reply"},
        )
        return _describe_turn(jobs, reply, refs)

    branches = []
    for focus in (4, 1):
        focused, refs = gates.advance_discussion(
            engine, gates_opening, **discussion, interlocutor_id=jobs.snapshot.person_id, focus_level=focus,
        )
        proposal = _describe_turn(gates, focused, refs)
        branches.append({"gates": proposal, "jobs": jobs_reply(proposal["choice"])})

    return {
        "scope": "fictional_scene",
        "premise": PREMISE,
        "cutoff": CUTOFF,
        "response_context": context,
        "opening_facts": opening_facts,
        "opening": {
            "jobs": _describe_turn(jobs, jobs_opening, jobs_refs),
            "gates": _describe_turn(gates, gates_opening, gates_refs),
        },
        "branches": branches,
        "jobs_without_relay": jobs_reply(None),
    }


def _print_turn(turn: dict[str, Any]) -> None:
    choice = turn["choice"]
    print(f"  {turn['person']}")
    timing = turn["response_timing"]
    if timing is not None:
        delay = f"{timing['delay_seconds']:.3f}".replace(".", ",")
        competition = f"{timing['competition']:.2f}".replace(".", ",")
        print(f"    Délai simulé de {delay} s · concurrence entre options {competition}")
        if choice is None:
            print("    Égalité non tranchée entre les options de tête.")
    for candidate in turn["candidates"]:
        marker = " retenu" if candidate["tendency"] == choice else ""
        print(f"    {candidate['score']:.4f}{marker} · {candidate['proposal']}")
        if candidate["tendency"] == choice:
            for ref in candidate["references"]:
                source = ref["source"]
                print(f"      {source['published_on']} · {source['title']} · {source['url']}")
    paths = turn["turn"]["reaction"]["reaction_state"]["active_paths"]
    gains = {(path["source"], path["target"], path["focus_gain"]) for path in paths if "focus_gain" in path}
    for source, target, gain in sorted(gains):
        print(f"    {source} vers {target} · gain ×{gain:.2f}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="afficher les traces complètes en JSON")
    parser.add_argument("--urgency", type=float, default=0.0, help="urgence simulée entre 0 et 1")
    parser.add_argument("--complexity", type=float, default=0.0, help="complexité simulée entre 0 et 1")
    args = parser.parse_args()
    for option in ("urgency", "complexity"):
        if not 0.0 <= getattr(args, option) <= 1.0:
            parser.error(f"--{option} doit prendre une valeur entre 0 et 1")
    engine = ArtificialSoulEngine(EngineConfig(include_hypothesized=False))
    report = run_platform_scene(
        engine, load_example("jobs"), load_example("gates"),
        response_context={"urgency": args.urgency, "complexity": args.complexity},
    )
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return

    print(f"Scène fictive Jobs–Gates · corpus arrêtés au {report['cutoff']}")
    print(report["premise"])
    print("\nPoint de départ sans foyer explicite")
    for turn in report["opening"].values():
        _print_turn(turn)
    for branch in report["branches"]:
        print(f"\nGates au niveau {branch['gates']['focus']}")
        _print_turn(branch["gates"])
        print(f"  Proposition transmise à Jobs · {branch['gates']['choice']}")
        _print_turn(branch["jobs"])
    without_relay = report["jobs_without_relay"]
    print(f"\nContrôle sans proposition transmise · {len(without_relay['candidates'])} réponse de Jobs")


if __name__ == "__main__":
    main()
