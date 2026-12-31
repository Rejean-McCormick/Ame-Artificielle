"""Deterministic bounded activation propagation over a Soul Graph."""
from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Any, Dict, List, Mapping, Sequence, Tuple

from .inner_state import AFFECT_DIMENSIONS, describe_inner_state, focus_gains, normalize_inner_profile, resolve_focus
from .models import EVENT_STATUSES, ActivationRecord, ReactionState, SoulEdge, SoulGraph, SoulNode, SoulSnapshot, Stimulus
from .response_timing import estimate_response_timing
from .soul_graph import CAUSAL_NEGATIVE, CAUSAL_PREDICATES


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


def event_status_allowed(node: SoulNode, status: str | None) -> bool:
    """An opt-in status gate needs a matching structured event occurrence."""
    if "event_statuses" not in node.properties:
        return True
    if not isinstance(status, str) or status not in EVENT_STATUSES:
        return False
    allowed = node.properties["event_statuses"]
    if isinstance(allowed, str):
        return status == allowed
    return isinstance(allowed, (list, tuple)) and status in allowed


def situation_cue_matches(node: SoulNode, event: Mapping[str, Any]) -> bool:
    """Check an authored context cue against one structured occurrence."""
    cue = node.properties.get("situation_cue")
    if (
        node.node_type != "Context"
        or not isinstance(cue, Mapping)
        or set(cue) != {"event_id", "status", "features"}
    ):
        return False

    event_id = cue["event_id"]
    status = cue["status"]
    expected = cue["features"]
    observed = event.get("features")
    if (
        not isinstance(event_id, str) or not event_id.strip()
        or event_id != (event.get("node_id") or event.get("id"))
        or not isinstance(status, str) or status not in EVENT_STATUSES or status != event.get("status")
        or not expected or not Stimulus.valid_event_features(expected)
        or not Stimulus.valid_event_features(observed)
    ):
        return False

    return all(
        name in observed
        and isinstance(observed[name], bool) == isinstance(value, bool)
        and observed[name] == value
        for name, value in expected.items()
    )


def anchor_stimulus(graph: SoulGraph, stimulus: Stimulus, cfg: ActivationConfig) -> List[Dict[str, Any]]:
    """Ground structured references and use lexical overlap for unqualified cues.

    Lexical overlap supplies word matches. Structured events supply occurrence
    status and observations for contextual cues.
    """
    anchorable_nodes = {
        node.node_id: node
        for node in graph.nodes
        if (cfg.include_hypothesized or node.origin != "hypothesized_innate")
        and node.properties.get("propagation_only") is not True
    }
    cue_nodes = {node_id: node for node_id, node in anchorable_nodes.items() if "situation_cue" in node.properties}
    cues_by_event_id: Dict[str, List[SoulNode]] = {}
    for cue in cue_nodes.values():
        rule = cue.properties["situation_cue"]
        event_id = rule.get("event_id") if isinstance(rule, Mapping) else None
        if isinstance(event_id, str) and event_id:
            cues_by_event_id.setdefault(event_id, []).append(cue)
    unqualified_nodes = {
        node_id: node for node_id, node in anchorable_nodes.items()
        if node_id not in cue_nodes and event_status_allowed(node, None)
    }
    scores: Dict[str, Dict[str, Any]] = {}

    for item in (*stimulus.concepts, *stimulus.actors):
        node_id = str(item.get("node_id") or item.get("id") or "")
        if node_id in unqualified_nodes:
            scores[node_id] = {"node_id": node_id, "score": 1.0, "method": "explicit_id"}

    event_evidence: Dict[str, List[Dict[str, Any]]] = {}
    cue_evidence: Dict[str, List[Dict[str, Any]]] = {}
    for event in stimulus.events:
        node_id = str(event.get("node_id") or event.get("id") or "")
        node = anchorable_nodes.get(node_id)
        status = event.get("status")
        if node is None or node_id in cue_nodes or not event_status_allowed(node, status):
            continue
        if status is None and "features" not in event and "occurrence_id" not in event:
            scores[node_id] = {"node_id": node_id, "score": 1.0, "method": "explicit_id"}
            continue

        evidence = {
            field: str(event[field])
            for field in ("status", "actor_id", "target_id", "occurrence_id")
            if event.get(field) is not None
        }
        if "features" in event:
            evidence["features"] = dict(event["features"])
        event_evidence.setdefault(node_id, []).append(evidence)

        if node.node_type == "Event" and "features" in evidence:
            occurrence = {"node_id": node_id, **evidence}
            for cue in cues_by_event_id.get(node_id, ()):
                if situation_cue_matches(cue, occurrence):
                    cue_evidence.setdefault(cue.node_id, []).append(occurrence)

    text_tokens = _tokens(stimulus.text)
    if text_tokens:
        for node in unqualified_nodes.values():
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
    for entry_id in stimulus.context.get("entry_node_ids", ()):
        node_id = str(entry_id)
        if node_id in unqualified_nodes:
            scores[node_id] = {"node_id": node_id, "score": 1.0, "method": "context"}

    for node_id, events in event_evidence.items():
        scores[node_id] = {"node_id": node_id, "score": 1.0, "method": "event", "events": events}
    for node_id, events in cue_evidence.items():
        scores[node_id] = {"node_id": node_id, "score": 1.0, "method": "situation_cue", "events": events}

    return sorted(scores.values(), key=lambda x: (-float(x["score"]), str(x["node_id"])))[: max(0, cfg.max_entry_nodes)]


