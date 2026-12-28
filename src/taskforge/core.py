"""Task and candidate definitions, and the subprocess runner."""
from __future__ import annotations

import os
import pickle
import random
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

CHILD = Path(__file__).with_name("_child.py")

# (args tuple, expected return value)
Test = tuple[tuple, Any]


@dataclass(frozen=True)
class Candidate:
    id: str
    label: str  # "correct" or "buggy": the assigned ground truth
    code: str
    note: str  # why it is correct, or what the bug is
    witness: tuple | None = None  # buggy only: args that expose the bug
    family: str | None = None  # buggy only, optional: what kind of mistake it is

    def __post_init__(self):
        assert self.label in ("correct", "buggy"), self.label
        assert (self.witness is not None) == (self.label == "buggy"), (
            f"{self.id}: buggy candidates need a witness, correct ones must not have one"
        )


@dataclass
class Task:
    id: str
    entry: str  # function name candidates must define
    spec: str  # the problem statement a solver would see
    reference: str  # reference solution source
    visible: list[Test]  # examples shown in the spec
    hidden: list[Test]  # held-out tests
    check: Callable[[tuple, Any], bool]  # is `output` a valid answer for `args`?
    gen: Callable[[random.Random], tuple]  # random valid input, for the oracle
    candidates: list[Candidate]
    forbid_mutation: bool = False  # spec says "do not modify the input"
    accepts: Callable[..., bool] | None = None  # do args meet the spec's preconditions?
    time_limit: float | None = None  # seconds per call, only if the spec states a limit
    ref_fn: Callable = field(init=False, repr=False)

    def __post_init__(self):
        self.ref_fn = load(self.reference, self.entry)
        ids = [c.id for c in self.candidates]
        assert len(ids) == len(set(ids)), f"{self.id}: duplicate candidate ids"

    @property
    def suite(self) -> list[Test]:
        return self.visible + self.hidden


def load(code: str, entry: str) -> Callable:
    ns: dict[str, Any] = {"__name__": "reference"}
    exec(compile(code, "<reference>", "exec"), ns)
    return ns[entry]


@dataclass(frozen=True)
class Result:
    status: str  # "ok", "error", "timeout"
    output: Any = None
    args_after: Any = None
    error: str = ""


def run(code: str, entry: str, calls: list[tuple], timeout: float,
        max_timeouts: int | None = None) -> list[Result]:
    """Run `entry` from `code` on each args tuple in a fresh child process.

    After `max_timeouts` timeouts the remaining calls are reported as timeouts
    without running, so a candidate that hangs costs bounded time.
    """
    if not calls:
        return []
    if max_timeouts is None:
        max_timeouts = len(calls)
    req = pickle.dumps({"code": code, "entry": entry, "calls": calls,
                        "timeout": timeout, "max_timeouts": max_timeouts})
    # Backstop in case the per-call alarm can't fire (e.g. stuck in C code).
    budget = timeout * min(len(calls), max_timeouts) + 30
    try:
        # -s: no user site-packages; -P: don't put the script dir on sys.path.
        # A fixed hash seed makes set/dict iteration order of str keys
        # reproducible, so verdicts repeat run to run. (-I would ignore it.)
        proc = subprocess.run(
            [sys.executable, "-s", "-P", str(CHILD)],
            input=req,
            capture_output=True,
            timeout=budget,
            env={"PYTHONHASHSEED": "0", "PATH": os.environ.get("PATH", "")},
        )
    except subprocess.TimeoutExpired:
        return [Result("timeout")] * len(calls)
    if proc.returncode != 0 or not proc.stdout:
        err = proc.stderr.decode(errors="replace").strip().splitlines()
        msg = f"child crashed (rc={proc.returncode}): {err[-1] if err else ''}"
        return [Result("error", error=msg)] * len(calls)
    out = []
    for r in pickle.loads(proc.stdout):
        if r[0] == "ok":
            out.append(Result("ok", output=r[1], args_after=r[2]))
        elif r[0] == "error":
            out.append(Result("error", error=r[1]))
        else:
            out.append(Result("timeout"))
    return out
