"""Five extra development tasks for the experiment in DESIGN.md.

Each follows the holdout quota: 3 correct candidates, 3 buggy ones that pass
hidden_checker and 2 buggy ones that fail it. Public, so never evidence.
"""
import re
from textwrap import dedent as d

from ..core import Candidate as C
from ..core import Task, load

# ------------------------------------------------------------ compare_versions

_REF = d("""
def compare_versions(a, b):
    x, y = ([int(p) for p in v.split(".")] for v in (a, b))
    n = max(len(x), len(y))
    x += [0] * (n - len(x))
    y += [0] * (n - len(y))
    return (x > y) - (x < y)
""")
_ref_cv = load(_REF, "compare_versions")


def _gen_cv(r):
    def v():
        return ".".join(str(r.choice([0, 0, 1, 2, 10])) for _ in range(r.randint(1, 4)))
    return (v(), v())


COMPARE_VERSIONS = Task(
    id="compare_versions", entry="compare_versions",
    spec="a and b are version strings: one or more non-negative integers joined by "
         "'.', possibly with leading zeros. Compare them component by component as "
         "integers, treating missing components as 0. Return -1 if a < b, 0 if they "
         "are equal and 1 if a > b.",
    reference=_REF,
    visible=[(("1.2", "1.10"), -1), (("1.0", "1"), 0)],
    hidden=[(("2.0", "1.9"), 1), (("1.0.1", "1"), 1), (("3", "3"), 0), (("01", "1"), 0)],
    check=lambda args, out: type(out) is int and out == _ref_cv(*args),
    gen=_gen_cv,
    accepts=lambda a, b: all(type(v) is str and len(v) <= 100 and
                             re.fullmatch(r"[0-9]+(\.[0-9]+)*", v) for v in (a, b)),
    candidates=[
        C("zip_longest", "correct", d("""
            from itertools import zip_longest
            def compare_versions(a, b):
                for x, y in zip_longest(a.split("."), b.split("."), fillvalue="0"):
                    if int(x) != int(y):
                        return 1 if int(x) > int(y) else -1
                return 0
            """), "First differing component decides."),
        C("strip_zeros", "correct", d("""
            def compare_versions(a, b):
                def key(v):
                    parts = [int(p) for p in v.split(".")]
                    while parts and parts[-1] == 0:
                        parts.pop()
                    return parts
                x, y = key(a), key(b)
                return 0 if x == y else (1 if x > y else -1)
            """), "Drops trailing zero components, then compares lists."),
        C("index_loop", "correct", d("""
            def compare_versions(a, b):
                x, y = a.split("."), b.split(".")
                for i in range(max(len(x), len(y))):
                    p = int(x[i]) if i < len(x) else 0
                    q = int(y[i]) if i < len(y) else 0
                    if p < q:
                        return -1
                    if p > q:
                        return 1
                return 0
            """), "Index loop with 0 for missing components."),
        C("first_three", "buggy", d("""
            def compare_versions(a, b):
                def key(v):
                    return ([int(p) for p in v.split(".")] + [0, 0, 0])[:3]
                x, y = key(a), key(b)
                return (x > y) - (x < y)
            """), "Assumes major.minor.patch and ignores a fourth component.",
            witness=("1.0.0.1", "1")),
        C("packed_number", "buggy", d("""
            def compare_versions(a, b):
                def key(v):
                    total = 0
                    parts = [int(p) for p in v.split(".")]
                    for i in range(max(a.count("."), b.count(".")) + 1):
                        total = total * 1000 + (parts[i] if i < len(parts) else 0)
                    return total
                x, y = key(a), key(b)
                return (x > y) - (x < y)
            """), "Packs components in base 1000; a component >= 1000 overflows.",
            witness=("0.1000", "1")),
        C("zero_padded", "buggy", d("""
            def compare_versions(a, b):
                def key(v, n):
                    parts = v.split(".") + ["0"] * n
                    return [p.zfill(4) for p in parts[:n]]
                n = max(a.count("."), b.count(".")) + 1
                x, y = key(a, n), key(b, n)
                return (x > y) - (x < y)
            """), "Compares components as text padded to 4 characters, so 10000 "
                  "sorts before 9999.", witness=("10000", "9999")),
        C("string_compare", "buggy", d("""
            def compare_versions(a, b):
                return (a > b) - (a < b)
            """), "Compares as text.", witness=("1.2", "1.10")),
        C("zip_short", "buggy", d("""
            def compare_versions(a, b):
                for x, y in zip(a.split("."), b.split(".")):
                    if int(x) != int(y):
                        return 1 if int(x) > int(y) else -1
                return 0
            """), "zip stops at the shorter version.", witness=("1.0.1", "1")),
    ],
)

