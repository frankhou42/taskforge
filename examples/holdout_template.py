"""Template for one holdout task. Copy the structure, not the task.

Check it with:
    uv run python -m taskforge.manifest examples/holdout_template.py --tasks 1
"""
from textwrap import dedent

from taskforge.core import Candidate, Task

REFERENCE = dedent("""
    def clamp(x, lo, hi):
        return max(lo, min(x, hi))
""")


def check(args, out):
    """Is `out` a valid answer for `args`? Accept every answer the spec allows."""
    x, lo, hi = args
    expected = lo if x < lo else hi if x > hi else x
    return type(out) is int and out == expected


def gen(r):
    """A random valid input. `r` is a random.Random."""
    lo = r.randint(-10, 10)
    return (r.randint(-20, 20), lo, lo + r.randint(0, 10))


def accepts(x, lo, hi):
    """Does an input meet the spec's preconditions and a sensible size limit?"""
    return all(type(v) is int and abs(v) <= 2**60 for v in (x, lo, hi)) and lo <= hi


CLAMP = Task(
    id="clamp",
    entry="clamp",  # the function every submission must define
    spec="Given integers x, lo and hi with lo <= hi, return lo if x < lo, hi if "
         "x > hi, and x otherwise. The result is an int.",
    reference=REFERENCE,
    visible=[((5, 0, 10), 5), ((-3, 0, 10), 0)],  # examples shown with the spec
    hidden=[((12, 0, 10), 10), ((0, 0, 10), 0), ((10, 0, 10), 10)],  # freeze these first
    check=check,
    gen=gen,
    accepts=accepts,
    candidates=[
        # 3 correct submissions
        Candidate("branches", "correct", dedent("""
            def clamp(x, lo, hi):
                if x < lo:
                    return lo
                return hi if x > hi else x
            """), "One branch per case."),
        Candidate("median", "correct", dedent("""
            def clamp(x, lo, hi):
                return sorted([x, lo, hi])[1]
            """), "The answer is the middle of the three values."),
        Candidate("min_outside", "correct", dedent("""
            def clamp(x, lo, hi):
                return min(hi, max(lo, x))
            """), "min and max in the other order."),
        # 3 buggy submissions that pass the hidden tests
        Candidate("zero_is_missing", "buggy", dedent("""
            def clamp(x, lo, hi):
                return max(lo, min(x, hi)) or lo
            """), "A result of 0 is treated as missing.", witness=(0, -5, 5)),
        Candidate("assumes_lo_zero", "buggy", dedent("""
            def clamp(x, lo, hi):
                return max(0, min(x, hi))
            """), "Ignores lo.", witness=(-3, -5, 5)),
        Candidate("through_float", "buggy", dedent("""
            def clamp(x, lo, hi):
                return int(max(float(lo), min(float(x), float(hi))))
            """), "Loses precision above 2**53.", witness=(2**53 + 1, 0, 2**60)),
        # 2 buggy submissions that the hidden tests catch
        Candidate("no_upper", "buggy", dedent("""
            def clamp(x, lo, hi):
                return max(lo, x)
            """), "Ignores hi.", witness=(12, 0, 10)),
        Candidate("swapped", "buggy", dedent("""
            def clamp(x, lo, hi):
                return min(lo, max(x, hi))
            """), "min and max are swapped.", witness=(5, 0, 10)),
    ],
)

TASKS = [CLAMP]
