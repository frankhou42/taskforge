"""The full TaskForge pipeline.

1. Task sanity      every test's expected value passes the task checker, and
                    the reference solution (run in the sandbox) passes every
                    test under every grader.
2. Label oracle     every label is checked. Each buggy candidate must
                    produce an invalid answer on its witness input. Each
                    correct candidate must produce valid answers on
                    ORACLE_SAMPLES random inputs. Random testing can't prove
                    a label correct, but it catches mislabels.
3. Grading          every grader judges every candidate. The whole grading
                    pass runs twice, and the two sets of verdicts must match.
4. Scoring          grader verdicts vs labels: false passes (buggy
                    accepted) and false fails (correct rejected).
"""
from __future__ import annotations

import random
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from .core import Candidate, Result, Task, run
from .graders import GRADERS, grade, rejection_kind, valid

GRADER_TIMEOUT = 1.0  # seconds per call, as a grader would enforce
ORACLE_TIMEOUT = 2.0  # generous: unless the spec states a limit, speed isn't judged
ORACLE_MAX_TIMEOUTS = 3  # a hanging candidate is cut off after this many
ORACLE_SAMPLES = 300


@dataclass
class Verdict:
    task: str
    candidate: str
    label: str
    grader: str
    passed: bool
    reason: str  # first failing test, if any
    note: str
    kind: str = ""  # why it was rejected, see graders.KINDS


@dataclass
class Report:
    sanity_errors: list[str] = field(default_factory=list)
    label_errors: list[str] = field(default_factory=list)
    oracle_rows: list[dict] = field(default_factory=list)
    verdicts: list[Verdict] = field(default_factory=list)
    deterministic: bool = True
    nondeterministic: list[str] = field(default_factory=list)


def _suite_calls(task: Task) -> list[tuple]:
    return [args for args, _ in task.suite]


def check_task(task: Task) -> list[str]:
    errors = []
    for args, expected in task.suite:
        try:
            ok = task.check(args, expected)
        except Exception as e:  # noqa: BLE001
            ok = False
            expected = f"{expected!r} (checker raised {e!r})"
        if not ok:
            errors.append(f"{task.id}: expected value fails checker: f{args} -> {expected!r}")
    results = run(task.reference, task.entry, _suite_calls(task), GRADER_TIMEOUT)
    for g in GRADERS:
        passed, why = grade(g, task, results)
        if not passed:
            errors.append(f"{task.id}: reference fails grader {g.name}: {why}")
    return errors


def oracle(task: Task, cand: Candidate, seed: int = 0) -> tuple[dict, str | None]:
    rng = random.Random(f"{seed}:{task.id}")
    inputs = [task.gen(rng) for _ in range(ORACLE_SAMPLES)]
    calls = inputs + ([cand.witness] if cand.witness is not None else [])
    results = run(cand.code, task.entry, calls, task.time_limit or ORACLE_TIMEOUT,
                  ORACLE_MAX_TIMEOUTS)
    invalid = [args for args, r in zip(inputs, results) if not valid(task, args, r)]
    row = {"task": task.id, "candidate": cand.id, "label": cand.label,
           "random_invalid": len(invalid), "random_total": len(inputs)}
    error = None
    if cand.label == "correct" and invalid:
        error = (f"{task.id}/{cand.id} labeled correct but gives an invalid answer "
                 f"on {invalid[0]!r}")
    if cand.label == "buggy":
        witness_ok = not valid(task, cand.witness, results[-1])
        row["witness_exposes_bug"] = witness_ok
        if not witness_ok:
            error = (f"{task.id}/{cand.id} labeled buggy but its witness "
                     f"{cand.witness!r} gets a valid answer")
    return row, error


def grade_all(tasks: list[Task], pool: ThreadPoolExecutor) -> list[Verdict]:
    jobs = [(t, c) for t in tasks for c in t.candidates]
    outs: list[list[Result]] = list(pool.map(
        lambda tc: run(tc[1].code, tc[0].entry, _suite_calls(tc[0]), GRADER_TIMEOUT),
        jobs))
    verdicts = []
    for (task, cand), results in zip(jobs, outs):
        for g in GRADERS:
            passed, why = grade(g, task, results)
            verdicts.append(Verdict(task.id, cand.id, cand.label, g.name, passed, why,
                                    cand.note, rejection_kind(g, task, results)))
    return verdicts


def evaluate(tasks: list[Task], workers: int = 8, seed: int = 0) -> Report:
    rep = Report()
    with ThreadPoolExecutor(workers) as pool:
        for errs in pool.map(check_task, tasks):
            rep.sanity_errors += errs
        jobs = [(t, c) for t in tasks for c in t.candidates]
        for row, err in pool.map(lambda tc: oracle(*tc, seed=seed), jobs):
            rep.oracle_rows.append(row)
            if err:
                rep.label_errors.append(err)
        first = grade_all(tasks, pool)
        second = grade_all(tasks, pool)
    rep.verdicts = first
    for a, b in zip(first, second):
        if a.passed != b.passed:
            rep.deterministic = False
            rep.nondeterministic.append(f"{a.task}/{a.candidate} under {a.grader}")
    return rep
