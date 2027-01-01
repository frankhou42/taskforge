"""Tests for the DESIGN.md analysis: rates, task bootstrap, outcome rules."""
import json

import pytest

from taskforge.stats import analyze, outcome, render_markdown


def row(task, cand, label, arm, accept, reps=None):
    return {"task": task, "candidate": cand, "label": label, "arm": arm,
            "accept": accept, "accept_by_repeat": reps}


def rows_for(cands, arms=("hidden_checker", "checker_random5", "checker_model5")):
    """cands: (task, candidate, label, accept in each arm)."""
    return [row(t, c, label, arm, a)
            for t, c, label, *acc in cands for arm, a in zip(arms, acc)]


def simple(n_tasks, model_catches, buggy=5, correct=3, copies=1):
    """Random arm accepts every bug; the model arm catches model_catches[i] in task i."""
    out = []
    for i in range(n_tasks):
        for k in range(copies):
            out += [(f"t{i}", f"b{j}.{k}", "buggy", 1, 1, 0 if j < model_catches[i] else 1)
                    for j in range(buggy)]
            out += [(f"t{i}", f"c{j}.{k}", "correct", 1, 1, 1) for j in range(correct)]
    return rows_for(out)


def test_hand_computed_example():
    rows = rows_for([
        ("a", "b1", "buggy", 1, 0.5, 0), ("a", "b2", "buggy", 0, 0, 0),
        ("a", "c1", "correct", 1, 1, 1),
        ("b", "b1", "buggy", 1, 1, 1), ("b", "c1", "correct", 1, 1, 0),
        ("b", "c2", "correct", 0, 0, 0),
    ])
    r = analyze(rows, draws=200)
    fp = {a: r["arms"][a]["false_pass"] for a in r["arms"]}
    assert (fp["hidden_checker"]["count"], fp["hidden_checker"]["total"]) == (2, 3)
    assert fp["checker_random5"]["rate"] == pytest.approx(0.5)  # 1.5 / 3
    assert fp["checker_model5"]["rate"] == pytest.approx(1 / 3)
    assert r["false_pass_gain"]["diff"] == pytest.approx(1 / 6)  # (0.5 + 0) / 3
    # Two tasks with ratios 0.5/2 and 0/1: the bootstrap extremes are those ratios.
    assert r["false_pass_gain"]["low"] == 0
    assert r["false_pass_gain"]["high"] == pytest.approx(0.25)
    extra = r["extra_false_rejects"]["hidden_checker"]
    assert extra["diff"] == pytest.approx(1 / 3) and extra["tasks_above_zero"] == 1
    assert "zero_event_task_bound" not in extra
    json.dumps(r)


def test_repeat_counts_fill_in_checker_rejections():
    rows = rows_for([("a", "b1", "buggy", 1, 1, 0), ("a", "b2", "buggy", 0, 0, 0),
                     ("a", "c1", "correct", 1, 1, 1)])
    model_b1 = next(r for r in rows if r["arm"] == "checker_model5" and r["candidate"] == "b1")
    model_b1.update(accept=1 / 3, accept_by_repeat=[0, 1, 0])
    r = analyze(rows, draws=50)
    assert r["arms"]["checker_model5"]["false_pass"]["by_repeat"] == [0, 1, 0]


def test_known_effect_excludes_zero_and_null_effect_does_not():
    strong = analyze(simple(20, [2, 3] * 10), draws=2000)["false_pass_gain"]
    assert strong["diff"] == pytest.approx(0.5)
    assert 0.4 < strong["low"] < 0.5 < strong["high"] < 0.6
    null = []
    for i in range(20):  # each arm wins on half the tasks
        null += [(f"t{i}", "b", "buggy", 1, i % 2, 1 - i % 2), (f"t{i}", "c", "correct", 1, 1, 1)]
    r = analyze(rows_for(null), draws=2000)
    assert r["false_pass_gain"]["low"] < 0 < r["false_pass_gain"]["high"]
    assert outcome(r) == "inconclusive"


