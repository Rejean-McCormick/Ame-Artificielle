"""Adapters for symbolic-model proposals (natal chart, numerology, other models).

The module does not claim that a symbolic proposal is a psychological fact. It creates
explicitly labeled hypothesis nodes that can be included/excluded by engine policy.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from .models import SoulEdge, SoulNode, SoulSnapshot
from .soul_graph import make_edge_id
from .evolution import derive_snapshot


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
