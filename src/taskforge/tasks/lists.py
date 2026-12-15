"""List and number tasks."""
import math
from fractions import Fraction
from textwrap import dedent as d

from ..core import Candidate as C
from ..core import Task, load

# ---------------------------------------------------------------- second_largest

_REF = d("""
def second_largest(nums):
    distinct = sorted(set(nums))
    return distinct[-2] if len(distinct) >= 2 else None
""")
_ref = load(_REF, "second_largest")

SECOND_LARGEST = Task(
    id="second_largest",
    entry="second_largest",
    spec="Return the second largest distinct value in nums, or None if nums has "
         "fewer than two distinct values.",
    reference=_REF,
    visible=[(([3, 1, 2],), 2), (([5, 5],), None)],
    hidden=[(([1, 2, 3, 4],), 3), (([4, 4, 3],), 3), (([-1, -2],), -2),
            (([7],), None), (([],), None), (([2, 2, 1, 1],), 1)],
    check=lambda args, out: out == _ref(*args),
    gen=lambda r: ([r.randint(-5, 5) for _ in range(r.randint(0, 8))],),
    candidates=[
        C("one_pass", "correct", d("""
            def second_largest(nums):
                first = second = None
                for x in nums:
                    if first is None or x > first:
                        first, second = x, first
                    elif x != first and (second is None or x > second):
                        second = x
                return second
            """), "Single pass tracking the top two distinct values, None as 'unset'."),
        C("zero_sentinel", "buggy", d("""
            def second_largest(nums):
                first = second = 0
                for x in nums:
                    if x > first:
                        first, second = x, first
                    elif first > x > second:
                        second = x
                return second if second != 0 else None
            """), "Uses 0 as 'unset', so all-negative inputs and a real answer of 0 "
                  "are wrong.", witness=([-1, -2],)),
        C("index_error", "buggy", d("""
            def second_largest(nums):
                if len(nums) < 2:
                    return None
                return sorted(set(nums))[-2]
            """), "Checks len(nums), not the number of distinct values; [5, 5] raises "
                  "IndexError.", witness=([5, 5],)),
        C("falsy_zero", "buggy", d("""
            import heapq
            def second_largest(nums):
                top = heapq.nlargest(2, set(nums))
                return top[1] if len(top) == 2 and top[1] else None
            """), "`and top[1]` treats a second-largest of 0 as missing.",
            witness=([1, 0],)),
    ],
)

# ---------------------------------------------------------------- merge_intervals

_REF = d("""
def merge_intervals(intervals):
    merged = []
    for s, e in sorted(intervals):
        if merged and s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return merged
""")
_ref_merge = load(_REF, "merge_intervals")


def _check_merge(args, out):
    return isinstance(out, list) and [tuple(p) for p in out] == [
        tuple(p) for p in _ref_merge(*args)]


def _gen_merge(r):
    out = []
    for _ in range(r.randint(0, 6)):
        s = r.randint(0, 10)
        out.append([s, s + r.randint(0, 4)])
    return (out,)


