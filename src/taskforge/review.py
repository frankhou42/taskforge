"""Blind label review by a second reviewer.

    python -m taskforge.review make --out ../label-review       # sheet + answer file
    python -m taskforge.review score ../label-review/answers.csv

`make` samples development submissions, half labeled correct and half buggy,
and writes only specs and code. Submission names and notes are left out because
they give the answer away. `score` draws the same sample again, compares the
answers with the labels, and runs every failing input the reviewer gave.
"""
from __future__ import annotations

import argparse
import csv
import random
import sys
from pathlib import Path

from .core import Candidate, Task, run
from .evaluate import ORACLE_TIMEOUT
from .extra import parse_args, usable
from .graders import valid
from .tasks import DEV_TASKS

FIELDS = ["item", "sample", "verdict", "failing_input", "comment"]
VERDICTS = ("correct", "buggy", "unclear")

INTRO = """# Label review

{n} short Python functions, each with the spec it should meet. For each, decide from the spec alone:

- **correct**: it gives a right answer for every input the spec allows
- **buggy**: there is an allowed input where it does not
- **unclear**: the spec can be read both ways. Say how in the comment

Slowness, or hitting a limit of Python itself on a huge input (recursion depth, float overflow, digits in `int()`), is not a bug unless the spec sets a limit.

Write your answers in `answers.csv`. For **buggy**, add a failing input if you can, written as a Python tuple of arguments, such as `([1, 2], 3)`. You may run the code. Please don't open the TaskForge repo or ask an AI model until you have finished: both would give you the answers.
"""


def sample(n: int, seed: int) -> list[tuple[Task, Candidate]]:
    rng = random.Random(f"label-review:{seed}")
    pools = {"buggy": [], "correct": []}
    for t in DEV_TASKS:
        for c in t.candidates:
            pools[c.label].append((t, c))
    picked = rng.sample(pools["buggy"], n // 2) + rng.sample(pools["correct"], n - n // 2)
    rng.shuffle(picked)
    return picked


def make(out: Path, n: int, seed: int) -> None:
    out.mkdir(parents=True, exist_ok=True)
    if (out / "answers.csv").exists():
        sys.exit(f"{out / 'answers.csv'} exists already; not overwriting a review")
    lines = [INTRO.format(n=n)]
    for i, (t, c) in enumerate(sample(n, seed), 1):
        lines.append(f"## {i}. `{t.entry}`\n\n{t.spec}\n\n```python\n{c.code.strip()}\n```\n")
    (out / "sheet.md").write_text("\n".join(lines))
    with open(out / "answers.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows([i, f"{n}:{seed}", "", "", ""] for i in range(1, n + 1))


def kappa(pairs: list[tuple[str, str]]) -> float:
    """Cohen's kappa: agreement beyond what chance would give."""
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    chance = sum((sum(a == k for a, _ in pairs) / n) * (sum(b == k for _, b in pairs) / n)
                 for k in ("correct", "buggy"))
    return 1.0 if chance == 1 else (observed - chance) / (1 - chance)


def score(path: Path) -> str:
    with open(path, newline="") as f:
        answers = list(csv.DictReader(f))
    n, seed = map(int, answers[0]["sample"].split(":"))
    items = sample(n, seed)
    if [int(a["item"]) for a in answers] != list(range(1, n + 1)):
        sys.exit("answers.csv must keep one row per item, in order")
    bad = [a["item"] for a in answers if a["verdict"].strip().lower() not in VERDICTS]
    if bad:
        sys.exit(f"items without a verdict of {'/'.join(VERDICTS)}: {', '.join(bad)}")
    pairs, disagree, unclear, inputs = [], [], [], []
    for a, (t, c) in zip(answers, items):
        verdict, name = a["verdict"].strip().lower(), f"{a['item']}. `{t.id}/{c.id}`"
        if verdict == "unclear":
            unclear.append(f"- {name} (label: {c.label}): {a['comment']}")
        else:
            pairs.append((c.label, verdict))
            if verdict != c.label:
                disagree.append(f"- {name}: label {c.label}, reviewer {verdict}. {a['comment']}")
        if a["failing_input"].strip():
            args = parse_args(t, a["failing_input"])
            if args is None or not usable(t, [args])[0]:
                result = "not an input the spec allows"
            else:
                (r,) = run(c.code, t.entry, [args], t.time_limit or ORACLE_TIMEOUT)
                result = "does not fail" if valid(t, args, r) else "fails, as the reviewer says"
            inputs.append(f"- {name} on `{a['failing_input'].strip()}`: {result}")
    agree = sum(a == b for a, b in pairs)
    lines = [f"# Label review: {n} items", "",
             f"Agrees with the label on {agree} of {len(pairs)} decided items"
             + (f" (Cohen's kappa {kappa(pairs):.2f})" if pairs else "")
             + f". Spec unclear on {len(unclear)}.", ""]
    for title, rows in (("Disagreements to settle", disagree), ("Spec unclear", unclear),
                        ("Failing inputs, run", inputs)):
        lines += [f"## {title}", "", *(rows or ["None."]), ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="taskforge.review")
    sub = ap.add_subparsers(dest="command", required=True)
    m = sub.add_parser("make")
    m.add_argument("--out", type=Path, required=True)
    m.add_argument("--n", type=int, default=24)
    m.add_argument("--seed", type=int, default=0)
    sub.add_parser("score").add_argument("answers", type=Path)
    args = ap.parse_args(argv)
    if args.command == "make":
        make(args.out, args.n, args.seed)
        print(f"wrote {args.out}/sheet.md and answers.csv")
    else:
        print(score(args.answers))
    return 0


if __name__ == "__main__":
    sys.exit(main())
