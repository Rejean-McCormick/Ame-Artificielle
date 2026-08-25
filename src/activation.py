"""Deterministic bounded activation propagation over a Soul Graph."""
from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Any, Dict, Iterable, List, Mapping, Sequence, Tuple

from .models import ActivationRecord, ReactionState, SoulEdge, SoulGraph, SoulNode, SoulSnapshot, Stimulus
from .soul_graph import CAUSAL_NEGATIVE, CAUSAL_POSITIVE, CAUSAL_PREDICATES


@dataclass(frozen=True)
class ActivationConfig:
    max_steps: int = 5
    activation_threshold: float = 0.08
    entry_threshold: float = 0.18
    default_decay: float = 0.82
    max_entry_nodes: int = 12
    max_active_nodes: int = 128
    include_hypothesized: bool = True


_TOKEN_RE = re.compile(r"[\wÀ-ÿ'-]+", re.UNICODE)


def _tokens(text: str) -> set[str]:
    return {m.group(0).lower() for m in _TOKEN_RE.finditer(text or "") if len(m.group(0)) > 1}


def _node_terms(node: SoulNode) -> set[str]:
    terms = _tokens(f"{node.label} {node.description}")
    for key in ("aliases", "keywords", "terms"):
        raw = node.properties.get(key, ())
        if isinstance(raw, str):
            terms |= _tokens(raw)
        else:
            try:
                for item in raw:
                    terms |= _tokens(str(item))
            except TypeError:
                pass
    return terms


def anchor_stimulus(graph: SoulGraph, stimulus: Stimulus, cfg: ActivationConfig) -> List[Dict[str, Any]]:
    """Resolve stimulus concepts to graph nodes using explicit IDs first, lexical overlap second."""
    node_map = graph.node_map()
    scores: Dict[str, Dict[str, Any]] = {}

    explicit_items = list(stimulus.concepts) + list(stimulus.actors) + list(stimulus.events)
    for item in explicit_items:
        node_id = item.get("node_id") or item.get("id")
        if node_id and str(node_id) in node_map:
            scores[str(node_id)] = {"node_id": str(node_id), "score": 1.0, "method": "explicit_id"}

    text_tokens = _tokens(stimulus.text)
    if text_tokens:
        for node in graph.nodes:
            if node.origin == "hypothesized_innate" and not cfg.include_hypothesized:
                continue
            terms = _node_terms(node)
            if not terms:
                continue
            overlap = text_tokens & terms
            if not overlap:
                continue
            # Jaccard-like score with a modest exact label boost.
            score = len(overlap) / max(1.0, math.sqrt(len(text_tokens) * len(terms)))
            label_tokens = _tokens(node.label)
            if label_tokens and label_tokens <= text_tokens:
                score = max(score, 0.8)
            score = min(1.0, score)
            if score >= cfg.entry_threshold:
                prev = scores.get(node.node_id)
                candidate = {
                    "node_id": node.node_id,
                    "score": score,
                    "method": "lexical",
                    "matched_terms": sorted(overlap),
                }
                if prev is None or candidate["score"] > prev["score"]:
                    scores[node.node_id] = candidate

    # Context can supply already-resolved entry node IDs without mutating the snapshot.
    for node_id in stimulus.context.get("entry_node_ids", ()):
        if str(node_id) in node_map:
            scores[str(node_id)] = {"node_id": str(node_id), "score": 1.0, "method": "context"}

    return sorted(scores.values(), key=lambda x: (-float(x["score"]), str(x["node_id"])))[: cfg.max_entry_nodes]


def _edge_strength(edge: SoulEdge) -> float:
    return edge.strength


