"""Derived views of Soul Graphs and simulated reactions."""
from __future__ import annotations

import math
from statistics import fmean, pvariance
from typing import Any, Dict, Mapping, Sequence

from .models import ReactionState, SoulGraph

TraitVector = Dict[str, float]


def project_traits(graph: SoulGraph, *, include_hypothesized: bool = True) -> TraitVector:
    """Aggregate explicit node ``trait_weights`` into a normalized [-1, 1] view."""
    totals: Dict[str, float] = {}
    weights: Dict[str, float] = {}
    for node in graph.nodes:
        if not include_hypothesized and node.origin == "hypothesized_innate":
            continue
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


def project_behavioral_signature(
    reactions: Mapping[str, ReactionState | Mapping[str, Any]],
) -> Dict[str, Any]:
    """Summarize one snapshot's simulated tendency scores over named scenarios.

    Serialized values have the shape of ``Engine.react(...)["reaction_state"]``.
    Every supplied scenario contributes once, with zero for each absent tendency.
    Dispersion uses the population of supplied scenarios. A dominant tendency
    requires a unique, positive maximum in that scenario.
    """
    if not reactions:
        raise ValueError("a behavioral signature requires at least one scenario")

    snapshot_id = None
    scores_by_scenario: Dict[str, Dict[str, float]] = {}
    integrated_by_scenario: Dict[str, str] = {}
    tendency_names: set[str] = set()
    for scenario_id, reaction in reactions.items():
        if not isinstance(scenario_id, str) or not scenario_id.strip():
            raise ValueError("scenario names must be nonempty strings")
        if isinstance(reaction, ReactionState):
            reaction_id, tendencies = reaction.snapshot_id, reaction.reaction_tendencies
            integration = reaction.integrated_response
        elif isinstance(reaction, Mapping):
            reaction_id, tendencies = reaction.get("snapshot_id"), reaction.get("reaction_tendencies")
            integration = reaction.get("integrated_response")
        else:
            raise TypeError(f"scenario {scenario_id!r} requires a reaction state")
        if not isinstance(reaction_id, str) or not reaction_id.strip():
            raise ValueError(f"scenario {scenario_id!r} has no valid snapshot ID")
        if snapshot_id is None:
            snapshot_id = reaction_id
        elif reaction_id != snapshot_id:
            raise ValueError("all reactions must refer to the same snapshot ID")
        if not isinstance(tendencies, Sequence) or isinstance(tendencies, (str, bytes)):
            raise ValueError(f"scenario {scenario_id!r} requires a sequence of reaction tendencies")

        scores: Dict[str, float] = {}
        for tendency in tendencies:
            if not isinstance(tendency, Mapping):
                raise ValueError(f"scenario {scenario_id!r} has an invalid reaction tendency")
            name, score = tendency.get("tendency"), tendency.get("score")
            if not isinstance(name, str) or not name.strip() or name in scores:
                raise ValueError(f"scenario {scenario_id!r} requires distinct, nonempty tendency names")
            if not isinstance(score, (int, float)) or isinstance(score, bool) or not 0.0 <= score <= 1.0:
                raise ValueError(f"scenario {scenario_id!r} requires a score from zero to one for {name!r}")
            scores[name] = float(score)
        scores_by_scenario[scenario_id] = scores
        if isinstance(integration, Mapping):
            integrated_tendency = integration.get("tendency")
            if isinstance(integrated_tendency, str) and integrated_tendency:
                integrated_by_scenario[scenario_id] = integrated_tendency
        tendency_names.update(scores)

    names = sorted(tendency_names)
    dominant_counts = dict.fromkeys(names, 0)
    scenarios = []
    for scenario_id, scores in scores_by_scenario.items():
        highest = max(scores.values(), default=0.0)
        leaders = [name for name, score in scores.items() if score == highest and score > 0.0]
        dominant = leaders[0] if len(leaders) == 1 else None
        if dominant is not None:
            dominant_counts[dominant] += 1
        scenario = {
            "scenario_id": scenario_id,
            "tendency_scores": {name: scores.get(name, 0.0) for name in names},
            "dominant_tendency": dominant,
        }
        if scenario_id in integrated_by_scenario:
            scenario["integrated_tendency"] = integrated_by_scenario[scenario_id]
        scenarios.append(scenario)

    summaries = {}
    for name in names:
        values = [scores.get(name, 0.0) for scores in scores_by_scenario.values()]
        variance = pvariance(values)
        summaries[name] = {
            "count": len(values),
            "present_count": sum(name in scores for scores in scores_by_scenario.values()),
            "mean": fmean(values),
            "variance": variance,
            "stddev": math.sqrt(variance),
            "min": min(values),
            "max": max(values),
        }
    return {
        "snapshot_id": snapshot_id,
        "scenario_count": len(scenarios),
        "scenarios": scenarios,
        "tendencies": summaries,
        "dominant_counts": dominant_counts,
    }