# ----------------------------------------------------------------------- top_k

_REF = d("""
def top_k(words, k):
    counts = {}
    for w in words:
        counts[w] = counts.get(w, 0) + 1
    return sorted(counts, key=lambda w: (-counts[w], w))[:k]
""")
_ref_tk = load(_REF, "top_k")

TOP_K = Task(
    id="top_k", entry="top_k",
    spec="Return the k most frequent distinct strings in words, most frequent first. "
         "Break ties in ascending string order. Strings are case-sensitive. k >= 0; "
         "if there are fewer than k distinct strings, return them all.",
    reference=_REF,
    visible=[((["b", "a", "b"], 1), ["b"]), ((["b", "a"], 2), ["a", "b"])],
    hidden=[((["x", "y", "y", "x", "z"], 2), ["x", "y"]), (([], 3), []),
            ((["c", "c", "a"], 5), ["c", "a"])],
    check=lambda args, out: type(out) is list and out == _ref_tk(*args),
    gen=lambda r: ([r.choice(["a", "b", "c", "B", "aa"]) for _ in range(r.randint(0, 10))],
                   r.randint(0, 4)),
    accepts=lambda words, k: type(words) is list and len(words) <= 200
    and all(type(w) is str and len(w) <= 50 for w in words)
    and type(k) is int and 0 <= k <= 1000,
    candidates=[
        C("heap", "correct", d("""
            import heapq
            from collections import Counter
            def top_k(words, k):
                c = Counter(words)
                return heapq.nsmallest(k, c, key=lambda w: (-c[w], w))
            """), "nsmallest on (-count, word)."),
        C("two_sorts", "correct", d("""
            from collections import Counter
            def top_k(words, k):
                c = Counter(words)
                out = sorted(c)
                out.sort(key=c.get, reverse=True)
                return out[:k]
            """), "Sort by word, then a stable sort by count."),
        C("sorted_most_common", "correct", d("""
            from collections import Counter
            def top_k(words, k):
                return [w for w, _ in Counter(sorted(words)).most_common(k)]
            """), "most_common keeps insertion order on ties, and insertion is sorted."),
        C("lowercases", "buggy", d("""
            from collections import Counter
            def top_k(words, k):
                c = Counter(w.lower() for w in words)
                return sorted(c, key=lambda w: (-c[w], w))[:k]
            """), "Folds case; the spec is case-sensitive.", witness=(["A", "a"], 2)),
        C("string_counts", "buggy", d("""
            from collections import Counter
            def top_k(words, k):
                c = Counter(words)
                return sorted(sorted(c), key=lambda w: str(c[w]), reverse=True)[:k]
            """), "Compares counts as text, so 2 beats 10.",
            witness=(["a"] * 10 + ["b"] * 2, 1)),
        C("k_or_none", "buggy", d("""
            from collections import Counter
            def top_k(words, k):
                c = Counter(words)
                return sorted(c, key=lambda w: (-c[w], w))[:k or None]
            """), "k = 0 returns everything.", witness=(["a"], 0)),
        C("reverse_ties", "buggy", d("""
            from collections import Counter
            def top_k(words, k):
                c = Counter(words)
                return sorted(c, key=lambda w: (c[w], w), reverse=True)[:k]
            """), "Ties come out in descending order.", witness=(["b", "a"], 2)),
        C("first_seen_ties", "buggy", d("""
            from collections import Counter
            def top_k(words, k):
                return [w for w, _ in Counter(words).most_common(k)]
            """), "Ties come out in first-seen order.", witness=(["b", "a"], 2)),
    ],
)

# -------------------------------------------------------------------- balanced

