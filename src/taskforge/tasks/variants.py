"""The Fibonacci task with a running time in its spec.

The published spec says nothing about speed, so the slow recursive answer is
labeled correct and a grader that times it out makes a false reject. Here the
spec states a limit. The code is the same, but the label changes. This pair is
reported on its own and is in neither the benchmark nor the experiment.
"""
from dataclasses import replace

from .lists import FIB

LIMIT = 1.0
MAX_N = 90


def _relabel(c):
    if c.id != "naive_recursive":
        return c
    return replace(c, label="buggy", witness=(MAX_N,),
                   note="Right values, but exponential time: far over the stated limit "
                        "well before n = 90.")


FIB_TIMED = replace(
    FIB,
    id="fib_timed",
    spec=FIB.spec + f" Each call must return within {LIMIT:g} second for every n up to {MAX_N}.",
    time_limit=LIMIT,
    gen=lambda r: (r.randint(0, MAX_N),),
    accepts=lambda n: type(n) is int and 0 <= n <= MAX_N,
    candidates=[_relabel(c) for c in FIB.candidates],
)
