from src.engine import ArtificialSoulEngine, EngineConfig


def test_identity_builder_creates_hypotheses_not_trait_state():
    engine = ArtificialSoulEngine(EngineConfig(safety_enabled=False))
    snapshot = engine.build_state_from_identity(identity={"name": "ABC", "dob": "1990-07-14", "person_id": "person:abc"})
    assert snapshot.person_id == "person:abc"
    disposition_nodes = [n for n in snapshot.graph.nodes if n.node_type == "Disposition"]
    assert disposition_nodes
    assert all(n.origin == "hypothesized_innate" for n in disposition_nodes)
    assert all(n.properties.get("source_model") == "numerology" for n in disposition_nodes)
    assert engine.project_trait_vector(snapshot) == {}
