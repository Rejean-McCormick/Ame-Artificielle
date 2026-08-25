"""Explicit authoring of later biographical snapshots.

This module is never called by ``react()``. It exists to encode known/documented change
between two immutable snapshots.
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence

from .models import SoulEdge, SoulNode, SoulSnapshot
from .soul_graph import make_graph, make_snapshot


def derive_snapshot(
    base: SoulSnapshot,
    *,
    valid_during: Mapping[str, Any],
    add_nodes: Sequence[SoulNode] = (),
    add_edges: Sequence[SoulEdge] = (),
    remove_node_ids: Sequence[str] = (),
    remove_edge_ids: Sequence[str] = (),
    biographical_causes: Sequence[Mapping[str, Any]] = (),
    metadata: Mapping[str, Any] | None = None,
) -> SoulSnapshot:
    """Create a new snapshot from explicit editorial changes.

    Removing a node also removes edges incident to it. No in-place mutation occurs.
    """
    remove_nodes = set(remove_node_ids)
    remove_edges = set(remove_edge_ids)

    nodes = {n.node_id: n for n in base.graph.nodes if n.node_id not in remove_nodes}
    for node in add_nodes:
        nodes[node.node_id] = node

    edges = {
        e.edge_id: e
        for e in base.graph.edges
        if e.edge_id not in remove_edges and e.source not in remove_nodes and e.target not in remove_nodes
    }
    for edge in add_edges:
        edges[edge.edge_id] = edge

    graph = make_graph(nodes.values(), edges.values(), metadata=base.graph.to_dict().get("metadata", {}))
    merged_metadata = base.to_dict().get("metadata", {})
    merged_metadata.update(dict(metadata or {}))
    merged_metadata["biographical_causes"] = [dict(x) for x in biographical_causes]
    return make_snapshot(
        person_id=base.person_id,
        graph=graph,
        valid_during=valid_during,
        source_snapshot_ref=base.snapshot_id,
        projection_refs=base.projection_refs,
        metadata=merged_metadata,
    )
