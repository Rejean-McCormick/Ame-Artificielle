import pytest

from examples.jobs_gates_platform import AGENDA, run_platform_scene
from examples.public_figures_meeting import load_example
from src.engine import ArtificialSoulEngine, EngineConfig
from src.knowledge import select_knowledge


@pytest.fixture(scope="module")
def scene():
    figures = {name: load_example(name) for name in ("jobs", "gates")}
    engine = ArtificialSoulEngine(EngineConfig(include_hypothesized=False))
    return figures, run_platform_scene(engine, figures["jobs"], figures["gates"])


def _features(turn):
    return turn["turn"]["stimulus"]["events"][0]["features"]


def test_same_opening_supports_two_options_without_choosing_one(scene):
    _, report = scene
    for name, expected in (
        ("gates", {"propose_partner_pilot", "request_compatibility_tests"}),
        ("jobs", {"protect_interface", "request_use_case_demonstration"}),
    ):
        opening = report["opening"][name]
        candidates = opening["candidates"]
        assert opening["choice"] is None
        assert opening["focus"] is None
        assert {item["tendency"] for item in candidates} == expected
        assert candidates[0]["score"] == candidates[1]["score"] > 0
        assert {key: _features(opening)[f"fact:{key}"] for key in report["opening_facts"]} == report["opening_facts"]


def test_focus_reorders_gates_choices_and_jobs_observes_the_selected_move(scene):
    _, report = scene
    gates_opening = report["opening"]["gates"]
    baseline = {item["tendency"]: item["score"] for item in gates_opening["candidates"]}
    for branch, (focus, move, reply) in zip(report["branches"], (
        (4, "propose_partner_pilot", "consider_bounded_pilot"),
        (1, "request_compatibility_tests", "set_interface_boundary"),
    ), strict=True):
        gates, jobs = branch["gates"], branch["jobs"]
        assert gates["focus"] == focus
        assert gates["turn"]["event_changes"] == []
        assert _features(gates) == _features(gates_opening)
        assert gates["choice"] == move
        winner, alternative = gates["candidates"]
        assert winner["score"] > baseline[move]
        assert alternative["score"] == baseline[alternative["tendency"]]
        paths = gates["turn"]["reaction"]["reaction_state"]["active_paths"]
        boosted = {path["target"] for path in paths if path.get("focus_gain", 1) > 1}
        assert boosted
        assert {path["target"] for path in paths if path["source"] in boosted} == set(winner["evidence_nodes"])

        assert jobs["focus"] is None
        assert jobs["choice"] == reply
        assert _features(jobs) == {**_features(report["opening"]["jobs"]),
                                   "fact:phase": "reply", "interlocutor_move": move}
        assert jobs["turn"]["event_changes"][0]["features"]["interlocutor_move"] == {"before": None, "after": move}

    control = report["jobs_without_relay"]
    assert control["focus"] is None
    assert control["candidates"] == []
    assert _features(control) == {**_features(report["branches"][0]["jobs"]), "interlocutor_move": None}


def test_all_active_candidates_cite_only_their_own_pre_cutoff_kristal(scene):
    figures, report = scene
    for name, figure in figures.items():
        own_claims = {
            claim["assertion_id"]: claim for claim in select_knowledge(
                figure.kristal, person_id=figure.snapshot.person_id, topics=(AGENDA,), as_of=figure.cutoff,
            )
        }
        for turn in (report["opening"][name], *(branch[name] for branch in report["branches"])):
            assert turn["kristal_id"] == figure.kristal["state_id"]
            for candidate in turn["candidates"]:
                assert candidate["references"]
                for ref in candidate["references"]:
                    assert ref == own_claims[ref["assertion_id"]]
                    assert ref["source"]["published_on"] <= report["cutoff"]


def test_timing_tracks_competing_options_for_the_same_profile(scene):
    figures, report = scene
    engine = ArtificialSoulEngine(EngineConfig(include_hypothesized=False))
    jobs = figures["jobs"]
    focused, _ = jobs.advance_discussion(
        engine, engine.start_scene(snapshot=jobs.snapshot),
        occurrence_id="timing-comparison", agenda=AGENDA, interlocutor_id=figures["gates"].snapshot.person_id,
        focus_level=2, observations=report["opening_facts"], response_context=report["response_context"],
    )
    opening = report["opening"]["jobs"]
    tied = opening["response_timing"]
    assert opening["choice"] is None
    assert tied == opening["turn"]["reaction"]["reaction_state"]["response_timing"]
    focused_timing = focused.latest.reaction["reaction_state"]["response_timing"]
    sole = report["branches"][0]["jobs"]["response_timing"]
    assert tied["competition"] == 1.0
    assert 0.0 < focused_timing["competition"] < tied["competition"]
    assert sole["competition"] == 0.0
    assert tied["delay_seconds"] > focused_timing["delay_seconds"] > sole["delay_seconds"]
    assert report["jobs_without_relay"]["response_timing"] is None


def test_response_context_reaches_each_turn_without_reordering_options(scene):
    figures, baseline = scene
    engine = ArtificialSoulEngine(EngineConfig(include_hypothesized=False))
    context = {"urgency": 0.8, "complexity": 0.2}
    adjusted = run_platform_scene(engine, figures["jobs"], figures["gates"], response_context=context)
    assert adjusted["response_context"] == context

    def response_turns(report):
        return [*report["opening"].values(), *(turn for branch in report["branches"] for turn in branch.values())]

    for before, after in zip(response_turns(baseline), response_turns(adjusted), strict=True):
        assert after["choice"] == before["choice"]
        assert after["candidates"] == before["candidates"]
        timing = after["response_timing"]
        assert {key: timing[key] for key in context} == context
        assert timing["delay_seconds"] != before["response_timing"]["delay_seconds"]
    assert adjusted["jobs_without_relay"]["response_timing"] is None