_REF = d("""
def balanced(s):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for c in s:
        if c in "([{":
            stack.append(c)
        elif c in pairs:
            if not stack or stack.pop() != pairs[c]:
                return False
    return not stack
""")
_ref_bal = load(_REF, "balanced")

BALANCED = Task(
    id="balanced", entry="balanced",
    spec="Return True if the brackets in s, of the kinds (), [] and {}, are all "
         "matched and properly nested, else False. Ignore every other character.",
    reference=_REF,
    visible=[(("([])",), True), (("(]",), False)],
    hidden=[(("",), True), (("(",), False), (("a(b)c",), True), (("([)]",), False),
            ((")",), False)],
    check=lambda args, out: type(out) is bool and out == _ref_bal(*args),
    gen=lambda r: ("".join(r.choice("()[]{}a") for _ in range(r.randint(0, 8))),),
    accepts=lambda s: type(s) is str and len(s) <= 500,
    candidates=[
        C("expected_closers", "correct", d("""
            def balanced(s):
                close = {"(": ")", "[": "]", "{": "}"}
                want = []
                for c in s:
                    if c in close:
                        want.append(close[c])
                    elif c in ")]}":
                        if not want or want.pop() != c:
                            return False
                return not want
            """), "Stack of expected closers."),
        C("erase_pairs", "correct", d("""
            def balanced(s):
                s = "".join(c for c in s if c in "()[]{}")
                prev = None
                while s != prev:
                    prev = s
                    for p in ("()", "[]", "{}"):
                        s = s.replace(p, "")
                return s == ""
            """), "Erases adjacent pairs until nothing changes."),
        C("index_stack", "correct", d("""
            def balanced(s):
                stack = []
                for c in s:
                    i = "([{)]}".find(c)
                    if i < 0:
                        continue
                    if i < 3:
                        stack.append(i)
                    elif not stack or stack.pop() != i - 3:
                        return False
                return len(stack) == 0
            """), "Stack of bracket kinds."),
        C("forgets_braces", "buggy", d("""
            def balanced(s):
                pairs = {")": "(", "]": "["}
                stack = []
                for c in s:
                    if c in "([":
                        stack.append(c)
                    elif c in pairs:
                        if not stack or stack.pop() != pairs[c]:
                            return False
                return not stack
            """), "Ignores curly braces.", witness=("{",)),
        C("three_passes", "buggy", d("""
            def balanced(s):
                s = "".join(c for c in s if c in "()[]{}")
                for _ in range(3):
                    for p in ("()", "[]", "{}"):
                        s = s.replace(p, "")
                return s == ""
            """), "Erases pairs only three times, so deep nesting fails.",
            witness=("(((())))",)),
        C("angle_brackets", "buggy", d("""
            def balanced(s):
                pairs = {")": "(", "]": "[", "}": "{", ">": "<"}
                stack = []
                for c in s:
                    if c in "([{<":
                        stack.append(c)
                    elif c in pairs:
                        if not stack or stack.pop() != pairs[c]:
                            return False
                return not stack
            """), "Also matches <>, which the spec says to ignore.", witness=("<",)),
        C("counts_only", "buggy", d("""
            def balanced(s):
                return all(s.count(a) == s.count(b) for a, b in ("()", "[]", "{}"))
            """), "Counts brackets and ignores nesting.", witness=("([)]",)),
        C("no_final_check", "buggy", d("""
            def balanced(s):
                pairs = {")": "(", "]": "[", "}": "{"}
                stack = []
                for c in s:
                    if c in "([{":
                        stack.append(c)
                    elif c in pairs:
                        if not stack or stack.pop() != pairs[c]:
                            return False
                return True
            """), "Never checks for brackets left open.", witness=("(",)),
    ],
)

# --------------------------------------------------------------------- to_base

_REF = d("""
def to_base(n, b):
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    if n == 0:
        return "0"
    m, out = abs(n), []
    while m:
        m, r = divmod(m, b)
        out.append(digits[r])
    return ("-" if n < 0 else "") + "".join(reversed(out))
""")

