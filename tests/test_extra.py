"""Tests for the input validators and the shared scoring path of both arms."""
import random

import pytest

from taskforge.core import Candidate
from taskforge.extra import (BUDGET, edge_draw, parse_args, passes_checker, random_draws,
                             score_draws, usable)
from taskforge.tasks import ALL_TASKS, DEV_TASKS, dev

T = {t.id: t for t in DEV_TASKS}


def cand(tid, cid):
    return next(c for c in T[tid].candidates if c.id == cid)


@pytest.mark.parametrize("task", DEV_TASKS, ids=lambda t: t.id)
def test_accepts_suite_witnesses_and_generated_inputs(task):
    rng = random.Random(1)
    calls = [a for a, _ in task.suite]
    calls += [c.witness for c in task.candidates if c.witness is not None]
    calls += [task.gen(rng) for _ in range(300)]
    assert all(usable(task, calls))


@pytest.mark.parametrize("tid, args", [
    ("fib", (-1,)), ("fib", (True,)), ("fib", (10**7,)), ("chunk", ([1], 0)),
    ("first_index", ([3, 1], 1)), ("rotate", ([[1, 2]],)), ("shortest_path", ([],)),
    ("roman_to_int", ("IIII",)), ("parse_duration", ("",)), ("normalize_path", ("a",)),
    ("topo_sort", (2, [(0, 5)])), ("merge_intervals", ([[3, 1]],)),
    ("is_palindrome", ("İ",)),  # lowercases to two characters
    ("word_freq", ("K",)),  # Kelvin sign lowercases to ASCII k
    ("average", ([1e308, 1e308],)), ("to_base", (5, 1)), ("wrap_text", ("a", 0)),
    ("top_k", ("abc", 1)), ("compare_versions", ("1..2", "1")),
])
def test_bad_inputs_are_not_usable(tid, args):
    assert usable(T[tid], [args]) == [False]


def test_published_benchmark_is_still_15_tasks():
    assert len(ALL_TASKS) == 15 and len(DEV_TASKS) == 20


def test_dev_tasks_meet_the_holdout_quota():
    for t in dev.TASKS:
        got = [(c.label, passes_checker(t, c)) for c in t.candidates]
        assert got.count(("correct", True)) == 3
        assert got.count(("buggy", True)) == 3
        assert got.count(("buggy", False)) == 2


def test_parse_args():
    t = T["second_largest"]
    assert parse_args(t, "([1, 2],)") == ([1, 2],)
    assert parse_args(t, "([1, 2])") == ([1, 2],)  # missing comma is forgiven
    assert parse_args(T["chunk"], "([1, 2], 3)") == ([1, 2], 3)
    for bad in ("", "f(1)", "__import__('os')", "([1], 2, 3)", "([1, 2]"):
        assert parse_args(T["chunk"], bad) is None


def test_invalid_input_cannot_reject_correct_code():
    (d,), _ = score_draws(T["fib"], cand("fib", "iterative"), [[(-1,), None, (5,), (5,)]])
    assert d.accepted
    assert (d.malformed, d.unusable, d.duplicate) == (1, 1, 1)


def test_witness_rejects_and_budget_is_enforced():
    c = cand("fib", "binet_float")
    good = [(i,) for i in range(BUDGET)]
    draws, _ = score_draws(T["fib"], c, [[(71,)], good + [(71,)]])
    assert [d.accepted for d in draws] == [False, True]  # the 6th input is ignored


def test_timeout_on_usable_input_rejects_and_is_counted():
    (d,), capped = score_draws(T["fib"], cand("fib", "naive_recursive"), [[(60,)]])
    assert not d.accepted and d.timeouts == 1 and not capped


def test_mutation_rule_applies_to_extra_inputs():
    c = Candidate("m", "buggy", "def chunk(lst, k):\n"
                  "    out = [lst[i:i+k] for i in range(0, len(lst), k)]\n"
                  "    if len(lst) == 7: lst.clear()\n    return out\n", "",
                  witness=([0] * 7, 2))
    (d,), _ = score_draws(T["chunk"], c, [[([0] * 7, 2)]])
    assert not d.accepted


def test_random_draws_are_reproducible():
    t = T["top_k"]
    assert random_draws(t, 3) == random_draws(t, 3)
    assert [len(d) for d in random_draws(t, 3)] == [BUDGET] * 3


@pytest.mark.parametrize("task", DEV_TASKS, ids=lambda t: t.id)
def test_edge_inputs_are_allowed_distinct_and_within_budget(task):
    got = edge_draw(task)
    # No simple change to '1h30m' is a legal duration, so that task gets none.
    assert (len(got) == 0) == (task.id == "parse_duration")
    assert len(got) <= BUDGET and all(usable(task, got))
    assert len({repr(a) for a in got}) == len(got)
    assert got == edge_draw(task)


def test_edge_inputs_by_hand():
    assert edge_draw(T["second_largest"])[:4] == [([],), ([3],), ([3, 3, 3],), ([0, 1, 2],)]
    assert edge_draw(T["chunk"])[:3] == [([], 2), ([1], 2), ([1, 1, 1, 1], 2)]
    assert all(k > 0 for _, k in edge_draw(T["chunk"]))  # k = 0 is not allowed, so it is skipped
