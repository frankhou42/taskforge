"""String-processing tasks."""
from textwrap import dedent as d

from ..core import Candidate as C
from ..core import Task, load

# ---------------------------------------------------------------- is_palindrome

_REF = d("""
def is_palindrome(s):
    t = [c.lower() for c in s if c.isalnum()]
    return t == t[::-1]
""")
_ref_pal = load(_REF, "is_palindrome")

IS_PALINDROME = Task(
    id="is_palindrome",
    entry="is_palindrome",
    spec="Return True if s reads the same forwards and backwards after keeping "
         "only alphanumeric characters (as defined by str.isalnum) and ignoring "
         "case, else False. The empty string is a palindrome.",
    reference=_REF,
    visible=[(("A man, a plan, a canal: Panama",), True), (("race a car",), False)],
    hidden=[(("",), True), ((" ",), True), (("0P",), False), (("ab_a",), True),
            (("No 'x' in Nixon",), True)],
    check=lambda args, out: type(out) is bool and out == _ref_pal(*args),
    gen=lambda r: ("".join(r.choice("aAbB01 ,.é") for _ in range(r.randint(0, 7))),),
    candidates=[
        C("filter_lower", "correct", d("""
            def is_palindrome(s):
                t = "".join(c for c in s if c.isalnum()).lower()
                return t == t[::-1]
            """), "Filter, lowercase, compare with the reverse."),
        C("two_pointer", "correct", d("""
            def is_palindrome(s):
                i, j = 0, len(s) - 1
                while i < j:
                    if not s[i].isalnum():
                        i += 1
                    elif not s[j].isalnum():
                        j -= 1
                    elif s[i].lower() != s[j].lower():
                        return False
                    else:
                        i += 1
                        j -= 1
                return True
            """), "Two pointers skipping non-alphanumerics."),
        C("letters_only", "buggy", d("""
            def is_palindrome(s):
                t = [c.lower() for c in s if c.isalpha()]
                return t == t[::-1]
            """), "isalpha drops digits.", witness=("1a2",)),
        C("no_filter", "buggy", d("""
            def is_palindrome(s):
                s = s.lower()
                return s == s[::-1]
            """), "Forgets to drop punctuation and spaces.",
            witness=("A man, a plan, a canal: Panama",)),
        C("ascii_regex", "buggy", d("""
            import re
            def is_palindrome(s):
                t = re.sub(r"[^a-z0-9]", "", s.lower())
                return t == t[::-1]
            """), "The common regex answer drops non-ASCII letters, which "
                  "str.isalnum keeps.", witness=("éa",)),
    ],
)

# ------------------------------------------------------------------- word_freq

_REF = d("""
import re
def word_freq(text):
    counts = {}
    for w in re.findall(r"[a-z]+", text.lower()):
        counts[w] = counts.get(w, 0) + 1
    return counts
""")
_ref_wf = load(_REF, "word_freq")


def _gen_wf(r):
    words = ["the", "The", "CAT", "a", "don't", "x1", "snake_case", "Go", "66"]
    seps = [" ", ", ", "! ", "-", "\n"]
    n = r.randint(0, 6)
    return ("".join(r.choice(words) + r.choice(seps) for _ in range(n)),)


WORD_FREQ = Task(
    id="word_freq",
    entry="word_freq",
    spec="Return a dict mapping each word to how many times it occurs. A word is "
         "a maximal run of ASCII letters (a-z, A-Z). Words are compared "
         "case-insensitively; use the lowercase form as the key.",
    reference=_REF,
    visible=[(("the cat the",), {"the": 2, "cat": 1}), (("Go go GO",), {"go": 3})],
    hidden=[(("",), {}), (("Hi, hi! HI?",), {"hi": 3}),
            (("don't stop",), {"don": 1, "t": 1, "stop": 1}),
            (("a-b a",), {"a": 2, "b": 1})],
    check=lambda args, out: isinstance(out, dict) and dict(out) == _ref_wf(*args),
    gen=_gen_wf,
    candidates=[
        C("regex_dict", "correct", d("""
            import re
            def word_freq(text):
                out = {}
                for w in re.findall(r"[A-Za-z]+", text):
                    w = w.lower()
                    out[w] = out.get(w, 0) + 1
                return out
            """), "Regex over ASCII letters, lowercased."),
        C("counter", "correct", d("""
            import re
            from collections import Counter
            def word_freq(text):
                return Counter(re.findall(r"[a-z]+", text.lower()))
            """), "Returns a Counter, which is a dict subclass and compares equal to "
                  "the dict, but its repr is Counter({...})."),
        C("split", "buggy", d("""
            def word_freq(text):
                out = {}
                for w in text.lower().split():
                    out[w] = out.get(w, 0) + 1
                return out
            """), "Whitespace split keeps punctuation attached.", witness=("a, a",)),
        C("word_class", "buggy", d("""
            import re
            def word_freq(text):
                out = {}
                for w in re.findall(r"\\w+", text.lower()):
                    out[w] = out.get(w, 0) + 1
                return out
            """), "\\w also matches digits and underscores.", witness=("route 66",)),
    ],
)

# -------------------------------------------------------------- normalize_path

_REF = d("""
def normalize_path(path):
    stack = []
    for part in path.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if stack:
                stack.pop()
        else:
            stack.append(part)
    return "/" + "/".join(stack)
""")
_ref_np = load(_REF, "normalize_path")