MERGE_INTERVALS = Task(
    id="merge_intervals",
    entry="merge_intervals",
    spec="Given closed intervals [start, end] (start <= end) in any order, merge "
         "the overlapping ones. Intervals that touch, like [1, 2] and [2, 3], "
         "overlap. Return a list of the merged intervals sorted by start, each a "
         "two-element sequence (start, end). Example: [[1, 3], [2, 6], [8, 10]] -> "
         "[[1, 6], [8, 10]].",
    reference=_REF,
    visible=[(([[1, 3], [2, 6], [8, 10]],), [[1, 6], [8, 10]]),
             (([[1, 4], [5, 6]],), [[1, 4], [5, 6]])],
    hidden=[(([],), []), (([[1, 2], [2, 3]],), [[1, 3]]),
            (([[8, 10], [1, 3], [2, 6]],), [[1, 6], [8, 10]]),
            (([[5, 5]],), [[5, 5]]), (([[1, 4], [0, 0]],), [[0, 0], [1, 4]])],
    check=_check_merge,
    gen=_gen_merge,
    candidates=[
        C("sort_by_start", "correct", d("""
            def merge_intervals(intervals):
                out = []
                for s, e in sorted(intervals, key=lambda p: p[0]):
                    if out and s <= out[-1][1]:
                        out[-1][1] = max(out[-1][1], e)
                    else:
                        out.append([s, e])
                return out
            """), "Standard sort-then-sweep."),
        C("tuples", "correct", d("""
            def merge_intervals(intervals):
                out = []
                for s, e in sorted(map(tuple, intervals)):
                    if out and s <= out[-1][1]:
                        out[-1] = (out[-1][0], max(out[-1][1], e))
                    else:
                        out.append((s, e))
                return out
            """), "Same algorithm, returns (start, end) tuples, which the spec allows."),
        C("strict_less", "buggy", d("""
            def merge_intervals(intervals):
                out = []
                for s, e in sorted(intervals):
                    if out and s < out[-1][1]:
                        out[-1][1] = max(out[-1][1], e)
                    else:
                        out.append([s, e])
                return out
            """), "`<` instead of `<=`: touching intervals are not merged.",
            witness=([[1, 2], [2, 3]],)),
        C("no_sort", "buggy", d("""
            def merge_intervals(intervals):
                out = []
                for s, e in intervals:
                    if out and s <= out[-1][1]:
                        out[-1][1] = max(out[-1][1], e)
                    else:
                        out.append([s, e])
                return out
            """), "Assumes the input is already sorted.", witness=([[2, 3], [0, 1]],)),
        C("no_max", "buggy", d("""
            def merge_intervals(intervals):
                out = []
                for s, e in sorted(intervals):
                    if out and s <= out[-1][1]:
                        out[-1][1] = e
                    else:
                        out.append([s, e])
                return out
            """), "Overwrites the end instead of taking max; an interval contained in "
                  "the previous one shrinks it.", witness=([[1, 10], [2, 3]],)),
    ],
)

# ---------------------------------------------------------------------- average


def _true_mean(nums):
    if not nums:
        return 0.0
    return float(sum(Fraction(x) for x in nums) / len(nums))


_REF = d("""
def average(nums):
    return sum(nums) / len(nums) if nums else 0.0
""")

AVERAGE = Task(
    id="average",
    entry="average",
    spec="Return the arithmetic mean of a list of numbers as a float. Return 0.0 "
         "for an empty list.",
    reference=_REF,
    visible=[(([1, 2, 3, 4],), 2.5), (([5],), 5.0)],
    hidden=[(([],), 0.0), (([0.1, 0.2, 0.3],), 0.19999999999999998),
            (([-1, 1],), 0.0), (([1, 2],), 1.5)],
    check=lambda args, out: isinstance(out, float) and math.isclose(
        out, _true_mean(args[0]), rel_tol=1e-9, abs_tol=1e-12),
    gen=lambda r: ([r.choice([r.randint(-9, 9), round(r.uniform(-10, 10), 1)])
                    for _ in range(r.randint(0, 6))],),
    candidates=[
        C("sum_len", "correct", d("""
            def average(nums):
                if not nums:
                    return 0.0
                return sum(nums) / len(nums)
            """), "Direct definition."),
        C("fsum", "correct", d("""
            import math
            def average(nums):
                return math.fsum(nums) / len(nums) if nums else 0.0
            """), "Exactly rounded math.fsum; matches the reference on these inputs."),
        C("running_total", "correct", d("""
            def average(nums):
                total = 0.0
                for x in nums:
                    total += x
                return total / len(nums) if nums else 0.0
            """), "Plain left-to-right addition: [0.1, 0.2, 0.3] gives "
                  "0.20000000000000004 where the reference's sum() (compensated "
                  "since Python 3.12) gives 0.19999999999999998. Both are within "
                  "1e-16 of the true mean 0.2."),
        C("floor_div", "buggy", d("""
            def average(nums):
                return sum(nums) // len(nums) if nums else 0.0
            """), "Floor division.", witness=([1, 2],)),
        C("empty_crash", "buggy", d("""
            def average(nums):
                return sum(nums) / len(nums)
            """), "ZeroDivisionError on an empty list.", witness=([],)),
    ],
)

