"""Check and hash a private holdout set. See HOLDOUT.md.

    uv run python -m taskforge.manifest PATH [--tasks 20] [--verbose]

PATH is a .py file, or a directory of them, each defining TASKS. By default
the output names only the task and the check that failed, so the experiment's
author can run it without learning anything else about the holdout.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import random
import sys
from collections import Counter
from pathlib import Path

from .core import Task, run
from .evaluate import evaluate
from .tasks import DEV_TASKS

GEN_SAMPLES = 300
REF_LIMIT = 0.1  # seconds per input, the limit DESIGN.md sets
SEP = " :: "  # "<task id>: <check>" SEP "<detail shown only with --verbose>"


def _files(path: Path) -> list[Path]:
    path = Path(path)
    files = sorted(path.glob("*.py")) if path.is_dir() else [path]
    if not files or not all(f.is_file() for f in files):
        raise ValueError(f"no .py files at {path}")
    return files


def load_tasks(path: Path) -> list[Task]:
    """Load every TASKS list under `path`. Raises ValueError on an id clash."""
    tasks: list[Task] = []
    for i, f in enumerate(_files(path)):
        spec = importlib.util.spec_from_file_location(f"_taskforge_holdout_{i}", f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if not hasattr(mod, "TASKS"):
            raise ValueError(f"{f.name} does not define TASKS")
        tasks += mod.TASKS
    for tid, n in Counter(t.id for t in tasks).items():
        if n > 1:
            raise ValueError(f"task id {tid!r} is used {n} times")
        if tid in {t.id for t in DEV_TASKS}:
            raise ValueError(f"task id {tid!r} is already a development task")
    return tasks


def content_hash(path: Path) -> str:
    """sha256 over the name, size and bytes of each .py file."""
    h = hashlib.sha256()
    for f in _files(path):
        data = f.read_bytes()
        h.update(f"{f.name}\0{len(data)}\0".encode())
        h.update(data)
    return h.hexdigest()


def _check_inputs(task: Task) -> list[str]:
    if task.accepts is None:
        return [f"{task.id}: no accepts() validator"]
    rng = random.Random(f"manifest:{task.id}")
    groups = {
        "a visible or hidden test input": [a for a, _ in task.suite],
        "a witness": [c.witness for c in task.candidates if c.witness is not None],
        "a generated input": [task.gen(rng) for _ in range(GEN_SAMPLES)],
    }
    problems, inputs = [], []
    for what, calls in groups.items():
        for args in calls:
            try:
                ok, why = bool(task.accepts(*args)), "returned False"
            except Exception as e:  # noqa: BLE001
                ok, why = False, f"raised {e!r}"
            if not ok:
                problems.append(f"{task.id}: accepts() refuses {what}{SEP}{args!r} {why}")
                break
        inputs += calls
    for args, r in zip(inputs, run(task.reference, task.entry, inputs, REF_LIMIT, 1)):
        if r.status != "ok":
            problems.append(f"{task.id}: reference fails or takes over {REF_LIMIT} s"
                            f"{SEP}{args!r} {r.status} {r.error}")
            break
    return problems


def _check_quota(task: Task, checker: dict[str, bool]) -> list[str]:
    good = [c.id for c in task.candidates if c.label == "correct"]
    bad = [c.id for c in task.candidates if c.label == "buggy"]
    problems = []
    if (len(good), len(bad)) != (3, 5):
        problems.append(f"{task.id}: needs 3 correct and 5 buggy submissions"
                        f"{SEP}has {len(good)} and {len(bad)}")
    passing = [c for c in bad if checker[c]]
    if len(passing) != 3 or len(bad) - len(passing) != 2:
        problems.append(f"{task.id}: exactly 3 buggy submissions must pass hidden_checker "
                        f"and 2 must fail{SEP}passing: {passing}")
    rejected = [c for c in good if not checker[c]]
    if rejected:
        problems.append(f"{task.id}: hidden_checker rejects a correct submission"
                        f"{SEP}{rejected}")
    return problems


def validate(tasks: list[Task], quota: bool = True) -> list[str]:
    """Every problem found, as "<task id>: <check>" plus optional SEP + detail."""
    rep = evaluate(tasks)
    problems = []
    for check, errors in (("test or reference check failed", rep.sanity_errors),
                          ("a label contradicts the submission's behavior", rep.label_errors),
                          ("verdicts differ between two runs", rep.nondeterministic)):
        for e in errors:
            tid = e.split(":")[0].split("/")[0]
            problems.append(f"{tid}: {check}{SEP}{e}")
    for t in tasks:
        problems += _check_inputs(t)
        if quota:
            problems += _check_quota(t, {v.candidate: v.passed for v in rep.verdicts
                                         if v.task == t.id and v.grader == "hidden_checker"})
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="taskforge.manifest")
    ap.add_argument("path", type=Path)
    ap.add_argument("--tasks", type=int, default=20, help="how many tasks to expect")
    ap.add_argument("--verbose", action="store_true",
                    help="show inputs and submission names (for the holdout's writer only)")
    args = ap.parse_args(argv)

    try:
        tasks = load_tasks(args.path)
        problems = validate(tasks)
    except Exception as e:  # noqa: BLE001 - the message could quote the holdout
        if args.verbose:
            raise
        print(f"PROBLEM: could not load or run the tasks ({type(e).__name__}); "
              f"the writer can see why with --verbose")
        return 1
    if len(tasks) != args.tasks:
        problems.append(f"set: expected {args.tasks} tasks, found {len(tasks)}")
    if problems:
        for p in problems:
            print("PROBLEM:", p if args.verbose else p.split(SEP)[0])
        return 1
    print(f"ok: {len(tasks)} tasks, {sum(len(t.candidates) for t in tasks)} submissions")
    print(f"sha256 {content_hash(args.path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
