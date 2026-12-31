from src.kristal import PROFILE_ID, snapshot_to_structured_epistemic_state, structured_epistemic_state_to_snapshot
from src.models import SoulEdge, SoulGraph, SoulNode
from src.projections import project_traits
from src.soul_graph import make_edge_id, make_snapshot


def test_trait_projection_is_derived_and_non_mutating():
    graph = SoulGraph(
        nodes=(
            SoulNode("n1", "Disposition", "curiosity", properties={"trait_weights": {"openness": .8}}),
            SoulNode("n2", "Disposition", "reserve", properties={"trait_weights": {"openness": .2, "sociability": -.4}}),
        ),
        edges=(),
    )
    before = graph.to_dict()
    traits = project_traits(graph)
    assert traits["openness"] == .5
    assert traits["sociability"] == -.4
    assert graph.to_dict() == before


def test_trait_projection_can_exclude_hypotheses():
    graph = SoulGraph(
        nodes=(
            SoulNode("observed", "Disposition", properties={"trait_weights": {"openness": 0.2}}),
            SoulNode("hypothesis", "Disposition", origin="hypothesized_innate",
                     properties={"trait_weights": {"openness": 0.8, "sociability": -0.4}}),
        ),
        edges=(),
    )
    assert project_traits(graph) == {"openness": 0.5, "sociability": -0.4}
    assert project_traits(graph, include_hypothesized=False) == {"openness": 0.2}


def test_kristal_round_trip_preserves_soul_graph_content():
    graph = SoulGraph(
        nodes=(SoulNode("a", "Concept", "alpha"), SoulNode("b", "Belief", "beta", origin="acquired")),
        edges=(SoulEdge(make_edge_id("a", "activates", "b"), "a", "activates", "b", {"strength": .7}),),
    )
    snapshot = make_snapshot(person_id="p", graph=graph, valid_during={"age": 30})
    state = snapshot_to_structured_epistemic_state(snapshot)
    assert state["schema_version"] == "5.0"
    assert state["extensions"]["profile_id"] == PROFILE_ID
    restored = structured_epistemic_state_to_snapshot(state)
    assert restored.person_id == snapshot.person_id
    assert restored.snapshot_id == snapshot.snapshot_id
    assert restored.graph.nodes == snapshot.graph.nodes
    assert restored.graph.edges == snapshot.graph.edges
