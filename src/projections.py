"""Derived projections of a Soul Graph. Trait vectors are views, never source state."""
from __future__ import annotations

from typing import Dict, Mapping, Sequence

from .models import SoulGraph

TraitVector = Dict[str, float]


def project_traits(graph: SoulGraph) -> TraitVector:
    """Aggregate explicit node ``trait_weights`` into a normalized [-1, 1] view."""
    totals: Dict[str, float] = {}
    weights: Dict[str, float] = {}
    for node in graph.nodes:
        raw = node.properties.get("trait_weights", {})
        if not isinstance(raw, Mapping):
            continue
        node_weight = node.properties.get("projection_weight", 1.0)
        try:
            nw = max(0.0, float(node_weight))
        except (TypeError, ValueError):
            nw = 1.0
        for trait, value in raw.items():
            try:
                v = float(value)
            except (TypeError, ValueError):
                continue
            totals[str(trait)] = totals.get(str(trait), 0.0) + v * nw
            weights[str(trait)] = weights.get(str(trait), 0.0) + nw
    return {
        trait: max(-1.0, min(1.0, totals[trait] / weights[trait]))
        for trait in sorted(totals)
        if weights[trait] > 0
    }
