import json

import pytest

from examples.public_figures_meeting import FIGURES, TEMPLATES, load_example, run_meeting
from src.engine import ArtificialSoulEngine, EngineConfig
from src.knowledge import select_knowledge
from src.models import thaw
from src.public_figures import load_public_figure


def test_each_template_has_a_reproducible_separate_kristal_and_snapshot():
    templates = {name: load_example(name) for name in FIGURES}
    assert {
        "obama", "putin", "trump", "jobs", "gates", "levesque", "trudeau",
        "michael_jackson", "lady_gaga", "mandela", "de_klerk", "goodall", "attenborough",
    }.issubset(templates)
    assert len({item.snapshot.person_id for item in templates.values()}) == len(templates)
    assert len({item.kristal["state_id"] for item in templates.values()}) == len(templates)
    for item in templates.values():
        assert item.snapshot.graph.metadata["public_profile"]["knowledge_state_id"] == item.kristal["state_id"]
        assert "inner_profile" not in item.snapshot.graph.metadata

    obama, putin, trump = (templates[name] for name in ("obama", "putin", "trump"))
    assert obama.cutoff == putin.cutoff == "2015-09-28"
    assert trump.cutoff == "2025-08-18"
    with pytest.raises(ValueError):
        select_knowledge(
            thaw(obama.kristal), person_id=putin.snapshot.person_id, topics=("syria",), as_of=obama.cutoff,
        )


@pytest.mark.parametrize(
    "names, cutoff, agenda",
    [
        (("jobs", "gates"), "2007-05-29", "personal_computing"),
        (("levesque", "trudeau"), "1980-05-20", "quebec_future"),
        (("michael_jackson", "lady_gaga"), "2009-05-31", "stagecraft"),
        (("mandela", "de_klerk"), "1993-12-10", "democratic_transition"),
        (("goodall", "attenborough"), "2020-02-26", "conservation"),
    ],
)
def test_each_pair_can_address_a_shared_topic_from_its_own_corpus(names, cutoff, agenda):
    engine = ArtificialSoulEngine(EngineConfig(include_hypothesized=False))
    a, b = (load_example(name) for name in names)
    assert a.cutoff == b.cutoff == cutoff
    tendencies = []
    for figure, other in ((a, b), (b, a)):
        start = engine.start_scene(snapshot=figure.snapshot)
        scene, refs = figure.advance_discussion(
            engine, start, occurrence_id="pair-check", agenda=agenda, interlocutor_id=other.snapshot.person_id,
        )
        assert refs and all(item["source"]["published_on"] <= cutoff for item in refs)
        result = scene.latest.reaction["reaction_state"]["reaction_tendencies"]
        assert len(result) == 1
        tendencies.append(result[0]["tendency"])
    assert tendencies[0] != tendencies[1]


def test_d5_transcript_is_reserved_outside_technology_templates():
    for name in ("jobs", "gates"):
        data = json.loads((TEMPLATES / f"{name}.json").read_text(encoding="utf-8"))
        assert data["knowledge_cutoff"] == "2007-05-29"
        for item in [*data["observations"], *data["knowledge"]]:
            source = item["source"]
            assert source["published_on"] < "2007-05-30"
            assert "d5-gates-jobs-transcript" not in source["url"]


def test_meeting_uses_only_its_own_corpora_and_exchanges_observed_moves():
    engine = ArtificialSoulEngine(EngineConfig(include_hypothesized=False))
    obama, putin = load_example("obama"), load_example("putin")
    turns = run_meeting(engine, obama, putin)
    assert [turn["tendency"] for turn in turns] == [
        "propose_political_transition", "include_syrian_authorities",
        "explore_diplomatic_cooperation", "propose_un_coordination",
    ]
    by_person = {figure.snapshot.person_id: figure for figure in (obama, putin)}
    for turn in turns:
        owner = by_person[turn["person_id"]]
        assert turn["kristal_id"] == owner.kristal["state_id"]
        refs = select_knowledge(
            thaw(owner.kristal), person_id=owner.snapshot.person_id, topics=(turn["agenda"],), as_of=owner.cutoff,
        )
        assert all(item in refs and item["source"]["published_on"] <= owner.cutoff for item in turn["references"])
        assert len(turn["references"]) == (1 if turn["agenda"] == "syria" else 2)

    assert turns[0]["trace"]["reported_events"][0]["features"]["interlocutor_move"] is None
    assert turns[1]["trace"]["reported_events"][0]["features"]["interlocutor_move"] == turns[0]["tendency"]
    assert turns[2]["trace"]["reported_events"][0]["features"]["interlocutor_move"] == turns[1]["tendency"]
    common_records = [
        next(item for item in turn["references"] if item["status"] == "public_record")
        for turn in turns[2:]
    ]
    assert common_records[0]["source"] == common_records[1]["source"]
    assert common_records[0]["assertion_id"] != common_records[1]["assertion_id"]


def test_new_topic_clears_flags_from_the_previous_turn():
    engine = ArtificialSoulEngine()
    obama = load_example("obama")
    scene = engine.start_scene(snapshot=obama.snapshot)
    args = {"occurrence_id": "discussion", "interlocutor_id": "person:vladimir-putin"}
    scene, refs = obama.advance_discussion(engine, scene, agenda="syria", **args)
    assert refs and scene.latest.reaction["reaction_state"]["reaction_tendencies"]

    revised, refs = obama.advance_discussion(engine, scene, agenda="other_topic", **args)
    assert refs == ()
    assert revised.latest.reaction["reaction_state"]["reaction_tendencies"] == ()
    assert all(
        not value for key, value in revised.events[0]["features"].items()
        if key.startswith("available:")
    )
    assert scene.latest.reaction["reaction_state"]["reaction_tendencies"]


def test_knowledge_alone_does_not_trigger_a_response_to_an_unheard_proposal():
    engine = ArtificialSoulEngine()
    obama = load_example("obama")
    args = {"occurrence_id": "discussion", "agenda": "deescalation", "interlocutor_id": "person:vladimir-putin"}
    scene = engine.start_scene(snapshot=obama.snapshot)

    before_reply, refs = obama.advance_discussion(engine, scene, **args)
    assert refs
    assert before_reply.latest.reaction["reaction_state"]["reaction_tendencies"] == ()

    after_reply, _ = obama.advance_discussion(
        engine, before_reply, interlocutor_move="include_syrian_authorities", **args,
    )
    assert after_reply.latest.reaction["reaction_state"]["reaction_tendencies"][0]["tendency"] == (
        "explore_diplomatic_cooperation"
    )


def test_future_behavior_evidence_is_rejected_even_with_a_valid_corpus(tmp_path):
    data = json.loads((TEMPLATES / "obama.json").read_text(encoding="utf-8"))
    data["observations"][0]["source"]["published_on"] = "2015-09-29"
    changed = tmp_path / "future.json"
    changed.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ValueError, match="must have been public"):
        load_public_figure(changed)
