"""Import scored personality reports and optionally apply an explicit timing mapping."""

from __future__ import annotations

from datetime import date
from typing import Any, Mapping

from .models import SoulSnapshot
from .response_timing import normalize_response_profile
from .soul_graph import content_id, make_graph, make_snapshot


_COMMON_DOMAINS = {name: name for name in ("extraversion", "agreeableness", "conscientiousness")}
_REPORT_NAMES = {
    "bfi-2": {
        **_COMMON_DOMAINS,
        "open_mindedness": "openness",
        "negative_emotionality": "negative_emotionality",
    },
    "ipip-neo-120": {
        **_COMMON_DOMAINS,
        "openness_to_experience": "openness",
        "neuroticism": "negative_emotionality",
        "cautiousness": "cautiousness",
    },
}
_SCALE_BOUNDS = {
    "bfi-2": {"mean_1_5": (1, 5)},
    "ipip-neo-120": {"raw_sum_1_5": (24, 120), "percentile_0_100": (0, 100)},
}
_REPORT_FIELDS = {"person_id", "instrument", "assessed_on", "report_ref", "scale", "scores"}
_TIMING_FIELDS = {"instrument", "scale", "mapping_ref", "parameters"}


def _require_fields(
    value: Mapping[str, Any], fields: set[str], name: str, *, optional: tuple[str, ...] = (),
) -> None:
    if not isinstance(value, Mapping) or fields - value.keys() or value.keys() - fields - set(optional):
        raise ValueError(f"{name} requires {', '.join(sorted(fields))} with only supported optional fields")


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonempty string")
    return value.strip()


def _iso_date(value: Any, name: str) -> date:
    text = _text(value, name)
    try:
        parsed = date.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"{name} must be a calendar date in YYYY-MM-DD format") from exc
    if parsed.isoformat() != text:
        raise ValueError(f"{name} must be a calendar date in YYYY-MM-DD format")
    return parsed


def read_personality_report(report: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a scored report and retain raw and scale-local unit scores."""
    _require_fields(report, _REPORT_FIELDS, "personality report", optional=("norm_ref",))
    instrument = _text(report["instrument"], "instrument")
    scale = _text(report["scale"], "scale")
    if instrument not in _SCALE_BOUNDS or scale not in _SCALE_BOUNDS[instrument]:
        raise ValueError(f"unsupported instrument or scale: {instrument} / {scale}")

    record = {
        "bridge_version": 1,
        "person_id": _text(report["person_id"], "person_id"),
        "instrument": instrument,
        "assessed_on": _iso_date(report["assessed_on"], "assessed_on").isoformat(),
        "report_ref": _text(report["report_ref"], "report_ref"),
        "scale": scale,
    }
    if scale == "percentile_0_100":
        record["norm_ref"] = _text(report.get("norm_ref"), "norm_ref")
    elif "norm_ref" in report:
        raise ValueError("norm_ref is only applicable to percentile scores")

    names = _REPORT_NAMES[instrument]
    scores = report["scores"]
    if not isinstance(scores, Mapping) or not scores or scores.keys() - names.keys():
        raise ValueError(f"scores must name at least one supported measure: {', '.join(names)}")
    normalized = {}
    for name, score in scores.items():
        low, high = _SCALE_BOUNDS[instrument][scale]
        if scale == "raw_sum_1_5" and name == "cautiousness":
            low, high = 4, 20
        if type(score) not in (int, float) or not low <= score <= high:
            raise ValueError(f"{name} score must be between {low} and {high} on {scale}")
        if scale == "raw_sum_1_5" and score % 1:
            raise ValueError(f"{name} score must be an integer sum on {scale}")
        normalized[names[name]] = (score - low) / (high - low)

    record["raw_scores"] = dict(scores)
    record["normalized_scores"] = normalized
    return {"assessment_id": content_id("soul:personality-assessment", record), **record}


def _apply_timing_mapping(
    metadata: dict[str, Any], assessment: Mapping[str, Any], mapping: Mapping[str, Any],
) -> None:
    _require_fields(mapping, _TIMING_FIELDS, "timing mapping", optional=("norm_ref",))
    for field in ("instrument", "scale", "norm_ref"):
        if mapping.get(field) != assessment.get(field):
            raise ValueError(f"timing mapping {field} must match the report")
    mapping_ref = _text(mapping["mapping_ref"], "mapping_ref")
    parameters = mapping["parameters"]
    if not isinstance(parameters, Mapping) or not parameters or parameters.keys() - {
        "deliberation", "competition_sensitivity",
    }:
        raise ValueError("timing mapping parameters must name deliberation or competition_sensitivity")

    response = normalize_response_profile(metadata.get("response_profile", {}))
    sources = dict(metadata.get("assessment_timing_sources", {}))
    scores = assessment["normalized_scores"]
    for parameter, rule in parameters.items():
        _require_fields(rule, {"score", "at_min", "at_max"}, f"timing rule for {parameter}")
        score = _text(rule["score"], "timing score")
        if score not in scores:
            raise ValueError(f"timing score {score!r} is missing from the report")
        low = normalize_response_profile({parameter: rule["at_min"]})[parameter]
        high = normalize_response_profile({parameter: rule["at_max"]})[parameter]
        response[parameter] = low + (high - low) * scores[score]
        sources[parameter] = {"assessment_id": assessment["assessment_id"], "mapping_ref": mapping_ref, **rule}

    metadata["response_profile"] = response
    metadata["assessment_timing_sources"] = sources


def import_personality_assessment(
    snapshot: SoulSnapshot,
    report: Mapping[str, Any],
    *,
    timing_mapping: Mapping[str, Any] | None = None,
) -> SoulSnapshot:
    """Attach report evidence to a derived snapshot, with an optional timing rule."""
    assessment = read_personality_report(report)
    if assessment["person_id"] != snapshot.person_id:
        raise ValueError("personality report person_id must match the snapshot")
    if "as_of" in snapshot.valid_during:
        as_of = _iso_date(snapshot.valid_during["as_of"], "snapshot as_of")
        if assessment["assessed_on"] > as_of.isoformat():
            raise ValueError("personality report assessed_on exceeds the snapshot as_of date")

    metadata = dict(snapshot.graph.metadata)
    reports = dict(metadata.get("personality_assessments", {}))
    reports[assessment["assessment_id"]] = assessment
    metadata["personality_assessments"] = reports
    if timing_mapping is not None:
        _apply_timing_mapping(metadata, assessment, timing_mapping)
    if metadata == snapshot.graph.metadata:
        return snapshot

    graph = make_graph(snapshot.graph.nodes, snapshot.graph.edges, metadata=metadata)
    return make_snapshot(
        person_id=snapshot.person_id,
        graph=graph,
        valid_during=snapshot.valid_during,
        source_snapshot_ref=snapshot.snapshot_id,
        projection_refs=snapshot.projection_refs,
        metadata=snapshot.metadata,
    )
