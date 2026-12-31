import json

import pytest

from src.engine import ArtificialSoulEngine
from src.models import SoulEdge, SoulNode, SoulSnapshot
from src.personality_assessment import import_personality_assessment, read_personality_report


def _report(**changes):
    return {
        "person_id": "person:fictional",
        "instrument": "bfi-2",
        "assessed_on": "2025-04-30",
        "report_ref": "report:fictional-bfi",
        "scale": "mean_1_5",
        "scores": {"extraversion": 3, "conscientiousness": 2, "open_mindedness": 5, "negative_emotionality": 1},
        **changes,
    }


def _ipip_report(**changes):
    return _report(**{
        "instrument": "ipip-neo-120",
        "report_ref": "report:fictional-ipip",
        "scale": "raw_sum_1_5",
        "scores": {"openness_to_experience": 72, "neuroticism": 24, "conscientiousness": 120, "cautiousness": 8},
        **changes,
    })


def _timing_mapping(**changes):
    return {
        "instrument": "ipip-neo-120",
        "scale": "raw_sum_1_5",
        "mapping_ref": "mapping:fictional-cautiousness-v1",
        "parameters": {"deliberation": {"score": "cautiousness", "at_min": 0.25, "at_max": 0.75}},
        **changes,
    }


def _snapshot(engine):
    return engine.build_snapshot(
        person_id="person:fictional",
        nodes=[
            SoulNode("concept:cue", "Concept"),
            SoulNode("reaction:inspect", "ReactionPattern", properties={"tendency": "inspect"}),
        ],
        edges=[SoulEdge("cue-inspect", "concept:cue", "activates", "reaction:inspect")],
        source_snapshot_ref="snapshot:prior-biography",
        valid_during={"as_of": "2025-06-11"},
        metadata={"record_type": "fictional"},
        response_profile={"deliberation": 0.65, "competition_sensitivity": 0.4},
    )


def _react(engine, snapshot):
    return engine.react(
        snapshot=snapshot, stimulus={"concepts": [{"node_id": "concept:cue"}]}, render=False,
    )["reaction_state"]


def test_bfi_import_keeps_raw_names_provenance_and_missing_dimensions():
    report = _report()
    result = read_personality_report(report)

    assert result["raw_scores"] == report["scores"]
    assert result["normalized_scores"] == {
        "extraversion": 0.5, "conscientiousness": 0.25, "openness": 1.0, "negative_emotionality": 0.0,
    }
    for key in ("person_id", "instrument", "assessed_on", "report_ref", "scale"):
        assert result[key] == report[key]
    assert result["assessment_id"] == read_personality_report(_report())["assessment_id"]
    report["scores"]["extraversion"] = 5
    assert result["raw_scores"]["extraversion"] == 3


def test_ipip_raw_sums_and_percentiles_use_their_declared_scales():
    raw = read_personality_report(_ipip_report())
    percentile = read_personality_report(_ipip_report(
        report_ref="report:fictional-ipip-percentiles", scale="percentile_0_100",
        norm_ref="norm:fictional-group", scores={"openness_to_experience": 60, "cautiousness": 80},
    ))

    assert raw["normalized_scores"] == {
        "openness": 0.5, "negative_emotionality": 0.0, "conscientiousness": 1.0, "cautiousness": 0.25,
    }
    assert percentile["raw_scores"] == {"openness_to_experience": 60, "cautiousness": 80}
    assert percentile["normalized_scores"] == {"openness": 0.6, "cautiousness": 0.8}
    assert percentile["norm_ref"] == "norm:fictional-group"
    assert raw["assessment_id"] != percentile["assessment_id"]


@pytest.mark.parametrize("report", [
    _report(scale="percentile_0_100"),
    _report(scores={"cautiousness": 3}),
    _report(scores={"extraversion": True}),
    _report(scores={"open_mindedness": float("nan")}),
    _report(scores={"agreeableness": 5.01}),
    _report(scores={}),
    _report(assessed_on="2025-02-30"),
    _ipip_report(scores={"conscientiousness": 23}),
    _ipip_report(scores={"cautiousness": 21}),
    _ipip_report(scores={"cautiousness": 8.5}),
    _ipip_report(scale="percentile_0_100", scores={"cautiousness": 80}),
])
def test_invalid_or_unscoped_report_is_rejected(report):
    with pytest.raises(ValueError):
        read_personality_report(report)


