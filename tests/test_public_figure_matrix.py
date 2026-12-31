from itertools import product

from examples.public_figure_matrix import _Simulator, run_matrix
from examples.public_figures_meeting import load_example
from src.knowledge import select_knowledge


def _baseline_route(rows, *, opening, route):
    return next(
        row for row in rows
        if row["opening"] == opening and row["route"] == route
        and row["left_focus"] is None and row["right_focus"] is None
    )


def test_matrix_runs_both_openings_and_retries_an_unlocked_follow_up():
    focuses = (None, 5)
    summary, rows = run_matrix(figures=("putin", "obama"), focus_values=focuses)
    assert rows and summary["simulations"] == len(rows)
    assert {(row["left"], row["right"], row["era"]) for row in rows} == {("obama", "putin", "same_cutoff")}

    routes = [row for row in rows if row["route"] == "syria>deescalation"]
    assert {(row["opening"], row["left_focus"], row["right_focus"]) for row in routes} == set(
        product(("obama", "putin"), focuses, focuses)
    )

    obama_first = _baseline_route(routes, opening="obama", route="syria>deescalation")
    assert obama_first["coverage"] == "bilateral"
    assert [turn["tendency"] for turn in obama_first["turns"]] == [
        "propose_political_transition", "include_syrian_authorities",
        "explore_diplomatic_cooperation", "propose_un_coordination",
    ]

    putin_first = _baseline_route(routes, opening="putin", route="syria>deescalation")
    assert putin_first["coverage"] == "bilateral"
    assert [(turn["figure"], turn["agenda"], turn["observed_move"], turn["tendency"]) for turn in putin_first["turns"]] == [
        ("putin", "syria", None, "include_syrian_authorities"),
        ("obama", "syria", "include_syrian_authorities", "propose_political_transition"),
        ("putin", "deescalation", "propose_political_transition", None),
        ("obama", "deescalation", "include_syrian_authorities", "explore_diplomatic_cooperation"),
        ("putin", "deescalation", "explore_diplomatic_cooperation", "propose_un_coordination"),
    ]
    assert putin_first["turns"][2]["score"] is None
    assert putin_first["turns"][2]["references"] == []

    figures = {name: load_example(name) for name in ("obama", "putin")}
    sources = {}
    for name, figure in figures.items():
        for agenda in ("syria", "deescalation"):
            sources[name, agenda] = {
                item["assertion_id"]: item["source"] for item in select_knowledge(
                    figure.kristal, person_id=figure.snapshot.person_id, topics=(agenda,), as_of=figure.cutoff,
                )
            }
    for row in routes:
        latest_moves = {}
        for turn in row["turns"]:
            figure = turn["figure"]
            other = "putin" if figure == "obama" else "obama"
            assert turn["observed_move"] == latest_moves.get(other)
            if turn["tendency"] is not None:
                latest_moves[figure] = turn["tendency"]
                assert turn["references"]
            allowed = sources[figure, turn["agenda"]]
            for ref in turn["references"]:
                assert ref["source"] == allowed[ref["assertion_id"]]
                assert ref["source"]["published_on"] <= figures[figure].cutoff


def test_matrix_focus_changes_supported_scores_and_preserves_each_persons_sources():
    _, rows = run_matrix(figures=("jobs", "gates"), focus_values=(None, 1, 8))
    assert all("platform_opening" not in row["route"].split(">") for row in rows)
    baseline = _baseline_route(rows, opening="gates", route="personal_computing")
    matching = next(
        row for row in rows
        if row["opening"] == "gates" and row["route"] == "personal_computing"
        and (row["left_focus"], row["right_focus"]) == (1, 8)
    )
    assert (matching["left"], matching["right"], matching["coverage"]) == ("gates", "jobs", "bilateral")
    assert [turn["figure"] for turn in baseline["turns"]] == ["gates", "jobs"]
    assert [turn["figure"] for turn in matching["turns"]] == ["gates", "jobs"]
    for original, focused in zip(baseline["turns"], matching["turns"]):
        assert original["tendency"] == focused["tendency"]
        assert original["references"] == focused["references"]
        assert focused["score"] > original["score"] > 0


def test_matrix_separates_cross_period_pairs_in_the_summary():
    summary, rows = run_matrix(figures=("jobs", "goodall"), focus_values=(None,))

    assert rows and summary["simulations"] == len(rows)
    assert {(row["left"], row["right"], row["era"]) for row in rows} == {("goodall", "jobs", "cross_period")}
    assert summary["eras"]["cross_period"] == len(rows)


def test_generic_routes_keep_legacy_rules_and_skip_requirements_for_scenario_facts():
    simulator = _Simulator(("gates", "jobs"))
    simulator.mechanisms = {
        "gates": [
            {"agenda": "opening", "tendency": "start"},
            {"agenda": "platform_opening", "tendency": "fact_offer", "when": {"phase": "opening"}},
            {"agenda": "shared", "tendency": "fact_reply", "reply_to": "ordinary_reply", "when": {"ready": True}},
        ],
        "jobs": [
            {"agenda": "shared", "tendency": "counter", "reply_to": "start"},
            {"agenda": "later", "tendency": "ordinary_reply", "reply_to": "fact_offer"},
        ],
    }

    assert simulator.routes("gates", "jobs") == [("later",), ("opening",), ("opening", "shared"), ("shared",)]
