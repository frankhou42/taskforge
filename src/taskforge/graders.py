"""Graders under test, and the oracle used to check the hand labels.

Each grader sees the outputs of one candidate on a test suite and returns
pass/fail. They differ in which tests they run and how they compare:

  examples_only   the examples shown in the spec, compared with ==
  hidden_exact    examples + hidden tests, compared with ==
  hidden_repr     examples + hidden tests, compared as repr() strings, the
                  way a stdout-diffing judge would
  hidden_checker  examples + hidden tests, judged by the task's validity
                  checker (accepts any valid answer, enforces "do not
                  mutate the input" when the spec says so)

Every grader fails a test on an exception or a timeout.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from .core import Result, Task, Test


@dataclass(frozen=True)
class Grader:
    name: str
    description: str
    uses_hidden: bool
    passes: Callable[[Task, Test, Result], bool]


def _ok(r: Result) -> bool:
    return r.status == "ok"


def _exact(task: Task, test: Test, r: Result) -> bool:
    return _ok(r) and r.output == test[1]


def _repr(task: Task, test: Test, r: Result) -> bool:
    return _ok(r) and repr(r.output) == repr(test[1])


def valid(task: Task, args: tuple, r: Result) -> bool:
    """Ground-truth-style validity: the task checker plus the mutation rule."""
    if not _ok(r):
        return False
    if task.forbid_mutation and r.args_after != args:
        return False
    try:
        return bool(task.check(args, r.output))
    except Exception:  # a malformed output can crash the checker
        return False


def _checker(task: Task, test: Test, r: Result) -> bool:
    return valid(task, test[0], r)


GRADERS = [
    Grader("examples_only", "spec examples, ==", False, _exact),
    Grader("hidden_exact", "examples + hidden tests, ==", True, _exact),
    Grader("hidden_repr", "examples + hidden tests, repr() string match", True, _repr),
    Grader("hidden_checker", "examples + hidden tests, validity checker", True, _checker),
]


def grade(grader: Grader, task: Task, results: list[Result]) -> tuple[bool, str]:
    """`results` is aligned with task.suite. Returns (passed, first failure)."""
    tests = task.suite if grader.uses_hidden else task.visible
    for test, r in zip(tests, results):
        if not grader.passes(task, test, r):
            return False, _describe(test, r)
    return True, ""


def _describe(test: Test, r: Result) -> str:
    args = ", ".join(_short(a) for a in test[0])
    if r.status == "timeout":
        got = "timeout"
    elif r.status == "error":
        got = r.error
    else:
        got = _short(r.output)
    return f"f({args}) -> {got}; expected {_short(test[1])}"


def _short(x: Any, n: int = 60) -> str:
    s = repr(x)
    return s if len(s) <= n else s[: n - 3] + "..."
