"""The extended arms: hidden_checker plus up to BUDGET extra inputs.

All arms go through the same code. An extra input is usable if the task
accepts it and the reference solution answers it validly within REF_TIMEOUT.
Unusable and duplicate inputs use up budget and are not replaced. A submission
is rejected if the checker rejects it or if it fails on any usable extra input.
"""
from __future__ import annotations

import ast
import inspect
import random
from dataclasses import dataclass

from .core import Candidate, Task, run
from .evaluate import GRADER_TIMEOUT
from .graders import GRADERS, grade, valid

BUDGET = 5
RANDOM_SEEDS = 200
REF_TIMEOUT = 0.1
MAX_LITERAL = 20_000  # characters in one proposed input
# A submission that hangs on many inputs is cut off; later inputs then count as
# timeouts. Any cut-off is reported in the log as `capped`.
MAX_TIMEOUTS = 20

CHECKER = next(g for g in GRADERS if g.name == "hidden_checker")


def passes_checker(task: Task, cand: Candidate) -> bool:
    results = run(cand.code, task.entry, [a for a, _ in task.suite], GRADER_TIMEOUT)
    return grade(CHECKER, task, results)[0]


def parse_args(task: Task, text: str) -> tuple | None:
    """Parse a proposed input, a Python literal tuple of positional arguments.

    "([1, 2])" is a list, not a tuple; for one-argument tasks it is wrapped
    rather than thrown away.
    """
    if len(text) > MAX_LITERAL:
        return None
    try:
        value = ast.literal_eval(text.strip())
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        return None
    arity = len(inspect.signature(task.ref_fn).parameters)
    if not isinstance(value, tuple) and arity == 1:
        value = (value,)
    return value if isinstance(value, tuple) and len(value) == arity else None


def usable(task: Task, calls: list[tuple]) -> list[bool]:
    """Which inputs are fair to grade on?"""
    def accepted(args):
        try:
            return bool(task.accepts(*args))
        except Exception:  # noqa: BLE001 - malformed input
            return False

    ok = [accepted(a) for a in calls]
    todo = [a for a, good in zip(calls, ok) if good]
    results = iter(run(task.reference, task.entry, todo, REF_TIMEOUT))
    return [good and valid(task, a, next(results)) for a, good in zip(calls, ok)]


@dataclass(frozen=True)
class Draw:
    """The outcome of one set of extra inputs on one submission."""
    accepted: bool
    proposed: int  # inputs counted against the budget
    malformed: int
    unusable: int
    duplicate: int
    timeouts: int
    failing: str | None  # first input that got the submission rejected


def score_draws(task: Task, cand: Candidate,
                draws: list[list[tuple | None]]) -> tuple[list[Draw], bool]:
    """Grade a checker-passing submission on each draw. None = malformed input."""
    draws = [d[:BUDGET] for d in draws]
    unique = list({repr(a): a for d in draws for a in d if a is not None}.items())
    fair = usable(task, [a for _, a in unique])
    kept = [(k, a) for (k, a), good in zip(unique, fair) if good]
    results = run(cand.code, task.entry, [a for _, a in kept], GRADER_TIMEOUT,
                  MAX_TIMEOUTS)
    verdict = {k: (valid(task, a, r), r.status) for (k, a), r in zip(kept, results)}
    out = []
    for d in draws:
        keys = [repr(a) for a in d if a is not None]
        distinct = list(dict.fromkeys(keys))
        graded = [k for k in distinct if k in verdict]
        bad = [k for k in graded if not verdict[k][0]]
        out.append(Draw(
            accepted=not bad, proposed=len(d), malformed=len(d) - len(keys),
            unusable=len(distinct) - len(graded), duplicate=len(keys) - len(distinct),
            timeouts=sum(verdict[k][1] == "timeout" for k in graded),
            failing=bad[0] if bad else None))
    capped = sum(s == "timeout" for _, s in verdict.values()) >= MAX_TIMEOUTS
    return out, capped


EDGE_KINDS = ("empty", "one", "duplicates", "zero", "negative", "large")
LARGE = (10**18, 10**9, 10**6, 1000, 100)


def _edges(value, kind: str) -> list:
    """Edge versions of one value, the boldest first."""
    if type(value) is int:
        return {"zero": [0], "negative": [-1], "large": list(LARGE)}.get(kind, [])
    if not isinstance(value, (str, list)) or not value:
        return []
    if kind == "empty":
        return [value[:0]]
    if kind == "one":
        return [value[:1]]
    if kind == "duplicates":
        return [value[:1] * max(2, len(value))]
    long = [value * 200, value * 20] if kind == "large" else []
    inner = [] if isinstance(value, str) else [[v, *value[1:]] for v in _edges(value[0], kind)]
    return inner + long


def edge_draw(task: Task) -> list[tuple]:
    """Up to BUDGET simple edge cases, the same for every submission to a task.

    Takes the first visible example and changes one argument at a time, in the
    order of EDGE_KINDS. Inputs that the task doesn't allow are skipped, as a
    person who knows the spec would do. It sees no submission and no label.
    """
    base = task.visible[0][0]
    found: list[tuple] = []
    for kind in EDGE_KINDS:
        for i, value in enumerate(base):
            tries = [(*base[:i], v, *base[i + 1:]) for v in _edges(value, kind)]
            new = [a for a, good in zip(tries, usable(task, tries)) if good and a not in found]
            found += new[:1]
    return found[:BUDGET]


def random_draws(task: Task, seeds: int = RANDOM_SEEDS) -> list[list[tuple]]:
    """Every submission to a task sees the same draws, so comparisons are paired."""
    out = []
    for s in range(seeds):
        rng = random.Random(f"random5:{s}:{task.id}")
        out.append([task.gen(rng) for _ in range(BUDGET)])
    return out
