import pytest

from src.activation import ActivationConfig, propagate
from src.models import SoulEdge, SoulGraph, SoulNode


def node(node_id, node_type="Concept", *, origin="unknown", **properties):
    return SoulNode(node_id, node_type, node_id, origin=origin, properties=properties)


def edge(source, predicate, target, strength=1.0, **qualifiers):
    return SoulEdge(
        f"{source}-{predicate}-{target}",
        source,
        predicate,
        target,
        {"strength": strength, **qualifiers},
    )


def seeds(*node_ids):
    return [{"node_id": node_id, "score": 1.0} for node_id in node_ids]


def test_inhibiting_an_intermediate_node_reduces_its_downstream_activation():
    nodes = (node("inhibitor"), node("intermediate"), node("reaction", "ReactionPattern"))
    outgoing = edge("intermediate", "activates", "reaction", 0.4)
    config = ActivationConfig(default_decay=1.0)
    entries = seeds("inhibitor", "intermediate")
    baseline, _, _ = propagate(SoulGraph(nodes, (outgoing,)), entries, config)
    partial, _, _ = propagate(
        SoulGraph(nodes, (outgoing, edge("inhibitor", "inhibits", "intermediate", 0.5))),
        entries,
        config,
    )
    full, paths, _ = propagate(
        SoulGraph(nodes, (outgoing, edge("inhibitor", "inhibits", "intermediate"))),
        entries,
        config,
    )
    assert {record.node_id: record.activation for record in baseline}["reaction"] == pytest.approx(0.4)
    assert {record.node_id: record.activation for record in partial}["reaction"] == pytest.approx(0.2)
    assert {record.node_id for record in full} == {"inhibitor"}
    suppression = next(path for path in paths if path["operation"] == "inhibition")
    assert suppression["effective_contribution"] == pytest.approx(-1.0)
    assert suppression["target_activation"] == 0.0
    assert suppression["target_retained"] is False


def test_provenance_reads_sources_from_the_previous_round():
    nodes = (node("first"), node("second"), node("reaction"))
    edges = (
        edge("first", "activates", "second", 0.5),
        edge("second", "activates", "reaction", 0.4),
    )
    state, paths, _ = propagate(SoulGraph(nodes, edges), seeds("first", "second"), ActivationConfig())

    assert next(record for record in state if record.node_id == "reaction").sources == ("second",)
    first_round = [path for path in paths if path["step"] == 1]
    saturated = next(path for path in first_round if path["target"] == "second")
    assert saturated["contribution"] > 0.0
    assert saturated["effective_contribution"] == 0.0
    assert next(path for path in first_round if path["target"] == "reaction")["source_roots"] == ["second"]


def test_continuing_cycle_is_bounded_and_deterministic():
    nodes = (node("first"), node("second"))
    edges = (edge("first", "inhibits", "second"), edge("second", "inhibits", "first"))
    config = ActivationConfig(max_steps=3, default_decay=1.0)
    result = propagate(SoulGraph(nodes, edges), seeds("first", "second"), config)
    assert result == propagate(SoulGraph(nodes[::-1], edges[::-1]), seeds("second", "first"), config)
    state, paths, trace = result
    assert not state
    assert max(path["step"] for path in paths) == trace["steps"] == 3
    assert trace["converged"] is False


def test_capacity_limits_round_zero_and_each_subsequent_round():
    nodes = (node("first"), node("second"), node("reaction"))
    graph = SoulGraph(nodes, (edge("second", "activates", "reaction"),))
    for steps in (0, 3):
        state, paths, trace = propagate(graph, seeds("second", "first"), ActivationConfig(
            max_active_nodes=1, max_steps=steps,
        ))
        assert [record.node_id for record in state] == ["first"]
        assert not paths
        assert trace["accepted_entry_count"] == 1

    expanding = SoulGraph(nodes, (edge("first", "activates", "second"), edge("first", "activates", "reaction")))
    state, paths, _ = propagate(expanding, seeds("first"), ActivationConfig(max_active_nodes=2))
    assert [record.node_id for record in state] == ["first", "reaction"]
    assert all(not path["target_retained"] for path in paths if path["target"] == "second")


