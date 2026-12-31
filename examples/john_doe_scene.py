"""Show how corroborating evidence changes John Doe's appraisal within one scene."""

from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from examples.john_doe_snapshots import GROUP_MEETING, SEEK_INFORMATION, _edge, john_at_35
from src.engine import ArtificialSoulEngine, EngineConfig
from src.evolution import derive_snapshot
from src.models import SoulNode, SoulSnapshot
from src.scene import SceneState


OCCURRENCE = "meeting-with-raised-hand"
BOB_MEMORY = "memory:bob-friendship"
THREAT = "interpretation:immediate-threat"
CORROBORATED_CUE = "context:corroborated-greeting"
VAGUE_CUE = "context:unclear-gesture-explanation"


def _cue(node_id: str, label: str, **features: str | bool) -> SoulNode:
    return SoulNode(
        node_id,
        "Context",
        label,
        properties={
            "situation_cue": {"event_id": GROUP_MEETING, "status": "actual", "features": features},
        },
    )


def john_scene_snapshot() -> SoulSnapshot:
    """Add only the two evidence cues needed for the age-35 demonstration."""
    base = john_at_35()
    corroborated = _cue(
        CORROBORATED_CUE,
        "un témoin confirme que la main levée saluait une autre personne",
        witnesses_present=True,
        witness_verified=True,
        explanation="greeting",
        gesture_target="another_person",
    )
    vague = _cue(
        VAGUE_CUE,
        "une explication vague sans confirmation du témoin",
        explanation="unclear",
        witness_verified=False,
    )
    return derive_snapshot(
        base,
        valid_during=base.valid_during,
        add_nodes=(corroborated, vague),
        add_edges=(
            _edge(CORROBORATED_CUE, "activates", BOB_MEMORY, 0.95),
            _edge(VAGUE_CUE, "predisposes_to", SEEK_INFORMATION, 0.8),
        ),
    )


def run_scene_branches(
    engine: ArtificialSoulEngine,
    snapshot: SoulSnapshot,
) -> tuple[SceneState, SceneState, SceneState]:
    """Fork one initial reaction into two revisions of the same event occurrence."""
    initial = engine.advance_scene(
        snapshot=snapshot,
        scene=engine.start_scene(snapshot=snapshot),
        stimulus={"events": [{
            "occurrence_id": OCCURRENCE,
            "node_id": GROUP_MEETING,
            "status": "actual",
            "actor_id": "person:john-doe",
            "target_id": "concept:group-x",
            "features": {
                "hand_raised": True,
                "witnesses_present": True,
            },
        }]},
    )
    corroborated = engine.advance_scene(
        snapshot=snapshot,
        scene=initial,
        stimulus={"events": [{
            "occurrence_id": OCCURRENCE,
            "features": {
                "explanation": "greeting",
                "gesture_target": "another_person",
                "witness_verified": True,
            },
        }]},
    )
    vague = engine.advance_scene(
        snapshot=snapshot,
        scene=initial,
        stimulus={"events": [{
            "occurrence_id": OCCURRENCE,
            "features": {"explanation": "unclear", "witness_verified": False},
        }]},
    )
    return initial, corroborated, vague


def _threat_score(reaction: Mapping[str, Any]) -> float:
    appraisal = next(
        appraisal for appraisal in reaction["reaction_state"]["appraisals"] if appraisal["node_id"] == THREAT
    )
    return appraisal["dimensions"]["threat"]["weighted_value"]


def main() -> None:
    engine = ArtificialSoulEngine(EngineConfig(max_steps=8, include_hypothesized=False))
    snapshot = john_scene_snapshot()
    without_memory = derive_snapshot(
        snapshot, valid_during=snapshot.valid_during, remove_node_ids=(BOB_MEMORY,),
    )
    for label, variant in (("Avec le souvenir de Bob", snapshot), ("Sans le souvenir de Bob", without_memory)):
        initial, corroborated, vague = run_scene_branches(engine, variant)
        first = initial.latest.reaction
        before = _threat_score(first)
        print(f"{label} — main levée, geste perçu comme menaçant. {first['text']} Menace évaluée à {before:.2f}.")
        for evidence, branch in (
            ("Le témoin confirme une salutation adressée à une autre personne", corroborated),
            ("Le témoin ne confirme pas l’explication vague", vague),
        ):
            reaction = branch.latest.reaction
            print(f"  {evidence}. {reaction['text']} Score de menace de {before:.2f} à {_threat_score(reaction):.2f}.")
    print("Les deux branches conservent le signalement initial et complètent la même occurrence.")


if __name__ == "__main__":
    main()