def _unit_value(value: Any, fallback: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return fallback
    return max(0.0, min(1.0, number)) if math.isfinite(number) else fallback


def _retain_active_nodes(values: Mapping[str, float], threshold: float, capacity: int) -> Dict[str, float]:
    eligible = (
        (node_id, value) for node_id, value in values.items()
        if value > 0.0 and value >= threshold
    )
    return dict(sorted(eligible, key=lambda item: (-item[1], item[0]))[:capacity])


def propagate(
    graph: SoulGraph,
    entries: Sequence[Mapping[str, Any]],
    cfg: ActivationConfig,
    *,
    attention_gains: Mapping[str, float] | None = None,
) -> Tuple[Tuple[ActivationRecord, ...], Tuple[Dict[str, Any], ...], Dict[str, Any]]:
    """Recompute each round from fixed entries and the previous round's signed inputs.

    Decay applies on each edge traversal. An inhibited source sends its reduced
    activation on the next round, including when the source falls to zero.
    """
    node_map = graph.node_map()
    outgoing = graph.outgoing()
    gains = attention_gains or {}
    threshold = _unit_value(cfg.activation_threshold, 0.08)
    default_decay = _unit_value(cfg.default_decay, 0.82)
    capacity = max(0, cfg.max_active_nodes)
    blocked_nodes = {
        node.node_id
        for node in graph.nodes
        if not cfg.include_hypothesized and node.origin == "hypothesized_innate"
    }
    event_nodes = {node.node_id for node in graph.nodes if "event_statuses" in node.properties}
    cue_nodes = {node.node_id for node in graph.nodes if "situation_cue" in node.properties}

    seed_scores: Dict[str, float] = {}
    entry_reasons: Dict[str, Dict[str, Any]] = {}
    for entry in entries:
        node_id = str(entry.get("node_id", ""))
        node = node_map.get(node_id)
        if node is None or node_id in blocked_nodes or node.properties.get("propagation_only") is True:
            continue
        if node_id in cue_nodes:
            events = entry.get("events")
            if entry.get("method") != "situation_cue" or not isinstance(events, (list, tuple)):
                continue
            for event in events:
                if not isinstance(event, Mapping) or not situation_cue_matches(node, event):
                    continue
                event_id = str(event.get("node_id") or event.get("id"))
                source = node_map.get(event_id)
                if (
                    source is not None
                    and source.node_type == "Event"
                    and event_id not in blocked_nodes
                    and source.properties.get("propagation_only") is not True
                    and event_status_allowed(source, event.get("status"))
                ):
                    break
            else:
                continue
        elif node_id in event_nodes:
            events = entry.get("events")
            if entry.get("method") != "event" or not isinstance(events, (list, tuple)):
                continue
            if not any(
                isinstance(event, Mapping) and event_status_allowed(node, event.get("status"))
                for event in events
            ):
                continue
        score = _unit_value(entry.get("score", 1.0), 0.0)
        if score > seed_scores.get(node_id, 0.0):
            seed_scores[node_id] = score
            entry_reasons[node_id] = {**entry, "kind": "entry", "score": score}

    seeds = _retain_active_nodes(seed_scores, threshold, capacity)
    blocked_nodes.update((event_nodes | cue_nodes).difference(seeds))
    activation = seeds
    depth = dict.fromkeys(seeds, 0)
    sources = {node_id: {node_id} for node_id in seeds}
    reasons = {node_id: [entry_reasons[node_id]] for node_id in seeds}
    paths: List[Dict[str, Any]] = []
    steps = 0
    converged = not seeds

    for step in range(1, max(0, cfg.max_steps) + 1):
        if converged:
            break
        steps = step
        inputs: Dict[str, List[Tuple[SoulEdge, str, float]]] = {}
        for source_id in sorted(activation):
            for edge in outgoing.get(source_id, ()):
                if edge.predicate not in CAUSAL_PREDICATES or edge.target in blocked_nodes:
                    continue
                if not cfg.include_hypothesized and edge.qualifiers.get("hypothesis") is True:
                    continue
                decay = _unit_value(edge.qualifiers.get("decay"), default_decay)
                edge_threshold = _unit_value(edge.qualifiers.get("activation_threshold"), threshold)
                magnitude = activation[source_id] * edge.strength * decay * gains.get(edge.target, 1.0)
                if magnitude <= 0.0 or magnitude < edge_threshold:
                    continue
                if edge.predicate == "triggers_reappraisal_of" and node_map[source_id].node_type == "IntellectualRule":
                    operation, contribution = "reappraisal", -magnitude
                elif edge.predicate in CAUSAL_NEGATIVE:
                    operation, contribution = "inhibition", -magnitude
                else:
                    operation, contribution = "activation", magnitude
                inputs.setdefault(edge.target, []).append((edge, operation, contribution))

        totals = dict(seeds)
        for target_id, incoming in inputs.items():
            totals[target_id] = math.fsum((seeds.get(target_id, 0.0), *(value for _, _, value in incoming)))
        bounded = {node_id: max(0.0, min(1.0, total)) for node_id, total in totals.items()}
        next_activation = _retain_active_nodes(bounded, threshold, capacity)
        next_sources = {node_id: {node_id} if node_id in seeds else set() for node_id in next_activation}
        for node_id in next_activation:
            depth.setdefault(node_id, step)

        for target_id in sorted(inputs):
            for edge, operation, contribution in inputs[target_id]:
                # Measure this edge's effect on the clamped score with all other
                # inputs held fixed, before the threshold and capacity decisions.
                without_edge = max(0.0, min(1.0, totals[target_id] - contribution))
                effect = bounded[target_id] - without_edge
                if abs(effect) < 1e-12:
                    effect = 0.0
                source_roots = sources[edge.source]
                retained = target_id in next_activation
                if retained and effect:
                    next_sources[target_id].update(source_roots)
                path = {
                    "source": edge.source,
                    "predicate": edge.predicate,
                    "target": target_id,
                    "contribution": contribution,
                    "step": step,
                    "edge_id": edge.edge_id,
                    "operation": operation,
                    "effective_contribution": effect,
                    "source_activation": activation[edge.source],
                    "source_roots": sorted(source_roots),
                    "target_activation": bounded[target_id],
                    "target_retained": retained,
                }
                if target_id in gains:
                    path["focus_gain"] = gains[target_id]
                if edge.qualifiers.get("hypothesis") is True:
                    path["hypothesis"] = True
                    path.update({
                        key: edge.qualifiers[key]
                        for key in ("source_model", "rule_id", "rule_version")
                        if key in edge.qualifiers
                    })
                paths.append(path)
                reasons.setdefault(target_id, []).append({"kind": "propagation", **path})

        converged = next_activation == activation and next_sources == sources
        activation, sources = next_activation, next_sources

    records = tuple(
        ActivationRecord(
            node_id=nid,
            activation=value,
            depth=depth.get(nid, 0),
            sources=tuple(sorted(sources.get(nid, ()))),
            reasons=tuple(reasons.get(nid, ())),
        )
        for nid, value in activation.items()
    )
    trace = {
        "entry_count": len(entries),
        "accepted_entry_count": len(seeds),
        "active_count": len(records),
        "max_steps": cfg.max_steps,
        "steps": steps,
        "converged": converged,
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


def derive_appraisals(graph: SoulGraph, active_nodes: Sequence[ActivationRecord]) -> Tuple[Dict[str, Any], ...]:
    """Read the subject's activated evaluations and preserve their supporting roots."""
    node_map = graph.node_map()
    appraisals = []
    for record in active_nodes:
        node = node_map[record.node_id]
        declared = node.properties.get("appraisal")
        if node.node_type != "InterpretationPattern" or not isinstance(declared, Mapping):
            continue
        dimensions = {
            name: {"value": float(value), "weighted_value": record.activation * value}
            for name, value in declared.items()
            if type(value) in (int, float) and -1 <= value <= 1
        }
        if dimensions:
            appraisals.append({
                "node_id": node.node_id,
                "label": node.label,
                "activation": record.activation,
                "dimensions": dimensions,
                "source_ids": record.sources,
            })
    return tuple(appraisals)


def derive_affect(graph: SoulGraph, active_nodes: Sequence[ActivationRecord]) -> Dict[str, float]:
    node_map = graph.node_map()
    dims = dict.fromkeys(AFFECT_DIMENSIONS, 0.0)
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


def integrate_tendencies(
    graph: SoulGraph,
    active_nodes: Sequence[ActivationRecord],
    tendencies: Sequence[Mapping[str, Any]],
) -> Dict[str, Any] | None:
    """Resolve the two strongest tendencies when an active layer-5 rule matches."""
    if len(tendencies) < 2:
        return None

    primary, secondary = tendencies[:2]
    if not 0 < secondary["score"] < primary["score"]:
        return None

    node_map = graph.node_map()
    for record in active_nodes:
        node = node_map[record.node_id]
        layers = node.properties.get("processing_layers")
        if node.node_type != "IntellectualRule" or not isinstance(layers, tuple) or 5 not in layers:
            continue
        rule = node.properties.get("integration")
        if not isinstance(rule, Mapping):
            continue
        if rule.get("primary") != primary["tendency"] or rule.get("secondary") != secondary["tendency"]:
            continue
        outcome = rule.get("outcome")
        if isinstance(outcome, str) and outcome:
            return {
                "tendency": outcome,
                "label": rule.get("label") or outcome,
                "rule_node_id": node.node_id,
                "rule_activation": record.activation,
                "primary": dict(primary),
                "secondary": dict(secondary),
            }
    return None


def run_activation(snapshot: SoulSnapshot, stimulus: Stimulus, cfg: ActivationConfig) -> ReactionState:
    graph = snapshot.graph
    profile = normalize_inner_profile(graph.metadata.get("inner_profile", {}))
    focus = resolve_focus(profile, stimulus.context)
    entries = anchor_stimulus(graph, stimulus, cfg)
    active_nodes, active_paths, propagation_trace = propagate(
        graph, entries, cfg, attention_gains=focus_gains(graph, focus),
    )
    interpretations = derive_interpretations(graph, active_nodes)
    appraisals = derive_appraisals(graph, active_nodes)
    affective_state = derive_affect(graph, active_nodes)
    tendencies = derive_reaction_tendencies(graph, active_nodes)
    intentions = derive_intentions(tendencies)
    integrated_response = integrate_tendencies(graph, active_nodes, tendencies)
    inner_state = describe_inner_state(graph, profile, focus, active_nodes, appraisals)
    response_timing = estimate_response_timing(
        tendencies, graph.metadata.get("response_profile", {}), stimulus.context.get("response_context", {}),
    )
    trace = {
        "entries": entries,
        "propagation": propagation_trace,
        "stimulus_text": stimulus.text,
        "reported_events": stimulus.events,
        "snapshot_immutable": True,
    }
    if response_timing is not None and "assessment_timing_sources" in graph.metadata:
        trace["assessment_timing_sources"] = graph.metadata["assessment_timing_sources"]
    return ReactionState(
        snapshot_id=snapshot.snapshot_id,
        interpretations=interpretations,
        active_nodes=active_nodes,
        active_paths=active_paths,
        affective_state=affective_state,
        intentions=intentions,
        reaction_tendencies=tendencies,
        trace=trace,
        integrated_response=integrated_response,
        appraisals=appraisals,
        inner_state=inner_state,
        response_timing=response_timing,
    )