TO_BASE = Task(
    id="to_base", entry="to_base",
    spec="Write the integer n in base b (2 <= b <= 36) using digits 0-9 then a-z. "
         "Negative numbers start with '-'. There are no leading zeros; 0 is '0'.",
    reference=_REF,
    visible=[((10, 2), "1010"), ((255, 16), "ff")],
    hidden=[((0, 2), "0"), ((-5, 2), "-101"), ((35, 36), "z"), ((8, 8), "10")],
    # Ground truth comes from the independent string -> int direction.
    check=lambda args, out: type(out) is str and len(out) > 0
    and re.fullmatch(r"0|-?[1-9a-z][0-9a-z]*", out) is not None and int(out, args[1]) == args[0],
    gen=lambda r: (r.randint(-1000, 1000), r.randint(2, 36)),
    accepts=lambda n, b: type(n) is int and abs(n) <= 10**40 and type(b) is int
    and 2 <= b <= 36,
    candidates=[
        C("recursive", "correct", d("""
            def to_base(n, b):
                if n < 0:
                    return "-" + to_base(-n, b)
                d = "0123456789abcdefghijklmnopqrstuvwxyz"
                return d[n] if n < b else to_base(n // b, b) + d[n % b]
            """), "Recursion on n // b."),
        C("prepend", "correct", d("""
            import string
            def to_base(n, b):
                table = string.digits + string.ascii_lowercase
                sign, n, s = ("-" if n < 0 else ""), abs(n), ""
                while True:
                    s = table[n % b] + s
                    n //= b
                    if n == 0:
                        return sign + s
            """), "Do-while loop, so 0 needs no special case."),
        C("largest_power", "correct", d("""
            def to_base(n, b):
                d = "0123456789abcdefghijklmnopqrstuvwxyz"
                m, p = abs(n), 1
                while p * b <= m:
                    p *= b
                out = "-" if n < 0 else ""
                while p:
                    out += d[m // p]
                    m %= p
                    p //= b
                return out
            """), "Finds the largest power with integers, then divides down."),
        C("float_division", "buggy", d("""
            def to_base(n, b):
                d = "0123456789abcdefghijklmnopqrstuvwxyz"
                if n == 0:
                    return "0"
                m, s = abs(n), ""
                while m:
                    s = d[m % b] + s
                    m = int(m / b)
                return ("-" if n < 0 else "") + s
            """), "int(m / b) goes through a float and is wrong for large n.",
            witness=(10**18 - 1, 10)),
        C("float_log", "buggy", d("""
            import math
            def to_base(n, b):
                d = "0123456789abcdefghijklmnopqrstuvwxyz"
                if n == 0:
                    return "0"
                m = abs(n)
                out = "-" if n < 0 else ""
                for i in range(int(math.log(m, b)), -1, -1):
                    out += d[m // b ** i]
                    m %= b ** i
                return out
            """), "math.log(243, 3) is 4.99..., so some exact powers lose a digit.",
            witness=(243, 3)),
        C("hex_shortcut", "buggy", d("""
            def to_base(n, b):
                if b == 16:
                    return hex(n)[2:]
                d = "0123456789abcdefghijklmnopqrstuvwxyz"
                if n == 0:
                    return "0"
                m, s = abs(n), ""
                while m:
                    s = d[m % b] + s
                    m //= b
                return ("-" if n < 0 else "") + s
            """), "hex(-255)[2:] is 'xff'.", witness=(-255, 16)),
        C("empty_zero", "buggy", d("""
            def to_base(n, b):
                d = "0123456789abcdefghijklmnopqrstuvwxyz"
                m, s = abs(n), ""
                while m:
                    s = d[m % b] + s
                    m //= b
                return ("-" if n < 0 else "") + s
            """), "Returns an empty string for 0.", witness=(0, 2)),
        C("drops_sign", "buggy", d("""
            def to_base(n, b):
                d = "0123456789abcdefghijklmnopqrstuvwxyz"
                m, s = abs(n), ""
                while m:
                    s = d[m % b] + s
                    m //= b
                return s or "0"
            """), "Loses the minus sign.", witness=(-5, 2)),
    ],
)

# ------------------------------------------------------------------- wrap_text

_REF = d("""
def wrap_text(text, width):
    lines = []
    for w in text.split():
        if lines and len(lines[-1]) + 1 + len(w) <= width:
            lines[-1] += " " + w
        else:
            lines.append(w)
    return lines
""")
_ref_wrap = load(_REF, "wrap_text")

