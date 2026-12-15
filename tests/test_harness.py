"""Tests for the harness itself: sandbox runner, graders, and the pipeline."""
import pytest

from taskforge.core import Candidate, Task, run
from taskforge.evaluate import check_task, evaluate, oracle
from taskforge.graders import GRADERS, grade
from taskforge.tasks import ALL_TASKS

G = {g.name: g for g in GRADERS}


def test_runner_ok_error_timeout():
    code = """
def f(x):
    if x == 0:
        raise ValueError("zero")
    if x < 0:
        while True:
            pass
    return x * 2
"""
    ok, err, to = run(code, "f", [(3,), (0,), (-1,)], timeout=0.3)
    assert ok.status == "ok" and ok.output == 6
    assert err.status == "error" and "ValueError: zero" in err.error
    assert to.status == "timeout"


def test_timeout_not_swallowed_by_except_exception():
    code = """
def f():
    try:
        while True:
            pass
    except Exception:
        return "escaped"
"""
    (r,) = run(code, "f", [()], timeout=0.3)
    assert r.status == "timeout"


def test_max_timeouts_skips_remaining_calls():
    code = "def f(x):\n    while True:\n        pass\n"
    results = run(code, "f", [(i,) for i in range(50)], timeout=0.2, max_timeouts=2)
    assert all(r.status == "timeout" for r in results)


def test_load_failure_and_missing_entry_are_errors():
    (r,) = run("def f(:\n", "f", [()], timeout=1)
    assert r.status == "error" and "SyntaxError" in r.error
    (r,) = run("def g(): pass\n", "f", [()], timeout=1)
    assert r.status == "error" and "KeyError" in r.error


def test_args_after_shows_mutation_without_touching_caller_args():
    args = ([3, 1, 2],)
    (r,) = run("def f(xs):\n    xs.sort()\n    return None\n", "f", [args], timeout=1)
    assert r.args_after == ([1, 2, 3],)
    assert args == ([3, 1, 2],)


def test_candidate_print_does_not_corrupt_protocol():
    (r,) = run("def f():\n    print('noise')\n    return 1\n", "f", [()], timeout=1)
    assert r.status == "ok" and r.output == 1


def _toy_task(**kw):
    base = dict(
        id="toy", entry="f", spec="", reference="def f(xs):\n    return sorted(xs)\n",
        visible=[(([2, 1],), [1, 2])], hidden=[(([3, 1, 2],), [1, 2, 3])],
        check=lambda args, out: list(out) == sorted(args[0]),
        gen=lambda r: ([r.randint(0, 9) for _ in range(5)],), candidates=[],
    )
    base.update(kw)
    return Task(**base)


def test_graders_differ_on_tuple_output():
    task = _toy_task()
    results = run("def f(xs):\n    return tuple(sorted(xs))\n", "f",
                  [a for a, _ in task.suite], timeout=1)
    assert grade(G["hidden_checker"], task, results)[0]
    assert not grade(G["hidden_exact"], task, results)[0]
    assert not grade(G["hidden_repr"], task, results)[0]


def test_checker_grader_enforces_forbid_mutation():
    task = _toy_task(forbid_mutation=True)
    results = run("def f(xs):\n    xs.sort()\n    return xs\n", "f",
                  [a for a, _ in task.suite], timeout=1)
    assert grade(G["hidden_exact"], task, results)[0]
    assert not grade(G["hidden_checker"], task, results)[0]


def test_examples_only_ignores_hidden_tests():
    task = _toy_task()
    code = "def f(xs):\n    return [1, 2] if xs == [2, 1] else xs\n"
    results = run(code, "f", [a for a, _ in task.suite], timeout=1)
    assert grade(G["examples_only"], task, results)[0]
    assert not grade(G["hidden_exact"], task, results)[0]


def test_oracle_flags_mislabeled_candidates():
    task = _toy_task()
    wrong_correct = Candidate("c", "correct", "def f(xs):\n    return xs\n", "")
    _, err = oracle(task, wrong_correct)
    assert err and "labeled correct" in err
    wrong_buggy = Candidate("b", "buggy", "def f(xs):\n    return sorted(xs)\n", "",
                            witness=([2, 1],))
    _, err = oracle(task, wrong_buggy)
    assert err and "labeled buggy" in err


def test_sanity_catches_bad_expected_value():
    task = _toy_task(hidden=[(([3, 1, 2],), [3, 2, 1])])
    assert check_task(task)


def test_candidate_requires_witness_iff_buggy():
    with pytest.raises(AssertionError):
        Candidate("x", "buggy", "", "")
    with pytest.raises(AssertionError):
        Candidate("x", "correct", "", "", witness=(1,))


@pytest.mark.slow
def test_full_benchmark_is_sane_and_deterministic():
    rep = evaluate(ALL_TASKS)
    assert rep.sanity_errors == []
    assert rep.label_errors == []
    assert rep.deterministic
