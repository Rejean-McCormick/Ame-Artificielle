"""Follow John Doe's focus while the observed situation stays fixed."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from examples.john_doe_snapshots import _edge
from src.engine import ArtificialSoulEngine, EngineConfig
from src.models import SoulNode, SoulSnapshot
from src.scene import SceneState


INVITATION = "event:invitation-to-speak"
OCCURRENCE = "john-invitation-to-speak"
THREAT = "appraisal:possible-threat"
RELATIONSHIP = "appraisal:possible-connection"
AVOID = "reaction:keep-distance"
APPROACH = "reaction:engage-with-guest"


def john_focus_snapshot(engine: ArtificialSoulEngine) -> SoulSnapshot:
    """Author two simultaneous appraisals for the same fictional invitation."""
    return engine.build_snapshot(
        person_id="person:john-doe",
        valid_during={"age": 35},
        inner_profile={
            "home_level": 9,
            "levels": {
                "5": {"baseline_activation": 0.18, "awareness": 0.25, "affect": {"valence": 0.4}},
            },
        },
        nodes=(
            SoulNode(INVITATION, "Event", "invitation à prendre la parole", properties={"event_statuses": ["actual"]}),
            SoulNode(
                THREAT,
                "InterpretationPattern",
                "risque de se sentir exposé",
                properties={
                    "propagation_only": True,
                    "processing_layers": [9],
                    "appraisal": {"threat": 0.8},
                    "affect": {"valence": -0.7, "threat_activation": 0.8},
                },
            ),
            SoulNode(
                RELATIONSHIP,
                "InterpretationPattern",
                "possibilité de créer un lien",
                properties={
                    "propagation_only": True,
                    "processing_layers": [5],
                    "appraisal": {"goal_compatibility": 0.8},
                    "affect": {"valence": 0.7, "attachment_activation": 0.6},
                },
            ),
            SoulNode(AVOID, "ReactionPattern", "garder ses distances", properties={
                "propagation_only": True, "tendency": "avoid",
            }),
            SoulNode(APPROACH, "ReactionPattern", "entrer en relation", properties={
                "propagation_only": True, "tendency": "approach",
            }),
        ),
        edges=(
            _edge(INVITATION, "activates", THREAT, 0.75),
            _edge(INVITATION, "activates", RELATIONSHIP, 0.72),
            _edge(THREAT, "predisposes_to", AVOID, 0.8),
            _edge(RELATIONSHIP, "predisposes_to", APPROACH, 0.8),
        ),
    )


def run_focus_scene(engine: ArtificialSoulEngine, snapshot: SoulSnapshot) -> SceneState:
    """Report one invitation, shift attention, then return to the home level."""
    scene = engine.start_scene(snapshot=snapshot)
    for stimulus in (
        {"events": [{
            "occurrence_id": OCCURRENCE,
            "node_id": INVITATION,
            "status": "actual",
            "actor_id": "person:guest",
            "target_id": "person:john-doe",
            "features": {"invited_to_speak": True},
        }]},
        {"context": {"focus_level": 5}},
        {},
        {"context": {"focus_level": None}},
    ):
        scene = engine.advance_scene(snapshot=snapshot, scene=scene, stimulus=stimulus)
    return scene


def main() -> None:
    engine = ArtificialSoulEngine(EngineConfig(include_hypothesized=False))
    snapshot = john_focus_snapshot(engine)
    scene = run_focus_scene(engine, snapshot)
    print("John a 35 ans. Une personne l’invite à prendre la parole.")
    for description, turn in zip(
        ("niveau d’ancrage", "attention vers le lien", "attention maintenue", "retour à l’ancrage"),
        scene.turns,
        strict=True,
    ):
        reaction = turn.reaction
        inner = reaction["reaction_state"]["inner_state"]
        conscious = ", ".join(str(level) for level in inner["conscious_levels"])
        print(f"{description.capitalize()} — focus {inner['focus_level']}, niveaux conscients {conscious}. {reaction['text']}")
        for level in inner["levels"]:
            if level["level"] in (5, 9):
                perceived = "conscient" if level["conscious"] else "hors du champ conscient"
                valence = level["affect"].get("valence", 0.0)
                print(f"  Niveau {level['level']} {perceived}, activation {level['activation']:.2f}, valence {valence:+.2f}.")
    print("L’invitation reste la même aux quatre tours.")


if __name__ == "__main__":
    main()
