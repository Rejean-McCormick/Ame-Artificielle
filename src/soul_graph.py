"""Soul Graph validation, deterministic IDs and small graph-building helpers."""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict, Iterable, Mapping, Sequence

from .models import SoulEdge, SoulGraph, SoulNode, SoulSnapshot

CAUSAL_POSITIVE = frozenset({
    "activates",
    "reinforces",
    "predisposes_to",
    "contributes_to",
    "triggers_reappraisal_of",
})
CAUSAL_NEGATIVE = frozenset({"inhibits", "weakens"})
CAUSAL_PREDICATES = CAUSAL_POSITIVE | CAUSAL_NEGATIVE
SEMANTIC_ONLY = frozenset({
    "is_a",
    "part_of",
    "related_to",
    "represents",
    "concerns",
    "believes",
    "expects",
    "interprets_as",
    "generalizes_to",
    "compares_with",
    "contradicts",
    "confirms",
    "formed_by",
    "strengthened_by",
    "weakened_by",
    "revised_by",
    "resolved_through",
    "supersedes",
})


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def content_id(prefix: str, value: Any) -> str:
    digest = hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()
    return f"{prefix}:sha256:{digest}"


def make_node_id(label: str, *, prefix: str = "soul:node") -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-") or "node"
    digest = hashlib.sha256(label.encode("utf-8")).hexdigest()[:12]
    return f"{prefix}:{slug}:{digest}"


def make_edge_id(source: str, predicate: str, target: str) -> str:
    return content_id("soul:edge", {"source": source, "predicate": predicate, "target": target})


def make_graph(nodes: Iterable[SoulNode], edges: Iterable[SoulEdge], *, metadata: Mapping[str, Any] | None = None) -> SoulGraph:
    return SoulGraph(
        nodes=tuple(sorted(nodes, key=lambda n: n.node_id)),
        edges=tuple(sorted(edges, key=lambda e: e.edge_id)),
        metadata=metadata or {},
    )


def compute_snapshot_id(
    *,
    person_id: str,
    graph: SoulGraph,
    valid_during: Mapping[str, Any] | None = None,
    source_snapshot_ref: str | None = None,
) -> str:
    payload = {
        "person_id": person_id,
        "graph": graph.to_dict(),
        "valid_during": dict(valid_during or {}),
        "source_snapshot_ref": source_snapshot_ref,
    }
    return content_id("soul:snapshot", payload)


def make_snapshot(
    *,
    person_id: str,
    graph: SoulGraph,
    valid_during: Mapping[str, Any] | None = None,
    source_snapshot_ref: str | None = None,
    projection_refs: Sequence[str] = (),
    metadata: Mapping[str, Any] | None = None,
    snapshot_id: str | None = None,
) -> SoulSnapshot:
    sid = snapshot_id or compute_snapshot_id(
        person_id=person_id,
        graph=graph,
        valid_during=valid_during,
        source_snapshot_ref=source_snapshot_ref,
    )
    return SoulSnapshot(
        person_id=person_id,
        snapshot_id=sid,
        graph=graph,
        valid_during=valid_during or {},
        source_snapshot_ref=source_snapshot_ref,
        projection_refs=tuple(projection_refs),
        metadata=metadata or {},
    )