def test_import_only_preserves_reactions_lineage_and_native_snapshot_round_trip():
    engine = ArtificialSoulEngine()
    snapshot = _snapshot(engine)
    original = snapshot.to_dict()
    baseline = _react(engine, snapshot)
    report = _report()
    assessment = read_personality_report(report)

    updated = import_personality_assessment(snapshot, report)
    restored = SoulSnapshot.from_dict(json.loads(json.dumps(updated.to_dict())))
    repeated = import_personality_assessment(restored, report)
    reaction = _react(engine, restored)

    saved = restored.to_dict()["graph"]["metadata"]["personality_assessments"]
    assert saved == {assessment["assessment_id"]: assessment}
    assert restored.snapshot_id != snapshot.snapshot_id
    assert restored.source_snapshot_ref == snapshot.snapshot_id
    assert restored.valid_during == snapshot.valid_during
    assert restored.metadata["record_type"] == "fictional"
    assert restored.graph.nodes == snapshot.graph.nodes
    assert restored.graph.edges == snapshot.graph.edges
    assert reaction["reaction_tendencies"] == baseline["reaction_tendencies"]
    assert reaction["response_timing"] == baseline["response_timing"]
    assert repeated.to_dict() == restored.to_dict()
    assert snapshot.to_dict() == original


def test_import_retains_separate_reports_for_the_same_person():
    snapshot = _snapshot(ArtificialSoulEngine())
    earlier, later = _report(), _ipip_report(assessed_on="2025-05-15")
    first = import_personality_assessment(snapshot, earlier)
    second = import_personality_assessment(first, later)

    records = second.graph.metadata["personality_assessments"]
    assert set(records) == {read_personality_report(report)["assessment_id"] for report in (earlier, later)}
    assert {record["instrument"] for record in records.values()} == {"bfi-2", "ipip-neo-120"}
    assert second.source_snapshot_ref == first.snapshot_id


@pytest.mark.parametrize("changes", [{"person_id": "person:other"}, {"assessed_on": "2025-06-12"}])
def test_import_rejects_a_report_about_another_person_or_after_snapshot_date(changes):
    with pytest.raises(ValueError):
        import_personality_assessment(_snapshot(ArtificialSoulEngine()), _report(**changes))


def test_explicit_timing_mapping_preserves_other_parameters_and_tracks_provenance():
    engine = ArtificialSoulEngine()
    snapshot = _snapshot(engine)
    baseline = _react(engine, snapshot)
    report = _ipip_report()
    mapping = _timing_mapping()

    updated = import_personality_assessment(snapshot, report, timing_mapping=mapping)
    result = _react(engine, updated)
    origin = updated.graph.metadata["assessment_timing_sources"]["deliberation"]

    assert updated.graph.metadata["response_profile"] == {"deliberation": 0.375, "competition_sensitivity": 0.4}
    assert origin["assessment_id"] == read_personality_report(report)["assessment_id"]
    assert origin["mapping_ref"] == mapping["mapping_ref"]
    assert result["trace"]["assessment_timing_sources"] == {"deliberation": origin}
    assert result["reaction_tendencies"] == baseline["reaction_tendencies"]
    assert result["response_timing"]["delay_seconds"] == pytest.approx(0.85)
    assert result["response_timing"]["delay_seconds"] < baseline["response_timing"]["delay_seconds"]
    assert import_personality_assessment(updated, report, timing_mapping=mapping).to_dict() == updated.to_dict()


def test_percentile_timing_mapping_requires_identical_norm_reference():
    snapshot = _snapshot(ArtificialSoulEngine())
    scale = "percentile_0_100"
    report = _ipip_report(scale=scale, norm_ref="norm:fictional-group", scores={"cautiousness": 70})

    with pytest.raises(ValueError):
        import_personality_assessment(snapshot, report, timing_mapping=_timing_mapping(scale=scale))
    with pytest.raises(ValueError):
        import_personality_assessment(
            snapshot, report, timing_mapping=_timing_mapping(scale=scale, norm_ref="norm:other-group"),
        )

    updated = import_personality_assessment(
        snapshot, report, timing_mapping=_timing_mapping(scale=scale, norm_ref=report["norm_ref"]),
    )
    assert updated.graph.metadata["response_profile"]["deliberation"] == pytest.approx(0.6)