# ------------------------------------------------------------------------ chunk

_REF = d("""
def chunk(lst, k):
    return [lst[i:i + k] for i in range(0, len(lst), k)]
""")
_ref_chunk = load(_REF, "chunk")

CHUNK = Task(
    id="chunk",
    entry="chunk",
    spec="Split lst into consecutive chunks of length k (k >= 1) and return them "
         "as a list of lists; the last chunk may be shorter. Do not modify lst.",
    reference=_REF,
    visible=[(([1, 2, 3, 4], 2), [[1, 2], [3, 4]]),
             ((["a", "b", "c"], 1), [["a"], ["b"], ["c"]])],
    hidden=[(([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]]), (([], 3), []),
            (([1, 2], 5), [[1, 2]])],
    check=lambda args, out: isinstance(out, list)
    and all(isinstance(c, list) for c in out) and out == _ref_chunk(*args),
    gen=lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 9))], r.randint(1, 4)),
    forbid_mutation=True,
    candidates=[
        C("loop", "correct", d("""
            def chunk(lst, k):
                out = []
                for i in range(0, len(lst), k):
                    out.append(list(lst[i:i + k]))
                return out
            """), "Explicit loop over slices."),
        C("drops_tail", "buggy", d("""
            def chunk(lst, k):
                return [lst[i:i + k] for i in range(0, len(lst) - k + 1, k)]
            """), "Range stops early and drops the short final chunk.",
            witness=([1, 2, 3], 2)),
        C("destructive", "buggy", d("""
            def chunk(lst, k):
                out = []
                while lst:
                    out.append(lst[:k])
                    del lst[:k]
                return out
            """), "Right answer, but empties the caller's list, which the spec "
                  "forbids.", witness=([1, 2, 3], 2)),
    ],
)

# ------------------------------------------------------------------ first_index

_REF = d("""
from bisect import bisect_left
def first_index(nums, target):
    i = bisect_left(nums, target)
    return i if i < len(nums) and nums[i] == target else -1
""")
_ref_first = load(_REF, "first_index")

FIRST_INDEX = Task(
    id="first_index",
    entry="first_index",
    spec="nums is sorted in non-decreasing order and may contain duplicates. "
         "Return the index of the first occurrence of target, or -1 if absent.",
    reference=_REF,
    visible=[(([1, 3, 5, 7], 5), 2), (([1, 3, 5, 7], 4), -1)],
    hidden=[(([], 1), -1), (([2, 2, 2], 2), 0), (([1, 2, 2, 2, 3], 2), 1),
            (([1, 2, 3], 3), 2), (([1], 1), 0), (([1, 2, 3], 0), -1),
            (([1, 2, 3], 4), -1)],
    check=lambda args, out: out == _ref_first(*args),
    gen=lambda r: (sorted(r.randint(0, 5) for _ in range(r.randint(0, 8))),
                   r.randint(0, 6)),
    candidates=[
        C("lower_bound", "correct", d("""
            def first_index(nums, target):
                lo, hi = 0, len(nums) - 1
                while lo < hi:
                    mid = (lo + hi) // 2
                    if nums[mid] < target:
                        lo = mid + 1
                    else:
                        hi = mid
                return lo if nums and nums[lo] == target else -1
            """), "Lower-bound search over [0, n-1]; if every value is < target it "
                  "ends at n-1 and the final equality check returns -1."),
        C("any_match", "buggy", d("""
            def first_index(nums, target):
                lo, hi = 0, len(nums) - 1
                while lo <= hi:
                    mid = (lo + hi) // 2
                    if nums[mid] == target:
                        return mid
                    if nums[mid] < target:
                        lo = mid + 1
                    else:
                        hi = mid - 1
                return -1
            """), "Classic binary search: returns some occurrence, not the first.",
            witness=([2, 2, 2], 2)),
        C("no_progress", "buggy", d("""
            def first_index(nums, target):
                lo, hi = 0, len(nums)
                while lo < hi:
                    mid = (lo + hi) // 2
                    if nums[mid] < target:
                        lo = mid
                    else:
                        hi = mid
                return lo if lo < len(nums) and nums[lo] == target else -1
            """), "`lo = mid` instead of `mid + 1`: loops forever once hi == lo + 1 "
                  "and nums[lo] < target.", witness=([1, 3, 5, 7], 5)),
    ],
)

