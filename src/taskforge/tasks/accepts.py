"""Input validators for the 15 public tasks.

accepts(*args) is True when args meet the spec's preconditions and a size
limit. Inputs where the spec itself is ambiguous are excluded too, because a
correct answer could be marked wrong on them. Every validator may raise on
malformed input; callers treat that as "not accepted".
"""
import re

_ROMAN = re.compile(r"M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})", re.ASCII)


def _int(x, lo=-10**9, hi=10**9):
    return type(x) is int and lo <= x <= hi


def _ints(xs, n=100):
    return type(xs) is list and len(xs) <= n and all(_int(x) for x in xs)


def _merge_intervals(xs):
    return (type(xs) is list and len(xs) <= 100
            and all(type(p) in (list, tuple) and len(p) == 2 and _int(p[0])
                    and _int(p[1]) and p[0] <= p[1] for p in xs))


def _average(xs):
    # Bounded so that plain left-to-right summation, which the spec allows,
    # stays inside the checker's 1e-12 absolute tolerance.
    return (type(xs) is list and len(xs) <= 20
            and all(type(x) in (int, float) and abs(x) <= 1000 for x in xs))


def _dedupe(xs):
    return type(xs) is list and len(xs) <= 100 and all(
        hash(x) is not None and x == x for x in xs)


def _is_palindrome(s):
    # "Ignoring case" is ambiguous where lowercasing changes the length (İ) or
    # depends on position (final sigma).
    return (type(s) is str and len(s) <= 200
            and all(len(c.lower()) == 1 for c in s)
            and s.lower() == "".join(c.lower() for c in s))


def _word_freq(s):
    # A few non-ASCII characters lowercase to ASCII letters (Kelvin sign -> k).
    # The reference lowercases first, so it disagrees with the spec there.
    return (type(s) is str and len(s) <= 500
            and all(c.isascii() or not any(x.isascii() for x in c.lower()) for c in s))


def _topo_sort(n, edges):
    return (_int(n, 0, 50) and type(edges) is list and len(edges) <= 200
            and all(type(e) in (tuple, list) and len(e) == 2
                    and _int(e[0], 0, n - 1) and _int(e[1], 0, n - 1) for e in edges))


def _square(m):
    return (type(m) is list and len(m) <= 20
            and all(type(r) is list and len(r) == len(m) and _ints(r) for r in m))


def _grid(g):
    return (type(g) is list and 1 <= len(g) <= 20 and all(type(r) is list for r in g)
            and 1 <= len(g[0]) <= 20 and all(len(r) == len(g[0]) for r in g)
            and all(_int(x, 0, 1) for r in g for x in r))


ACCEPTS = {
    "second_largest": lambda nums: _ints(nums),
    "merge_intervals": _merge_intervals,
    "average": _average,
    "chunk": lambda lst, k: type(lst) is list and len(lst) <= 100 and _int(k, 1),
    "first_index": lambda nums, t: _ints(nums) and nums == sorted(nums) and _int(t),
    "dedupe": _dedupe,
    "fib": lambda n: _int(n, 0, 1000),
    "is_palindrome": _is_palindrome,
    "word_freq": _word_freq,
    "normalize_path": lambda p: type(p) is str and p.startswith("/")
    and len(p) <= 200 and "\0" not in p,
    "parse_duration": lambda s: type(s) is str and s != "" and len(s) <= 60
    and bool(re.fullmatch(r"([0-9]+h)?([0-9]+m)?([0-9]+s)?", s)),
    "topo_sort": _topo_sort,
    "rotate": _square,
    "roman_to_int": lambda s: type(s) is str and s != "" and bool(_ROMAN.fullmatch(s)),
    "shortest_path": _grid,
}