def test_edge_threshold_is_applied_to_the_decayed_signal():
    nodes = (node("first"), node("reaction"))
    config = ActivationConfig(default_decay=0.5)
    for threshold, expected_count in ((0.25, 2), (0.3, 1)):
        graph = SoulGraph(nodes, (edge("first", "activates", "reaction", 0.5, activation_threshold=threshold),))
        state, _, _ = propagate(graph, seeds("first"), config)
        assert len(state) == expected_count


def test_reappraisal_is_an_explicit_inhibitory_operation_for_intellectual_rules():
    for source_type, expected_operation, expected_effect in (
        ("IntellectualRule", "reappraisal", -0.4),
        ("Belief", "activation", 0.0),
    ):
        nodes = (node("rule", source_type), node("appraisal", "InterpretationPattern"))
        graph = SoulGraph(nodes, (edge("rule", "triggers_reappraisal_of", "appraisal", 0.4),))
        state, paths, _ = propagate(graph, seeds("rule", "appraisal"), ActivationConfig(default_decay=1.0))
        path = paths[0]
        assert path["operation"] == expected_operation
        assert path["effective_contribution"] == pytest.approx(expected_effect)
        assert next(record for record in state if record.node_id == "appraisal").activation == pytest.approx(
            1.0 + expected_effect
        )


def test_hypothesis_edges_and_origins_are_excluded_even_for_manual_entries():
    nodes = (
        node("cue"),
        node("disposition", "Disposition", origin="hypothesized_innate"),
        node("effect", "ReactionPattern"),
    )
    graph = SoulGraph(nodes, (
        edge("cue", "activates", "disposition"),
        edge("disposition", "activates", "effect"),
        edge("cue", "activates", "effect", hypothesis=True),
    ))
    entries = seeds("cue", "disposition")
    enabled, _, _ = propagate(graph, entries, ActivationConfig())
    disabled, paths, _ = propagate(graph, entries, ActivationConfig(include_hypothesized=False))
    assert {record.node_id for record in enabled} == {"cue", "disposition", "effect"}
    assert [record.node_id for record in disabled] == ["cue"]
    assert not paths


def test_an_event_cue_requires_a_matching_event_and_inferred_nodes_require_an_edge():
    nodes = (
        node("seed"),
        node("cue", "Event", event_statuses=["actual"]),
        node("inferred", propagation_only=True),
    )
    graph = SoulGraph(nodes, (edge("seed", "activates", "cue"), edge("cue", "activates", "inferred")))
    for status in (None, "anticipated", "actual"):
        entries = seeds("seed", "inferred")
        if status is None:
            entries.extend(seeds("cue"))
        else:
            entries.append({"node_id": "cue", "method": "event", "events": [{"status": status}]})
        state, _, _ = propagate(graph, entries, ActivationConfig())
        expected = {"seed", "cue", "inferred"} if status == "actual" else {"seed"}
        assert {record.node_id for record in state} == expected


def test_context_cue_is_blocked_until_the_required_observation_enters_the_graph():
    graph = SoulGraph(
        (
            node("seed"),
            node("meeting", "Event", event_statuses=["actual"]),
            node("cue", "Context", situation_cue={
                "event_id": "meeting",
                "status": "actual",
                "features": {"witness": True},
            }),
            node("effect", "ReactionPattern"),
        ),
        (edge("seed", "activates", "cue"), edge("cue", "activates", "effect")),
    )
    entry = {
        "node_id": "cue",
        "method": "situation_cue",
        "events": [{"node_id": "meeting", "status": "actual", "features": {"witness": False}}],
    }
    for rejected in (seeds("seed") + seeds("cue"), seeds("seed") + [entry]):
        state, _, _ = propagate(graph, rejected, ActivationConfig())
        assert {record.node_id for record in state} == {"seed"}

    entry["events"][0]["features"]["witness"] = True
    state, _, _ = propagate(graph, seeds("seed") + [entry], ActivationConfig())
    assert {record.node_id for record in state} == {"seed", "cue", "effect"}