def propagate(graph: SoulGraph, entries: Sequence[Mapping[str, Any]], cfg: ActivationConfig) -> Tuple[Tuple[ActivationRecord, ...], Tuple[Dict[str, Any], ...], Dict[str, Any]]:
    node_map = graph.node_map()
    outgoing = graph.outgoing()

    activation: Dict[str, float] = {}
    depth: Dict[str, int] = {}
    sources: Dict[str, set[str]] = {}
    reasons: Dict[str, List[Dict[str, Any]]] = {}
    paths: List[Dict[str, Any]] = []

    frontier: Dict[str, float] = {}
    for entry in entries:
        nid = str(entry["node_id"])
        score = max(0.0, min(1.0, float(entry.get("score", 1.0))))
        activation[nid] = max(activation.get(nid, 0.0), score)
        depth[nid] = 0
        sources.setdefault(nid, set()).add(nid)
        reasons.setdefault(nid, []).append({"kind": "entry", **dict(entry)})
        frontier[nid] = score

    for step in range(1, max(0, cfg.max_steps) + 1):
        if not frontier:
            break
        contributions: Dict[str, List[Tuple[float, SoulEdge, str]]] = {}
        for source_id in sorted(frontier):
            source_activation = frontier[source_id]
            for edge in outgoing.get(source_id, ()):
                if edge.predicate not in CAUSAL_PREDICATES:
                    continue
                target_node = node_map[edge.target]
                if target_node.origin == "hypothesized_innate" and not cfg.include_hypothesized:
                    continue
                local_decay = edge.qualifiers.get("decay", cfg.default_decay)
                try:
                    decay = max(0.0, min(1.0, float(local_decay)))
                except (TypeError, ValueError):
                    decay = cfg.default_decay
                sign = -1.0 if edge.predicate in CAUSAL_NEGATIVE else 1.0
                contribution = sign * source_activation * _edge_strength(edge) * decay
                if abs(contribution) < cfg.activation_threshold:
                    continue
                contributions.setdefault(edge.target, []).append((contribution, edge, source_id))

        next_frontier: Dict[str, float] = {}
        for target_id in sorted(contributions):
            contribs = contributions[target_id]
            positive = sum(max(0.0, c) for c, _, _ in contribs)
            negative = sum(max(0.0, -c) for c, _, _ in contribs)
            previous = activation.get(target_id, 0.0)
            merged = max(0.0, min(1.0, previous + positive - negative))
            delta = merged - previous
            activation[target_id] = merged
            depth[target_id] = min(depth.get(target_id, step), step)
            for contribution, edge, source_id in contribs:
                sources.setdefault(target_id, set()).update(sources.get(source_id, {source_id}))
                reason = {
                    "kind": "propagation",
                    "source": source_id,
                    "edge_id": edge.edge_id,
                    "predicate": edge.predicate,
                    "contribution": contribution,
                    "step": step,
                }
                reasons.setdefault(target_id, []).append(reason)
                paths.append({
                    "source": source_id,
                    "predicate": edge.predicate,
                    "target": target_id,
                    "contribution": contribution,
                    "step": step,
                })
            if abs(delta) >= cfg.activation_threshold and merged >= cfg.activation_threshold:
                next_frontier[target_id] = min(1.0, abs(delta))

        # Deterministically cap the frontier and global active set.
        frontier = dict(sorted(next_frontier.items(), key=lambda kv: (-kv[1], kv[0]))[: cfg.max_active_nodes])
        if len(activation) > cfg.max_active_nodes:
            keep = {
                nid for nid, _ in sorted(activation.items(), key=lambda kv: (-kv[1], kv[0]))[: cfg.max_active_nodes]
            }
            activation = {nid: value for nid, value in activation.items() if nid in keep}
            frontier = {nid: value for nid, value in frontier.items() if nid in keep}

    records = tuple(
        ActivationRecord(
            node_id=nid,
            activation=value,
            depth=depth.get(nid, 0),
            sources=tuple(sorted(sources.get(nid, ()))),
            reasons=tuple(reasons.get(nid, ())),
        )
        for nid, value in sorted(activation.items(), key=lambda kv: (-kv[1], kv[0]))
        if value >= cfg.activation_threshold
    )
    trace = {
        "entry_count": len(entries),
        "active_count": len(records),
        "max_steps": cfg.max_steps,
        "causal_predicates": sorted(CAUSAL_PREDICATES),
    }
    return records, tuple(paths), trace


