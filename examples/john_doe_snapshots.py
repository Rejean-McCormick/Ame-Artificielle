from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

"""Build two immutable snapshots of the same fictional person at different ages."""
from src.models import SoulEdge, SoulNode
from src.engine import ArtificialSoulEngine
from src.soul_graph import make_edge_id


def _edge(source: str, predicate: str, target: str, strength: float = 1.0, **qualifiers):
    q = {"strength": strength, **qualifiers}
    return SoulEdge(make_edge_id(source, predicate, target), source, predicate, target, q)


def john_at_20():
    engine = ArtificialSoulEngine()
    nodes = [
        SoulNode("concept:group-x", "Group", "groupe X", properties={"aliases": ["personne du groupe X"]}),
        SoulNode("association:group-x-threat", "Association", "association groupe X → menace", origin="acquired"),
        SoulNode("affect:threat", "AffectiveTendency", "menace perçue", properties={"affect": {"threat_activation": 1.0, "valence": -0.8, "arousal": 0.7}}),
        SoulNode("reaction:mistrust", "ReactionPattern", "méfiance", properties={"tendency": "avoid", "weight": 0.9}),
    ]
    edges = [
        _edge("concept:group-x", "activates", "association:group-x-threat", 0.9),
        _edge("association:group-x-threat", "activates", "affect:threat", 0.85),
        _edge("affect:threat", "predisposes_to", "reaction:mistrust", 0.8),
    ]
    return engine.build_snapshot(person_id="person:john-doe", nodes=nodes, edges=edges, valid_during={"age": 20})


def john_at_35(source_snapshot_ref: str | None = None):
    engine = ArtificialSoulEngine()
    nodes = [
        SoulNode("concept:group-x", "Group", "groupe X", properties={"aliases": ["personne du groupe X"]}),
        SoulNode("belief:individual-evaluation", "IntellectualRule", "évaluer la personne individuellement", origin="acquired"),
        SoulNode("memory:bob-friendship", "Memory", "amitié durable avec Bob", origin="acquired"),
        SoulNode("reaction:open-contact", "ReactionPattern", "contact ouvert", properties={"tendency": "approach", "weight": 0.8}),
        SoulNode("association:group-x-threat", "Association", "ancienne association groupe X → menace", origin="acquired", properties={"status": "superseded"}),
    ]
    edges = [
        _edge("association:group-x-threat", "revised_by", "memory:bob-friendship", 1.0),  # semantic/biographical only
        _edge("concept:group-x", "activates", "belief:individual-evaluation", 0.9),
        _edge("belief:individual-evaluation", "predisposes_to", "reaction:open-contact", 0.85),
    ]
    return engine.build_snapshot(
        person_id="person:john-doe",
        nodes=nodes,
        edges=edges,
        valid_during={"age": 35},
        source_snapshot_ref=source_snapshot_ref,
        metadata={"biographical_note": "The friendship is authored as a cause of the revised later snapshot."},
    )


if __name__ == "__main__":
    engine = ArtificialSoulEngine(config=None)
    s20 = john_at_20()
    s35 = john_at_35(s20.snapshot_id)
    for snapshot in (s20, s35):
        result = engine.react(snapshot=snapshot, stimulus="Je rencontre une personne du groupe X.", apply_safety=False)
        print(snapshot.valid_during, result["text"])
