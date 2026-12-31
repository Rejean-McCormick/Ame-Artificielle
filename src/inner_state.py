"""Nine simultaneous local states with separate home and attention focus."""

from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

from .models import ActivationRecord, SoulGraph, SoulNode


AFFECT_DIMENSIONS = (
    "valence",
    "arousal",
    "approach_avoidance",
    "attachment_activation",
    "threat_activation",
    "loss_activation",
    "anger_activation",
)
_LEVELS = range(1, 10)
_LEVEL_IDS = {str(number): number for number in _LEVELS}
_BODY_REGIONS = ("cerveau", "front", "gorge haute", "poitrine haute", "cœur", "plexus", "ventre", "bassin", "racine")
_COGNITIVE_TYPES = {"InterpretationPattern", "Belief", "Association", "IntellectualRule"}
_FOCUS_GAIN = 1.35
_DEFAULT_AWARENESS = 0.25
_CONSCIOUS_THRESHOLD = 0.60


def _level_number(value: Any, name: str) -> int:
    if type(value) is not int or value not in _LEVELS:
        raise ValueError(f"{name} must be an integer between 1 and 9")
    return value


def _bounded_value(value: Any, minimum: float, name: str) -> float:
    if type(value) not in (int, float) or not minimum <= value <= 1:
        raise ValueError(f"{name} must be a finite number between {minimum:g} and 1")
    return float(value)


def normalize_inner_profile(value: Mapping[str, Any]) -> dict[str, Any]:
    """Validate an explicit inner profile and canonicalize its level keys."""
    if not isinstance(value, Mapping) or set(value) - {"home_level", "levels"}:
        raise ValueError("inner profile must be a mapping of home_level and levels")

    profile: dict[str, Any] = {}
    if "home_level" in value:
        profile["home_level"] = _level_number(value["home_level"], "home_level")
    if "levels" not in value:
        return profile
    if not isinstance(value["levels"], Mapping):
        raise ValueError("inner profile levels must be a mapping")

    levels = {}
    for key, level in value["levels"].items():
        if isinstance(key, str) and key in _LEVEL_IDS:
            level_id = key
        else:
            level_id = str(_level_number(key, "level key"))
        if level_id in levels:
            raise ValueError(f"duplicate inner profile level: {level_id}")
        if not isinstance(level, Mapping) or set(level) - {"baseline_activation", "awareness", "affect"}:
            raise ValueError(f"inner profile level {level_id} must contain only baseline_activation, awareness or affect")

        validated: dict[str, Any] = {}
        for name in ("baseline_activation", "awareness"):
            if name in level:
                validated[name] = _bounded_value(level[name], 0, f"level {level_id} {name}")
        if "affect" in level:
            affect = level["affect"]
            if not isinstance(affect, Mapping) or set(affect) - set(AFFECT_DIMENSIONS):
                raise ValueError(f"level {level_id} affect must contain known affect dimensions")
            validated["affect"] = {
                name: _bounded_value(value, -1, f"level {level_id} affect {name}")
                for name, value in affect.items()
            }
        levels[level_id] = validated

    profile["levels"] = levels
    return profile


def resolve_focus(profile: Mapping[str, Any], context: Mapping[str, Any]) -> int | None:
    """Use a turn-local focus when supplied, otherwise use the configured home."""
    explicit = context.get("focus_level")
    if explicit is not None:
        return _level_number(explicit, "focus_level")
    if "home_level" in profile:
        return _level_number(profile["home_level"], "home_level")
    return None


def _node_levels(node: SoulNode) -> tuple[int, ...]:
    declared = node.properties.get("processing_layers")
    if not isinstance(declared, (list, tuple)):
        return ()
    return tuple(sorted({level for level in declared if type(level) is int and level in _LEVELS}))


def focus_gains(graph: SoulGraph, focus_level: int | None) -> Mapping[str, float]:
    """Return one incoming gain per matching cognitive node."""
    if focus_level is None:
        return {}
    focus = _level_number(focus_level, "focus_level")
    return {
        node.node_id: _FOCUS_GAIN
        for node in graph.nodes
        if node.node_type in _COGNITIVE_TYPES and focus in _node_levels(node)
    }


def _local_affect(contributors: Sequence[tuple[Any, float]]) -> dict[str, float]:
    values: dict[str, list[tuple[float, float]]] = {name: [] for name in AFFECT_DIMENSIONS}
    for affect, weight in contributors:
        if weight <= 0 or not isinstance(affect, Mapping):
            continue
        for name, raw in affect.items():
            if name not in values:
                continue
            try:
                value = float(raw)
            except (OverflowError, TypeError, ValueError):
                continue
            if math.isfinite(value):
                values[name].append((max(-1.0, min(1.0, value)), weight))

    return {
        name: (math.fsum(value * weight for value, weight in items) / math.fsum(weight for _, weight in items))
        if items else 0.0
        for name, items in values.items()
    }


def describe_inner_state(
    graph: SoulGraph,
    profile: Mapping[str, Any],
    focus_level: int | None,
    active_nodes: Sequence[ActivationRecord],
    appraisals: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Describe local activation, awareness and affect for all nine levels.

    A node's activation is divided equally among its unique level tags. Each
    tagged level retains the node and appraisal references. Baseline and node
    affect values are averaged per dimension, weighted by carried activation.
    """
    normalized = normalize_inner_profile(profile)
    home = normalized.get("home_level")
    focus = _level_number(focus_level, "focus_level") if focus_level is not None else None
    settings = normalized.get("levels", {})
    node_map = graph.node_map()
    appraisal_ids = {appraisal.get("node_id") for appraisal in appraisals}
    evidence: dict[int, list[tuple[SoulNode, float]]] = {level: [] for level in _LEVELS}

    for record in active_nodes:
        node = node_map.get(record.node_id)
        if node is None or not math.isfinite(record.activation) or record.activation <= 0:
            continue
        tags = _node_levels(node)
        for level in tags:
            evidence[level].append((node, record.activation / len(tags)))

    rows = []
    conscious_levels = []
    for level in _LEVELS:
        local = settings.get(str(level), {})
        baseline = local.get("baseline_activation", 0.0)
        level_evidence = evidence[level]
        activation = min(1.0, math.fsum([baseline, *(share for _, share in level_evidence)]))
        awareness = 1.0 if focus == level else local.get("awareness", _DEFAULT_AWARENESS)
        conscious = awareness >= _CONSCIOUS_THRESHOLD and activation > 0
        if conscious:
            conscious_levels.append(level)

        ids = {node.node_id for node, _ in level_evidence}
        contributors = [(local.get("affect"), baseline)]
        contributors.extend((node.properties.get("affect"), share) for node, share in level_evidence)
        rows.append({
            "level": level,
            "region": _BODY_REGIONS[level - 1],
            "activation": activation,
            "awareness": awareness,
            "conscious": conscious,
            "affect": _local_affect(contributors),
            "active_nodes": sorted(ids),
            "appraisal_ids": sorted(ids & appraisal_ids),
        })

    return {"home_level": home, "focus_level": focus, "levels": rows, "conscious_levels": conscious_levels}