def derive_interpretations(graph: SoulGraph, active_nodes: Sequence[ActivationRecord]) -> Tuple[Dict[str, Any], ...]:
    node_map = graph.node_map()
    allowed = {"InterpretationPattern", "Belief", "Association", "IntellectualRule", "CognitiveBias"}
    out = []
    for rec in active_nodes:
        node = node_map[rec.node_id]
        if node.node_type in allowed:
            out.append({
                "node_id": node.node_id,
                "type": node.node_type,
                "label": node.label,
                "activation": rec.activation,
            })
    return tuple(out)


def derive_affect(graph: SoulGraph, active_nodes: Sequence[ActivationRecord]) -> Dict[str, float]:
    node_map = graph.node_map()
    dims = {
        "valence": 0.0,
        "arousal": 0.0,
        "approach_avoidance": 0.0,
        "attachment_activation": 0.0,
        "threat_activation": 0.0,
        "loss_activation": 0.0,
        "anger_activation": 0.0,
    }
    weights = {k: 0.0 for k in dims}
    for rec in active_nodes:
        node = node_map[rec.node_id]
        affect = node.properties.get("affect", {})
        if not isinstance(affect, Mapping):
            continue
        for key in dims:
            if key in affect:
                try:
                    value = float(affect[key])
                except (TypeError, ValueError):
                    continue
                dims[key] += rec.activation * value
                weights[key] += rec.activation
    for key in dims:
        if weights[key] > 0:
            dims[key] /= weights[key]
        dims[key] = max(-1.0, min(1.0, dims[key]))
    return dims


def derive_reaction_tendencies(graph: SoulGraph, active_nodes: Sequence[ActivationRecord]) -> Tuple[Dict[str, Any], ...]:
    node_map = graph.node_map()
    scored: Dict[str, float] = {}
    evidence: Dict[str, List[str]] = {}
    for rec in active_nodes:
        node = node_map[rec.node_id]
        if node.node_type != "ReactionPattern":
            continue
        tendency = str(node.properties.get("tendency", node.label or "respond")).strip() or "respond"
        weight = node.properties.get("weight", 1.0)
        try:
            w = max(0.0, float(weight))
        except (TypeError, ValueError):
            w = 1.0
        scored[tendency] = scored.get(tendency, 0.0) + rec.activation * w
        evidence.setdefault(tendency, []).append(node.node_id)
    return tuple(
        {
            "tendency": tendency,
            "score": min(1.0, score),
            "evidence_nodes": sorted(evidence[tendency]),
        }
        for tendency, score in sorted(scored.items(), key=lambda kv: (-kv[1], kv[0]))
    )


def derive_intentions(reaction_tendencies: Sequence[Mapping[str, Any]]) -> Tuple[Dict[str, Any], ...]:
    return tuple(
        {"intent": str(item["tendency"]), "strength": float(item["score"])}
        for item in reaction_tendencies[:5]
    )


def run_activation(snapshot: SoulSnapshot, stimulus: Stimulus, cfg: ActivationConfig) -> ReactionState:
    entries = anchor_stimulus(snapshot.graph, stimulus, cfg)
    active_nodes, active_paths, propagation_trace = propagate(snapshot.graph, entries, cfg)
    interpretations = derive_interpretations(snapshot.graph, active_nodes)
    affective_state = derive_affect(snapshot.graph, active_nodes)
    tendencies = derive_reaction_tendencies(snapshot.graph, active_nodes)
    intentions = derive_intentions(tendencies)
    trace = {
        "entries": entries,
        "propagation": propagation_trace,
        "stimulus_text": stimulus.text,
        "snapshot_immutable": True,
    }
    return ReactionState(
        snapshot_id=snapshot.snapshot_id,
        interpretations=interpretations,
        active_nodes=active_nodes,
        active_paths=active_paths,
        affective_state=affective_state,
        intentions=intentions,
        reaction_tendencies=tendencies,
        trace=trace,
    )
