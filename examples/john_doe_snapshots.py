"""Compare fictional John Doe at two ages using structured meeting events."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.engine import ArtificialSoulEngine, EngineConfig
from src.hypotheses import apply_numerology_hypothesis
from src.models import SoulEdge, SoulNode, SoulSnapshot
from src.numerology import build_signature
from src.soul_graph import make_edge_id


REASSURING_MEETING = "event:group-x-reassuring-meeting"
RISKY_MEETING = "event:group-x-risky-meeting"
GROUP_MEETING = "event:group-x-meeting"
AMBIGUOUS_MEETING = "event:group-x-ambiguous-meeting"
SEEK_INFORMATION = "reaction:seek-information"

MEETING_FEATURES = {
    REASSURING_MEETING: {"witnesses_present": True, "threatening_gesture": False},
    RISKY_MEETING: {"witnesses_present": True, "threatening_gesture": True},
}


def _edge(source: str, predicate: str, target: str, strength: float = 1.0) -> SoulEdge:
    return SoulEdge(make_edge_id(source, predicate, target), source, predicate, target, {"strength": strength})


def john_at_20() -> SoulSnapshot:
    nodes = [
        SoulNode("concept:group-x", "Group", "groupe X", properties={"aliases": ["personne du groupe X"]}),
        SoulNode("association:group-x-threat", "Association", "association entre le groupe X et la menace", origin="acquired"),
        SoulNode(
            "interpretation:immediate-threat", "InterpretationPattern", "menace en situation", origin="acquired",
            properties={
                "propagation_only": True,
                "appraisal": {"threat": 1.0, "goal_compatibility": -0.7},
            },
        ),
        SoulNode(
            "affect:threat", "AffectiveTendency", "menace perçue",
            properties={
                "propagation_only": True,
                "affect": {"threat_activation": 1.0, "valence": -0.8, "arousal": 0.7},
            },
        ),
        SoulNode(
            "reaction:mistrust", "ReactionPattern", "méfiance",
            properties={"propagation_only": True, "tendency": "avoid"},
        ),
        SoulNode(
            SEEK_INFORMATION, "ReactionPattern", "demander une précision",
            properties={"propagation_only": True, "tendency": "seek_information"},
        ),
        SoulNode(GROUP_MEETING, "Event", "rencontre avec une personne du groupe X",
                 properties={"event_statuses": ["actual"]}),
        SoulNode(
            "context:threatening-gesture", "Context", "geste menaçant signalé",
            properties={
                "situation_cue": {
                    "event_id": GROUP_MEETING,
                    "status": "actual",
                    "features": {"threatening_gesture": True},
                },
            },
        ),
        SoulNode(AMBIGUOUS_MEETING, "Event", "rencontre ambiguë", properties={"event_statuses": ["actual"]}),
    ]
    edges = [
        _edge("concept:group-x", "activates", "association:group-x-threat", 0.9),
        _edge(GROUP_MEETING, "activates", "interpretation:immediate-threat", 0.9),
        _edge("context:threatening-gesture", "reinforces", "interpretation:immediate-threat", 0.1),
        _edge("interpretation:immediate-threat", "activates", "affect:threat", 0.9),
        _edge("affect:threat", "predisposes_to", "reaction:mistrust", 0.95),
        _edge(AMBIGUOUS_MEETING, "predisposes_to", SEEK_INFORMATION, 0.2),
    ]
    return ArtificialSoulEngine().build_snapshot(
        person_id="person:john-doe", nodes=nodes, edges=edges, valid_during={"age": 20},
    )


def john_at_35(source_snapshot_ref: str | None = None) -> SoulSnapshot:
    early = john_at_20()
    nodes = [
        *early.graph.nodes,
        SoulNode(
            "context:witnesses-without-gesture", "Context", "témoins présents et aucun geste menaçant signalé",
            properties={
                "situation_cue": {
                    "event_id": GROUP_MEETING,
                    "status": "actual",
                    "features": {"witnesses_present": True, "threatening_gesture": False},
                },
            },
        ),
        SoulNode(
            "memory:bob-friendship", "Memory", "amitié durable avec Bob", origin="acquired",
            properties={"propagation_only": True},
        ),
        SoulNode(
            "rule:individual-evaluation", "IntellectualRule", "évaluer la personne individuellement", origin="acquired",
            properties={
                "propagation_only": True,
                "processing_layers": [5],
                "integration": {
                    "primary": "approach",
                    "secondary": "avoid",
                    "outcome": "cautious_approach",
                    "label": "approche prudente",
                },
            },
        ),
        SoulNode(
            "interpretation:manageable-contact", "InterpretationPattern", "contact jugé possible",
            properties={
                "propagation_only": True,
                "appraisal": {"coping_potential": 0.8, "goal_compatibility": 0.9},
            },
        ),
        SoulNode(
            "reaction:open-contact", "ReactionPattern", "contact ouvert",
            properties={"propagation_only": True, "tendency": "approach"},
        ),
    ]
    edges = [
        *early.graph.edges,
        _edge("association:group-x-threat", "revised_by", "memory:bob-friendship"),
        _edge("context:witnesses-without-gesture", "activates", "memory:bob-friendship", 0.95),
        _edge("memory:bob-friendship", "activates", "rule:individual-evaluation", 0.95),
        _edge("rule:individual-evaluation", "triggers_reappraisal_of", "interpretation:immediate-threat", 0.65),
        _edge("rule:individual-evaluation", "activates", "interpretation:manageable-contact"),
        _edge("interpretation:manageable-contact", "predisposes_to", "reaction:open-contact", 0.9),
    ]
    return ArtificialSoulEngine().build_snapshot(
        person_id=early.person_id,
        nodes=nodes,
        edges=edges,
        valid_during={"age": 35},
        source_snapshot_ref=source_snapshot_ref or early.snapshot_id,
        metadata={
            "biographical_evidence": {
                "events": {
                    "summary": "Entre 20 et 35 ans, John et Bob se rencontrent régulièrement.",
                    "source": "fictional_example",
                },
                "self_report": {
                    "summary": "John rattache à cette amitié sa manière d'évaluer les personnes individuellement.",
                    "source": "fictional_example",
                },
                "modeled_effect": {
                    "source": "author_hypothesis",
                    "memory_node_id": "memory:bob-friendship",
                    "appraisal_node_id": "interpretation:immediate-threat",
                    "direction": "weaken",
                },
            },
        },
    )


def meeting_stimulus(event_id: str, status: str = "actual") -> dict:
    event = {
        "node_id": event_id,
        "status": status,
        "actor_id": "person:john-doe",
        "target_id": "concept:group-x",
    }
    if event_id in MEETING_FEATURES:
        event["node_id"] = GROUP_MEETING
        event["features"] = dict(MEETING_FEATURES[event_id])
    return {
        "concepts": [{"node_id": "concept:group-x"}],
        "events": [event],
    }


if __name__ == "__main__":
    engine = ArtificialSoulEngine(EngineConfig(include_hypothesized=False))
    s20 = john_at_20()
    s35 = john_at_35(s20.snapshot_id)
    situations = {
        "témoins présents, sans geste menaçant": meeting_stimulus(REASSURING_MEETING),
        "témoins présents, avec geste menaçant": meeting_stimulus(RISKY_MEETING),
    }
    for snapshot in (s20, s35):
        age = snapshot.valid_during["age"]
        for label, stimulus in situations.items():
            result = engine.react(snapshot=snapshot, stimulus=stimulus)
            appraisals = ", ".join(item["label"] for item in result["reaction_state"]["appraisals"])
            print(f"{age} ans, {label} — {result['text']} Évaluations : {appraisals}.")
        signature = engine.behavioral_signature(snapshot=snapshot, situations=situations)
        avoidance = signature["tendencies"]["avoid"]
        print(f"Évitement sur ces {signature['scenario_count']} scénarios : moyenne {avoidance['mean']:.2f}, "
              f"écart-type {avoidance['stddev']:.2f}.")

    no_meeting = engine.react(snapshot=s35, stimulus=meeting_stimulus(REASSURING_MEETING, "negated"))
    print(f"35 ans, rencontre niée — {no_meeting['text']}")

    pilot = apply_numerology_hypothesis(
        s35,
        signature=build_signature(name="John D. Doe"),
        ambiguous_event_id=AMBIGUOUS_MEETING,
        seek_information_id=SEEK_INFORMATION,
    )
    stimulus = meeting_stimulus(AMBIGUOUS_MEETING)
    for include in (False, True):
        comparison = ArtificialSoulEngine(EngineConfig(include_hypothesized=include))
        output = comparison.react(snapshot=pilot, stimulus=stimulus)
        label = "avec la règle" if include else "sans la règle"
        print(f"35 ans, rencontre ambiguë, {label} — {output['text']}")