WRAP_TEXT = Task(
    id="wrap_text", entry="wrap_text",
    spec="Split text into words on whitespace (as str.split() does) and fill lines "
         "greedily: put as many words on each line as fit in width characters "
         "(width >= 1), joined by single spaces. Never split a word; a word longer "
         "than width gets a line of its own. Return the list of lines, [] if there "
         "are no words.",
    reference=_REF,
    visible=[(("the cat sat", 7), ["the cat", "sat"]), (("a b", 1), ["a", "b"])],
    hidden=[(("", 5), []), (("hello", 3), ["hello"]), (("aa bb cc", 5), ["aa bb", "cc"]),
            (("a  b", 10), ["a b"])],
    check=lambda args, out: type(out) is list and out == _ref_wrap(*args),
    gen=lambda r: ("".join(r.choice(["a", "to", "cat", "x-y", "longword"])
                           + r.choice([" ", " ", "  ", "\n"])
                           for _ in range(r.randint(0, 6))), r.randint(1, 12)),
    accepts=lambda text, width: type(text) is str and len(text) <= 500
    and type(width) is int and 1 <= width <= 1000,
    candidates=[
        C("word_list", "correct", d("""
            def wrap_text(text, width):
                lines, cur, size = [], [], 0
                for w in text.split():
                    if cur and size + 1 + len(w) > width:
                        lines.append(" ".join(cur))
                        cur, size = [], 0
                    size += len(w) + (1 if cur else 0)
                    cur.append(w)
                if cur:
                    lines.append(" ".join(cur))
                return lines
            """), "Collects words and tracks the line length."),
        C("stdlib", "correct", d("""
            import textwrap
            def wrap_text(text, width):
                return textwrap.wrap(" ".join(text.split()), width,
                                     break_long_words=False, break_on_hyphens=False)
            """), "textwrap with word and hyphen breaking turned off."),
        C("two_pointer", "correct", d("""
            def wrap_text(text, width):
                words, i, out = text.split(), 0, []
                while i < len(words):
                    j = i + 1
                    while j < len(words) and len(" ".join(words[i:j + 1])) <= width:
                        j += 1
                    out.append(" ".join(words[i:j]))
                    i = j
                return out
            """), "Extends each line as far as it fits."),
        C("breaks_hyphens", "buggy", d("""
            import textwrap
            def wrap_text(text, width):
                return textwrap.wrap(" ".join(text.split()), width,
                                     break_long_words=False)
            """), "textwrap splits words at hyphens by default.",
            witness=("aa-bb c", 4)),
        C("spaces_only", "buggy", d("""
            def wrap_text(text, width):
                lines = []
                for w in text.split(" "):
                    if not w:
                        continue
                    if lines and len(lines[-1]) + 1 + len(w) <= width:
                        lines[-1] += " " + w
                    else:
                        lines.append(w)
                return lines
            """), "Splits on spaces only, not newlines or tabs.", witness=("a\nb", 5)),
        C("byte_length", "buggy", d("""
            def wrap_text(text, width):
                def size(s):
                    return len(s.encode("utf-8"))
                lines = []
                for w in text.split():
                    if lines and size(lines[-1]) + 1 + size(w) <= width:
                        lines[-1] += " " + w
                    else:
                        lines.append(w)
                return lines
            """), "Measures bytes, not characters.", witness=("é é", 3)),
        C("strict_less", "buggy", d("""
            def wrap_text(text, width):
                lines = []
                for w in text.split():
                    if lines and len(lines[-1]) + 1 + len(w) < width:
                        lines[-1] += " " + w
                    else:
                        lines.append(w)
                return lines
            """), "A line of exactly width characters is split.",
            witness=("the cat sat", 7)),
        C("leading_blank", "buggy", d("""
            def wrap_text(text, width):
                lines, cur = [], ""
                for w in text.split():
                    if len(cur) + len(w) + (1 if cur else 0) <= width:
                        cur = cur + " " + w if cur else w
                    else:
                        lines.append(cur)
                        cur = w
                return lines + [cur] if cur else lines
            """), "A first word longer than width leaves an empty first line.",
            witness=("hello", 3)),
    ],
)

TASKS = [COMPARE_VERSIONS, TOP_K, BALANCED, TO_BASE, WRAP_TEXT]