NORMALIZE_PATH = Task(
    id="normalize_path",
    entry="normalize_path",
    spec="Simplify an absolute Unix path: collapse repeated slashes, resolve '.' "
         "and '..' ('..' at the root stays at the root), and drop any trailing "
         "slash. Names such as '...' are ordinary names. The result starts with "
         "exactly one '/'.",
    reference=_REF,
    visible=[(("/home/",), "/home"), (("/a/./b/../../c/",), "/c")],
    hidden=[(("/../",), "/"), (("/home//foo/",), "/home/foo"), (("/",), "/"),
            (("/a/b/../../..",), "/"), (("/x/./y",), "/x/y")],
    check=lambda args, out: out == _ref_np(*args),
    gen=lambda r: (r.choice(["/", "//"]) + "/".join(
        r.choice(["a", "b", "..", ".", "...", ""]) for _ in range(r.randint(0, 6))),),
    candidates=[
        C("stack", "correct", d("""
            def normalize_path(path):
                parts = []
                for p in path.split("/"):
                    if p == "..":
                        parts = parts[:-1]
                    elif p and p != ".":
                        parts.append(p)
                return "/" + "/".join(parts)
            """), "Stack of components; slicing makes '..' at the root a no-op."),
        C("pop_empty", "buggy", d("""
            def normalize_path(path):
                stack = []
                for part in path.split("/"):
                    if part in ("", "."):
                        continue
                    if part == "..":
                        stack.pop()
                    else:
                        stack.append(part)
                return "/" + "/".join(stack)
            """), "'..' at the root pops an empty list: IndexError.",
            witness=("/..",)),
        C("dotdot_prefix", "buggy", d("""
            def normalize_path(path):
                stack = []
                for part in path.split("/"):
                    if part in ("", "."):
                        continue
                    if part.startswith(".."):
                        if stack:
                            stack.pop()
                    else:
                        stack.append(part)
                return "/" + "/".join(stack)
            """), "Treats any name starting with '..' (e.g. '...') as parent.",
            witness=("/a/...",)),
        C("normpath", "buggy", d("""
            import posixpath
            def normalize_path(path):
                return posixpath.normpath(path)
            """), "POSIX lets an implementation keep a leading '//', and "
                  "posixpath.normpath does: '//a' stays '//a'.", witness=("//a",)),
    ],
)

# -------------------------------------------------------------- parse_duration

_REF = d("""
import re
def parse_duration(s):
    m = re.fullmatch(r"(?:(\\d+)h)?(?:(\\d+)m)?(?:(\\d+)s)?", s)
    h, mi, se = (int(x) if x else 0 for x in m.groups())
    return h * 3600 + mi * 60 + se
""")
_ref_pd = load(_REF, "parse_duration")


def _gen_pd(r):
    parts = [f"{r.randint(0, 120)}{u}" for u in "hms" if r.random() < 0.6]
    return ("".join(parts) or f"{r.randint(0, 120)}s",)


PARSE_DURATION = Task(
    id="parse_duration",
    entry="parse_duration",
    spec="Parse a duration such as '1h30m', '45s', '2h' or '1h0m5s' into total "
         "seconds, returned as an int. Each of h, m, s appears at most once and "
         "in that order, each after a non-negative integer of one or more digits. "
         "The input is always valid and non-empty.",
    reference=_REF,
    visible=[(("1h30m",), 5400), (("45s",), 45)],
    hidden=[(("2h",), 7200), (("1h0m5s",), 3605), (("90m",), 5400),
            (("10h10m10s",), 36610)],
    check=lambda args, out: type(out) is int and out == _ref_pd(*args),
    gen=_gen_pd,
    candidates=[
        C("regex", "correct", d("""
            import re
            def parse_duration(s):
                scale = {"h": 3600, "m": 60, "s": 1}
                return sum(int(n) * scale[u] for n, u in re.findall(r"(\\d+)([hms])", s))
            """), "findall over (number, unit) pairs."),
        C("scan", "correct", d("""
            def parse_duration(s):
                units = {"h": 3600, "m": 60, "s": 1}
                total, num = 0, ""
                for ch in s:
                    if ch.isdigit():
                        num += ch
                    else:
                        total += int(num) * units[ch]
                        num = ""
                return total
            """), "Character scan accumulating digits."),
        C("float_total", "buggy", d("""
            def parse_duration(s):
                units = {"h": 3600, "m": 60, "s": 1}
                total, num = 0, ""
                for ch in s:
                    if ch.isdigit():
                        num += ch
                    else:
                        total += float(num) * units[ch]
                        num = ""
                return total
            """), "Returns a float (5400.0); the spec requires an int. Note "
                  "5400.0 == 5400 in Python.", witness=("1h",)),
        C("single_digit_hours", "buggy", d("""
            import re
            def parse_duration(s):
                m = re.fullmatch(r"(?:(\\d)h)?(?:(\\d+)m)?(?:(\\d+)s)?", s)
                h, mi, se = (int(x) if x else 0 for x in m.groups())
                return h * 3600 + mi * 60 + se
            """), "Hours limited to one digit: '12h' doesn't match and m.groups() "
                  "raises AttributeError.", witness=("12h",)),
    ],
)

TASKS = [IS_PALINDROME, WORD_FREQ, NORMALIZE_PATH, PARSE_DURATION]
