from src.evolution import derive_snapshot
from src.hypotheses import SymbolicProposal, add_symbolic_proposals
from src.models import SoulGraph, SoulNode
from src.soul_graph import make_snapshot


def base_snapshot():
    person = SoulNode("person:j", "Person", "John")
    old = SoulNode("belief:old", "Belief", "old belief", origin="acquired")
    return make_snapshot(person_id="person:j", graph=SoulGraph((person, old), ()), valid_during={"age": 20})


def test_explicit_evolution_creates_new_snapshot_and_keeps_base_unchanged():
    base = base_snapshot()
    before = base.to_dict()
    new_belief = SoulNode("belief:new", "Belief", "new belief", origin="acquired")
    later = derive_snapshot(
        base,
        valid_during={"age": 35},
        remove_node_ids=["belief:old"],
        add_nodes=[new_belief],
        biographical_causes=[{"event": "friendship", "effect": "belief_revision"}],
    )
    assert base.to_dict() == before
    assert later.snapshot_id != base.snapshot_id
    assert later.source_snapshot_ref == base.snapshot_id
    assert "belief:new" in later.graph.node_map()
    assert "belief:old" not in later.graph.node_map()


def test_natal_chart_proposal_is_explicit_hypothesis():
    base = base_snapshot()
    proposal = SymbolicProposal(
        proposal_id="hyp:natal:1",
        label="high novelty disposition",
        source_model="natal_chart",
    )
    later = add_symbolic_proposals(base, [proposal])
    node = later.graph.node_map()["hyp:natal:1"]
    assert node.origin == "hypothesized_innate"
    assert node.properties["source_model"] == "natal_chart"
    assert node.properties["epistemic_certainty"] == "speculative"