def test_interval_is_reproducible_and_clustered_by_task():
    catches = [0, 5, 1, 4, 2, 3, 0, 5, 1, 4]
    one = analyze(simple(10, catches), draws=2000)["false_pass_gain"]
    assert one == analyze(simple(10, catches), draws=2000)["false_pass_gain"]
    ten = analyze(simple(10, catches, copies=10), draws=2000)["false_pass_gain"]
    assert ten["low"] == pytest.approx(one["low"])
    assert ten["high"] == pytest.approx(one["high"])


def test_zero_event_bound():
    r = analyze(simple(20, [1] * 20), draws=200)["extra_false_rejects"]["checker_random5"]
    assert r["low"] == r["high"] == 0
    assert r["zero_event_task_bound"] == pytest.approx(0.1391, abs=1e-4)


def fake(diff, low, high, fr=0.0, fr_high=0.0, fr_random=0.0):
    return {"false_pass_gain": {"diff": diff, "low": low, "high": high},
            "extra_false_rejects": {"hidden_checker": {"diff": fr, "high": fr_high},
                                    "checker_random5": {"diff": fr_random, "high": fr_high}}}


@pytest.mark.parametrize("result, expected", [
    (fake(0.20, 0.10, 0.30), "stretch"),
    (fake(0.20, 0.10, 0.30, fr=0.03, fr_high=0.08), "pass"),
    (fake(0.10, 0.02, 0.18), "pass"),
    (fake(0.12, -0.01, 0.25), "inconclusive"),
    (fake(0.12, 0.0, 0.25), "inconclusive"),
    (fake(0.05, 0.01, 0.09), "no_win"),
    (fake(-0.10, -0.20, -0.02), "no_win"),
    (fake(0.20, 0.10, 0.30, fr=0.06, fr_high=0.1), "over_cap"),
    (fake(0.02, -0.10, 0.12, fr_random=0.06), "over_cap"),
])
def test_outcome_rules(result, expected):
    assert outcome(result) == expected


def test_rejects_bad_input():
    rows = simple(2, [1, 1])
    with pytest.raises(ValueError, match="duplicate"):
        analyze(rows + rows[:1], draws=10)
    with pytest.raises(ValueError, match="no row"):
        analyze(rows[1:], draws=10)
    with pytest.raises(ValueError, match="only add rejections"):
        analyze(rows_for([("a", "b", "buggy", 0, 0, 1), ("a", "c", "correct", 1, 1, 1)]), draws=10)


def test_markdown_gives_a_verdict_only_for_evidence():
    r = analyze(simple(20, [2] * 20), draws=200)
    dev, real = (render_markdown(r, "T", evidence=e) for e in (False, True))
    assert "not evidence" in dev and "Outcome" not in dev
    assert "not evidence" not in real and "Stretch target met" in real
    no_model = analyze([x for x in simple(3, [1] * 3) if x["arm"] != "checker_model5"], draws=10)
    assert "has not been run" in render_markdown(no_model, "T", evidence=True)
    with pytest.raises(ValueError):
        outcome(no_model)


def test_edge_arm_is_compared_but_never_decides():
    arms = ("hidden_checker", "checker_random5", "checker_edge5", "checker_model5")
    cands = []
    for i in range(20):  # the model beats random on every task, and ties with the edge cases
        cands += [(f"t{i}", "b", "buggy", 1, 1, 0, 0), (f"t{i}", "c", "correct", 1, 1, 1, 1)]
    r = analyze(rows_for(cands, arms), draws=200)
    assert r["false_pass_gain"]["diff"] == 1 and r["gain_over_edge"]["diff"] == 0
    assert outcome(r) == "stretch"
    assert "vs. `checker_edge5` (secondary) | +0.0" in render_markdown(r, "T", evidence=True)
