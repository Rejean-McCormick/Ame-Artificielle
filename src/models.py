"""Core immutable data model for the Artificial Soul / Soul Graph runtime."""
from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Dict, Iterable, Mapping, Optional, Sequence, Tuple
import copy
import math


def _freeze(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({str(k): _freeze(v) for k, v in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(v) for v in value)
    if isinstance(value, set):
        return tuple(sorted((_freeze(v) for v in value), key=repr))
    return copy.deepcopy(value)


def thaw(value: Any) -> Any:
    """Return a mutable JSON-compatible representation of a frozen value."""
    if isinstance(value, Mapping):
        return {str(k): thaw(v) for k, v in value.items()}
    if isinstance(value, tuple):
        return [thaw(v) for v in value]
    return copy.deepcopy(value)


@dataclass(frozen=True)
class SoulNode:
    node_id: str
    node_type: str
    label: str = ""
    description: str = ""
    origin: str = "unknown"
    properties: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.node_id:
            raise ValueError("node_id is required")
        if not self.node_type:
            raise ValueError("node_type is required")
        object.__setattr__(self, "properties", _freeze(self.properties))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "node_type": self.node_type,
            "label": self.label,
            "description": self.description,
            "origin": self.origin,
            "properties": thaw(self.properties),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SoulNode":
        return cls(
            node_id=str(data["node_id"]),
            node_type=str(data["node_type"]),
            label=str(data.get("label", "")),
            description=str(data.get("description", "")),
            origin=str(data.get("origin", "unknown")),
            properties=data.get("properties", {}) or {},
        )


@dataclass(frozen=True)
class SoulEdge:
    edge_id: str
    source: str
    predicate: str
    target: str
    qualifiers: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.edge_id:
            raise ValueError("edge_id is required")
        if not self.source or not self.target:
            raise ValueError("source and target are required")
        if not self.predicate:
            raise ValueError("predicate is required")
        object.__setattr__(self, "qualifiers", _freeze(self.qualifiers))

    @property
    def strength(self) -> float:
        raw = self.qualifiers.get("strength", 1.0)
        try:
            return max(0.0, min(1.0, float(raw)))
        except (TypeError, ValueError):
            return 1.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "edge_id": self.edge_id,
            "source": self.source,
            "predicate": self.predicate,
            "target": self.target,
            "qualifiers": thaw(self.qualifiers),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SoulEdge":
        return cls(
            edge_id=str(data["edge_id"]),
            source=str(data["source"]),
            predicate=str(data["predicate"]),
            target=str(data["target"]),
            qualifiers=data.get("qualifiers", {}) or {},
        )


@dataclass(frozen=True)
class SoulGraph:
    nodes: Tuple[SoulNode, ...] = ()
    edges: Tuple[SoulEdge, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "nodes", tuple(self.nodes))
        object.__setattr__(self, "edges", tuple(self.edges))
        object.__setattr__(self, "metadata", _freeze(self.metadata))
        self.validate()

    def validate(self) -> None:
        node_ids = [n.node_id for n in self.nodes]
        if len(node_ids) != len(set(node_ids)):
            raise ValueError("SoulGraph contains duplicate node_id values")
        edge_ids = [e.edge_id for e in self.edges]
        if len(edge_ids) != len(set(edge_ids)):
            raise ValueError("SoulGraph contains duplicate edge_id values")
        known = set(node_ids)
        for edge in self.edges:
            if edge.source not in known or edge.target not in known:
                raise ValueError(
                    f"edge {edge.edge_id!r} references unknown endpoint: "
                    f"{edge.source!r} -> {edge.target!r}"
                )

    def node_map(self) -> Dict[str, SoulNode]:
        return {n.node_id: n for n in self.nodes}

    def outgoing(self) -> Dict[str, Tuple[SoulEdge, ...]]:
        out: Dict[str, list[SoulEdge]] = {}
        for edge in sorted(self.edges, key=lambda e: e.edge_id):
            out.setdefault(edge.source, []).append(edge)
        return {k: tuple(v) for k, v in out.items()}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [e.to_dict() for e in self.edges],
            "metadata": thaw(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SoulGraph":
        return cls(
            nodes=tuple(SoulNode.from_dict(x) for x in data.get("nodes", [])),
            edges=tuple(SoulEdge.from_dict(x) for x in data.get("edges", [])),
            metadata=data.get("metadata", {}) or {},
        )


@dataclass(frozen=True)
class SoulSnapshot:
    person_id: str
    snapshot_id: str
    graph: SoulGraph
    valid_during: Mapping[str, Any] = field(default_factory=dict)
    source_snapshot_ref: Optional[str] = None
    projection_refs: Tuple[str, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.person_id:
            raise ValueError("person_id is required")
        if not self.snapshot_id:
            raise ValueError("snapshot_id is required")
        object.__setattr__(self, "valid_during", _freeze(self.valid_during))
        object.__setattr__(self, "projection_refs", tuple(self.projection_refs))
        object.__setattr__(self, "metadata", _freeze(self.metadata))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "person_id": self.person_id,
            "snapshot_id": self.snapshot_id,
            "valid_during": thaw(self.valid_during),
            "source_snapshot_ref": self.source_snapshot_ref,
            "projection_refs": list(self.projection_refs),
            "metadata": thaw(self.metadata),
            "graph": self.graph.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SoulSnapshot":
        return cls(
            person_id=str(data["person_id"]),
            snapshot_id=str(data["snapshot_id"]),
            graph=SoulGraph.from_dict(data["graph"]),
            valid_during=data.get("valid_during", {}) or {},
            source_snapshot_ref=data.get("source_snapshot_ref"),
            projection_refs=tuple(data.get("projection_refs", []) or []),
            metadata=data.get("metadata", {}) or {},
        )


EVENT_STATUSES = frozenset({"actual", "anticipated", "remembered", "negated"})


@dataclass(frozen=True)
class Stimulus:
    """Input text and optional resolved concepts, actors and events.

    An event can supply a node_id, status, actor_id/target_id provenance and
    a mapping of observed scalar features.
    A missing status leaves the legacy reference unqualified.
    """

    text: str = ""
    concepts: Tuple[Mapping[str, Any], ...] = ()
    actors: Tuple[Mapping[str, Any], ...] = ()
    events: Tuple[Mapping[str, Any], ...] = ()
    context: Mapping[str, Any] = field(default_factory=dict)

    @staticmethod
    def valid_event_features(features: Any) -> bool:
        """Require named, JSON-compatible scalar observations or cue values."""
        return isinstance(features, Mapping) and all(
            isinstance(name, str) and bool(name.strip()) and (
                value is None or isinstance(value, (str, bool, int))
                or (isinstance(value, float) and math.isfinite(value))
            )
            for name, value in features.items()
        )

    def __post_init__(self) -> None:
        events = []
        for event in self.events:
            if not isinstance(event, Mapping):
                raise TypeError("stimulus events must be mappings")
            status = event.get("status")
            if status is not None and (not isinstance(status, str) or status not in EVENT_STATUSES):
                raise ValueError(f"unknown stimulus event status: {status!r}")
            if "features" in event:
                features = event["features"]
                if not self.valid_event_features(features):
                    raise ValueError("stimulus event features must map names to finite JSON scalar values")
                event = {**event, "features": dict(features)}
            events.append(_freeze(event))
        object.__setattr__(self, "concepts", tuple(_freeze(x) for x in self.concepts))
        object.__setattr__(self, "actors", tuple(_freeze(x) for x in self.actors))
        object.__setattr__(self, "events", tuple(events))
        object.__setattr__(self, "context", _freeze(self.context))

    @classmethod
    def coerce(
        cls,
        value: "Stimulus | str | Mapping[str, Any]",
        *,
        context: Optional[Mapping[str, Any]] = None,
    ) -> "Stimulus":
        if isinstance(value, Stimulus):
            if context:
                merged = thaw(value.context)
                merged.update(dict(context))
                return cls(
                    text=value.text,
                    concepts=value.concepts,
                    actors=value.actors,
                    events=value.events,
                    context=merged,
                )
            return value
        if isinstance(value, str):
            return cls(text=value, context=context or {})
        if isinstance(value, Mapping):
            merged = dict(value.get("context", {}) or {})
            if context:
                merged.update(dict(context))
            return cls(
                text=str(value.get("text", "") or ""),
                concepts=tuple(value.get("concepts", []) or []),
                actors=tuple(value.get("actors", []) or []),
                events=tuple(value.get("events", []) or []),
                context=merged,
            )
        raise TypeError(f"Unsupported stimulus type: {type(value)!r}")


@dataclass(frozen=True)
class ActivationRecord:
    node_id: str
    activation: float
    depth: int
    sources: Tuple[str, ...] = ()
    reasons: Tuple[Mapping[str, Any], ...] = ()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "activation": self.activation,
            "depth": self.depth,
            "sources": list(self.sources),
            "reasons": [thaw(x) for x in self.reasons],
        }


@dataclass(frozen=True)
class ReactionState:
    snapshot_id: str
    interpretations: Tuple[Mapping[str, Any], ...]
    active_nodes: Tuple[ActivationRecord, ...]
    active_paths: Tuple[Mapping[str, Any], ...]
    affective_state: Mapping[str, float]
    intentions: Tuple[Mapping[str, Any], ...]
    reaction_tendencies: Tuple[Mapping[str, Any], ...]
    trace: Mapping[str, Any]
    integrated_response: Optional[Mapping[str, Any]] = None
    appraisals: Tuple[Mapping[str, Any], ...] = ()
    inner_state: Mapping[str, Any] = field(default_factory=dict)
    response_timing: Mapping[str, float] | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "interpretations", tuple(_freeze(x) for x in self.interpretations))
        object.__setattr__(self, "active_paths", tuple(_freeze(x) for x in self.active_paths))
        object.__setattr__(self, "affective_state", _freeze(self.affective_state))
        object.__setattr__(self, "intentions", tuple(_freeze(x) for x in self.intentions))
        object.__setattr__(self, "reaction_tendencies", tuple(_freeze(x) for x in self.reaction_tendencies))
        object.__setattr__(self, "trace", _freeze(self.trace))
        object.__setattr__(self, "integrated_response", _freeze(self.integrated_response))
        object.__setattr__(self, "appraisals", tuple(_freeze(x) for x in self.appraisals))
        object.__setattr__(self, "inner_state", _freeze(self.inner_state))
        object.__setattr__(self, "response_timing", _freeze(self.response_timing))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "snapshot_id": self.snapshot_id,
            "interpretations": [thaw(x) for x in self.interpretations],
            "appraisals": [thaw(x) for x in self.appraisals],
            "inner_state": thaw(self.inner_state),
            "active_nodes": [x.to_dict() for x in self.active_nodes],
            "active_paths": [thaw(x) for x in self.active_paths],
            "affective_state": thaw(self.affective_state),
            "intentions": [thaw(x) for x in self.intentions],
            "reaction_tendencies": [thaw(x) for x in self.reaction_tendencies],
            "integrated_response": thaw(self.integrated_response),
            "response_timing": thaw(self.response_timing),
            "trace": thaw(self.trace),
        }