# ------------------------------------------------------------------------ dedupe

_REF = d("""
def dedupe(items):
    return list(dict.fromkeys(items))
""")
_ref_dedupe = load(_REF, "dedupe")

DEDUPE = Task(
    id="dedupe",
    entry="dedupe",
    spec="Return a new list with duplicates removed, keeping the first occurrence "
         "of each item in its original order. Items are hashable. Do not modify "
         "the input.",
    reference=_REF,
    visible=[(([1, 2, 1],), [1, 2]), (([3, 3],), [3])],
    hidden=[(([3, 1, 3, 2],), [3, 1, 2]), (([],), []), ((["b", "a", "b"],), ["b", "a"]),
            (([1, "1", 1.0],), [1, "1"])],
    check=lambda args, out: isinstance(out, list) and out == _ref_dedupe(*args),
    gen=lambda r: ([r.randint(0, 5) for _ in range(r.randint(0, 8))],),
    forbid_mutation=True,
    candidates=[
        C("seen_set", "correct", d("""
            def dedupe(items):
                seen, out = set(), []
                for x in items:
                    if x not in seen:
                        seen.add(x)
                        out.append(x)
                return out
            """), "Seen-set loop."),
        C("sorted_by_index", "correct", d("""
            def dedupe(items):
                return sorted(set(items), key=items.index)
            """), "O(n^2) but correct: orders distinct items by first index."),
        C("set_order", "buggy", d("""
            def dedupe(items):
                return list(set(items))
            """), "Loses order. Small ints happen to come out sorted, so the visible "
                  "examples pass.", witness=([3, 1, 3, 2],)),
    ],
)

# --------------------------------------------------------------------------- fib

_REF = d("""
def fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
""")
_ref_fib = load(_REF, "fib")

FIB = Task(
    id="fib",
    entry="fib",
    spec="Return the n-th Fibonacci number for n >= 0, with fib(0) = 0 and "
         "fib(1) = 1. The result must be exact.",
    reference=_REF,
    visible=[((0,), 0), ((1,), 1), ((10,), 55)],
    hidden=[((2,), 1), ((20,), 6765), ((35,), 9227465), ((50,), 12586269025)],
    check=lambda args, out: type(out) is int and out == _ref_fib(*args),
    gen=lambda r: (r.randint(0, 24),),  # small: the naive candidate must finish
    candidates=[
        C("iterative", "correct", d("""
            def fib(n):
                if n < 2:
                    return n
                prev, cur = 0, 1
                for _ in range(n - 1):
                    prev, cur = cur, prev + cur
                return cur
            """), "Iterative."),
        C("naive_recursive", "correct", d("""
            def fib(n):
                return n if n < 2 else fib(n - 1) + fib(n - 2)
            """), "Exponential time but correct. The spec sets no time limit, so a "
                  "timeout here is a spec/grader mismatch, not a wrong answer."),
        C("binet_float", "buggy", d("""
            import math
            def fib(n):
                phi = (1 + math.sqrt(5)) / 2
                return round(phi ** n / math.sqrt(5))
            """), "Closed form in floating point: exact up to n = 70, wrong from 71.",
            witness=(71,)),
        C("off_by_one", "buggy", d("""
            def fib(n):
                a, b = 1, 1
                for _ in range(n):
                    a, b = b, a + b
                return a
            """), "Starts the sequence at 1, 1.", witness=(0,)),
    ],
)

TASKS = [SECOND_LARGEST, MERGE_INTERVALS, AVERAGE, CHUNK, FIRST_INDEX, DEDUPE, FIB]
