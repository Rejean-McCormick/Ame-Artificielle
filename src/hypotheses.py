"""Adapters for symbolic-model proposals (natal chart, numerology, other models).

The module does not claim that a symbolic proposal is a psychological fact. It creates
explicitly labeled hypothesis nodes that can be included/excluded by engine policy.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from .models import SoulEdge, SoulNode, SoulSnapshot, thaw
from .soul_graph import make_edge_id
from .evolution import derive_snapshot


_NUMEROLOGY_RULE_ID = "numerology.expression-7.seek-information"
_NUMEROLOGY_RULE_VERSION = 1
_NUMEROLOGY_NODE_ID = f"soul:hypothesis:numerology:expression-7:seek-information:v{_NUMEROLOGY_RULE_VERSION}"
_NUMEROLOGY_RULE_STRENGTH = 0.25


@dataclass(frozen=True)
class SymbolicProposal:
    proposal_id: str
    label: str
    source_model: str
    description: str = ""
    properties: Mapping[str, Any] = field(default_factory=dict)

    def to_node(self) -> SoulNode:
        props = dict(self.properties)
        props.update({
            "source_model": self.source_model,
            "epistemic_certainty": props.get("epistemic_certainty", "speculative"),
            "validated_as": props.get("validated_as", "symbolic_model"),
        })
        return SoulNode(
            node_id=self.proposal_id,
            node_type="Disposition",
            label=self.label,
            description=self.description,
            origin="hypothesized_innate",
            properties=props,
        )


def add_symbolic_proposals(
    snapshot: SoulSnapshot,
    proposals: Sequence[SymbolicProposal],
    *,
    valid_during: Mapping[str, Any] | None = None,
) -> SoulSnapshot:
    nodes = [p.to_node() for p in proposals]
    edges = [
        SoulEdge(
            make_edge_id(snapshot.person_id, "related_to", p.proposal_id),
            snapshot.person_id,
            "related_to",
            p.proposal_id,
            {"source_model": p.source_model, "strength": 1.0},
        )
        for p in proposals
        if snapshot.person_id in snapshot.graph.node_map()
    ]
    return derive_snapshot(
        snapshot,
        valid_during=valid_during or snapshot.to_dict()["valid_during"],
        add_nodes=nodes,
        add_edges=edges,
        biographical_causes=(),
        metadata={"symbolic_proposals_added": [p.proposal_id for p in proposals]},
    )


def apply_numerology_hypothesis(
    snapshot: SoulSnapshot,
    *,
    signature: Mapping[str, Mapping[str, int]],
    ambiguous_event_id: str,
    seek_information_id: str,
) -> SoulSnapshot:
    """Attach the fixed expression-7 hypothesis to an actual ambiguous-event cue.

    The signature uses the encoding returned by ``numerology.build_signature``.
    Nonmatching and noninverted signatures leave an unmodified base intact. Use
    the same base when comparing signatures. The added weight is an experimental
    model parameter, independent of epistemic certainty.
    """
    nodes = snapshot.graph.node_map()
    expression = signature.get("expression", {})
    if expression.get("inverted") != 7 or expression.get("pythagorean") != 3:
        if _NUMEROLOGY_NODE_ID in nodes:
            raise ValueError("use a snapshot without the expression-7 hypothesis to compare signatures")
        return snapshot

    cue = nodes.get(ambiguous_event_id)
    if (
        cue is None
        or cue.node_type != "Event"
        or cue.origin == "hypothesized_innate"
        or cue.properties.get("event_statuses") not in ("actual", ("actual",))
    ):
        raise ValueError("ambiguous_event_id must refer to an Event gated to actual occurrences")
    reaction = nodes.get(seek_information_id)
    if (
        reaction is None
        or reaction.node_type != "ReactionPattern"
        or reaction.origin == "hypothesized_innate"
        or reaction.properties.get("tendency") != "seek_information"
    ):
        raise ValueError("seek_information_id must refer to a seek_information ReactionPattern")

    provenance = {
        "rule_id": _NUMEROLOGY_RULE_ID,
        "rule_version": _NUMEROLOGY_RULE_VERSION,
        "source_model": "inverted_pythagorean_numerology",
    }
    hypothesis = SoulNode(
        node_id=_NUMEROLOGY_NODE_ID,
        node_type="Disposition",
        origin="hypothesized_innate",
        properties={
            **provenance,
            "hypothesis": True,
            "propagation_only": True,
            "signature_component": "expression",
            "signature_encoding": "inverted",
            "signature_digit": 7,
            "cue_node_id": ambiguous_event_id,
            "cue_status": "actual",
            "reaction_node_id": seek_information_id,
            "epistemic_certainty": "speculative",
            "proposed_strength": _NUMEROLOGY_RULE_STRENGTH,
            "observable": "Fraction of held-out ambiguous scenarios where the first response requests information.",
            "comparison": "Inverted expression 7 versus matched participants with other inverted expression digits.",
            "minimum_effect_percentage_points": 5,
            "falsification_criterion": "A one-sided 95% upper confidence bound below a five-point increase.",
        },
    )
    edges = (
        SoulEdge(
            make_edge_id(ambiguous_event_id, "activates", hypothesis.node_id),
            ambiguous_event_id,
            "activates",
            hypothesis.node_id,
            {**provenance, "hypothesis": True, "strength": 1.0},
        ),
        SoulEdge(
            make_edge_id(hypothesis.node_id, "contributes_to", seek_information_id),
            hypothesis.node_id,
            "contributes_to",
            seek_information_id,
            {**provenance, "hypothesis": True, "strength": _NUMEROLOGY_RULE_STRENGTH},
        ),
    )
    expected_edges = {edge.edge_id: edge for edge in edges}
    existing_node = nodes.get(hypothesis.node_id)
    existing_edges = {
        edge.edge_id: edge
        for edge in snapshot.graph.edges
        if edge.edge_id in expected_edges or hypothesis.node_id in (edge.source, edge.target)
    }
    if existing_node is not None or existing_edges:
        if existing_node == hypothesis and existing_edges == expected_edges:
            return snapshot
        raise ValueError("the expression-7 hypothesis already has a conflicting graph binding")

    return derive_snapshot(
        snapshot,
        valid_during=thaw(snapshot.valid_during),
        add_nodes=(hypothesis,),
        add_edges=edges,
        biographical_causes=snapshot.metadata.get("biographical_causes", ()),
    )
