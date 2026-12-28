"""Run the benchmark and write results/.

    uv run taskforge [--out results] [--seed 0] [--workers 8]

Exits non-zero if a task fails its sanity checks, a label is
contradicted by the oracle, or verdicts differ between the two grading runs.
"""
from __future__ import annotations

import argparse
import csv
import json
import platform
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

from .evaluate import (GRADER_TIMEOUT, ORACLE_SAMPLES, ORACLE_TIMEOUT, Report,
                       evaluate)
from .graders import GRADERS, KINDS
from .tasks import ALL_TASKS
from .tasks.lists import FIB
from .tasks.variants import FIB_TIMED


def _git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def summarize(rep: Report) -> list[dict]:
    rows = []
    for g in GRADERS:
        vs = [v for v in rep.verdicts if v.grader == g.name]
        buggy = [v for v in vs if v.label == "buggy"]
        correct = [v for v in vs if v.label == "correct"]
        fp = sum(v.passed for v in buggy)
        ff = sum(not v.passed for v in correct)
        rows.append({
            "grader": g.name, "description": g.description,
            "false_pass": fp, "buggy": len(buggy),
            "false_fail": ff, "correct": len(correct),
            "agree": len(vs) - fp - ff, "total": len(vs),
        })
    return rows


def rejection_table(rep: Report) -> list[str]:
    """How many submissions each grader rejected, by the strongest evidence."""
    lines = ["## Why submissions were rejected\n",
             "Each rejection is filed under the strongest evidence among the failed tests. "
             "*Timeout only* means the grader never saw a wrong output: the code may be stuck, "
             "or right but slow. *Valid answer* means the validity checker accepts every output "
             "the grader rejected. Cells are buggy + correct submissions.\n",
             "| Grader | " + " | ".join(k.capitalize() for k in KINDS) + " |",
             "|---|" + "---:|" * len(KINDS)]
    for g in GRADERS:
        cells = []
        for k in KINDS:
            hit = [v.label for v in rep.verdicts if v.grader == g.name and v.kind == k]
            cells.append(f"{hit.count('buggy')} + {hit.count('correct')}")
        lines.append(f"| `{g.name}` | " + " | ".join(cells) + " |")
    slow = sorted({f"`{v.task}/{v.candidate}` ({v.label})" for v in rep.verdicts
                   if v.kind == "timeout only"})
    lines.append(f"\nRejected by timeout only: {', '.join(slow) or 'none'}. "
                 "None of the 15 specs states a time limit.\n")
    return lines


def spec_pair_table(pair: Report) -> list[str]:
    """The same slow code under a spec without and with a time limit."""
    lines = ["## The same code under two specs\n",
             "`fib/naive_recursive` returns right values in exponential time. The published spec "
             "sets no time limit. `fib_timed` adds one sentence: "
             f"*{FIB_TIMED.spec.removeprefix(FIB.spec).strip()}* Not counted in the rates above.\n",
             "| Spec | Label | " + " | ".join(f"`{g.name}`" for g in GRADERS) + " |",
             "|---|---|" + "---|" * len(GRADERS)]
    for task in (FIB, FIB_TIMED):
        vs = {v.grader: v for v in pair.verdicts
              if v.task == task.id and v.candidate == "naive_recursive"}
        cells = []
        for g in GRADERS:
            v = vs[g.name]
            right = v.passed == (v.label == "correct")
            cells.append(("accepts" if v.passed else f"rejects ({v.kind})")
                         + ("" if right else " ⚠"))
        lines.append(f"| {task.id} | {next(iter(vs.values())).label} | " + " | ".join(cells) + " |")
    lines.append("\nThe three hidden-test graders behave the same way both times. Whether they "
                 "are right depends on one sentence in the spec.\n")
    return lines


def write_markdown(rep: Report, rows: list[dict], path: Path, meta: dict,
                   pair: Report) -> None:
    L = []
    n_correct = sum(1 for r in rep.oracle_rows if r["label"] == "correct")
    n_buggy = sum(1 for r in rep.oracle_rows if r["label"] == "buggy")
    L.append("# TaskForge results\n")
    L.append(f"{meta['tasks']} tasks, {n_correct + n_buggy} labeled candidates "
             f"({n_correct} correct, {n_buggy} buggy), {len(GRADERS)} graders. "
             f"Commit `{meta['commit']}`, Python {meta['python']}, seed {meta['seed']}.\n")

    L.append("## Checks\n")
    L.append(f"- Task sanity (expected values satisfy the checker; reference passes "
             f"every grader): **{'pass' if not rep.sanity_errors else 'FAIL'}**")
    L.append(f"- Label oracle (every buggy witness exposes its bug; every correct "
             f"candidate is valid on {ORACLE_SAMPLES} random inputs): "
             f"**{'pass' if not rep.label_errors else 'FAIL'}**")
    L.append(f"- Determinism (two full grading runs give identical verdicts): "
             f"**{'pass' if rep.deterministic else 'FAIL'}**\n")
    for e in rep.sanity_errors + rep.label_errors + rep.nondeterministic:
        L.append(f"  - {e}")

    L.append("## Grader error rates\n")
    L.append("| Grader | What it runs | False passes (buggy accepted) | "
             "False fails (correct rejected) | Agrees with labels |")
    L.append("|---|---|---:|---:|---:|")
    for r in rows:
        L.append(f"| `{r['grader']}` | {r['description']} | "
                 f"{r['false_pass']}/{r['buggy']} ({r['false_pass'] / r['buggy']:.0%}) | "
                 f"{r['false_fail']}/{r['correct']} ({r['false_fail'] / r['correct']:.0%}) | "
                 f"{r['agree']}/{r['total']} |")
    L.append("")

    L += rejection_table(rep) + spec_pair_table(pair)

    by_grader = defaultdict(list)
    for v in rep.verdicts:
        by_grader[v.grader].append(v)
    for g in GRADERS:
        vs = by_grader[g.name]
        fps = [v for v in vs if v.label == "buggy" and v.passed]
        ffs = [v for v in vs if v.label == "correct" and not v.passed]
        L.append(f"### `{g.name}`\n")
        L.append(f"**Buggy answers it accepted ({len(fps)})**\n")
        L += [f"- `{v.task}/{v.candidate}`: {v.note}" for v in fps] or ["- none"]
        L.append(f"\n**Correct answers it rejected ({len(ffs)})**\n")
        L += [f"- `{v.task}/{v.candidate}`: first failure `{v.reason}`. {v.note}"
              for v in ffs] or ["- none"]
        L.append("")

    L.append("## Every verdict\n")
    L.append("✓ = grader passed it. Rows are sorted correct-first within each task.\n")
    L.append("| Task | Candidate | Label | " + " | ".join(g.name for g in GRADERS) +
             " | Random inputs that expose the bug |")
    L.append("|---|---|---|" + "---|" * len(GRADERS) + "---:|")
    oracle = {(r["task"], r["candidate"]): r for r in rep.oracle_rows}
    seen = []
    for v in rep.verdicts:
        if (v.task, v.candidate) not in seen:
            seen.append((v.task, v.candidate))
    seen.sort(key=lambda tc: (ALL_TASK_IDS.index(tc[0]),
                              oracle[tc]["label"] != "correct"))
    for t, c in seen:
        o = oracle[(t, c)]
        marks = []
        for g in GRADERS:
            v = next(x for x in by_grader[g.name] if x.task == t and x.candidate == c)
            wrong = v.passed != (o["label"] == "correct")
            marks.append(("✓" if v.passed else "✗") + (" ⚠" if wrong else ""))
        exposed = (f"{o['random_invalid']}/{o['random_total']}"
                   if o["label"] == "buggy" else "")
        L.append(f"| {t} | {c} | {o['label']} | " + " | ".join(marks) + f" | {exposed} |")
    L.append("\n⚠ marks a verdict that disagrees with the label.")
    path.write_text("\n".join(L) + "\n")


ALL_TASK_IDS = [t.id for t in ALL_TASKS]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="taskforge")
    ap.add_argument("--out", default="results")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args(argv)

    t0 = time.time()
    rep = evaluate(ALL_TASKS, workers=args.workers, seed=args.seed)
    pair = evaluate([FIB, FIB_TIMED], workers=args.workers, seed=args.seed)
    elapsed = time.time() - t0
    rows = summarize(rep)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    meta = {
        "commit": _git_commit(), "python": platform.python_version(),
        "platform": f"{platform.system()} {platform.machine()}", "seed": args.seed,
        "grader_timeout_s": GRADER_TIMEOUT, "oracle_timeout_s": ORACLE_TIMEOUT,
        "oracle_samples": ORACLE_SAMPLES, "tasks": len(ALL_TASKS),
        "elapsed_s": round(elapsed, 1),
    }
    with open(out / "verdicts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["task", "candidate", "label", "grader", "passed", "kind", "reason"])
        for v in rep.verdicts + [v for v in pair.verdicts if v.task == FIB_TIMED.id]:
            w.writerow([v.task, v.candidate, v.label, v.grader, v.passed, v.kind, v.reason])
    with open(out / "oracle.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["task", "candidate", "label", "random_invalid",
                                          "random_total", "witness_exposes_bug"])
        w.writeheader()
        w.writerows(rep.oracle_rows)
    (out / "summary.json").write_text(json.dumps(
        {"meta": meta, "graders": rows, "sanity_errors": rep.sanity_errors,
         "label_errors": rep.label_errors, "deterministic": rep.deterministic},
        indent=2) + "\n")
    write_markdown(rep, rows, out / "report.md", meta, pair)

    print(f"{'grader':16s} {'false passes':>14s} {'false fails':>13s}")
    for r in rows:
        print(f"{r['grader']:16s} {r['false_pass']:>6d}/{r['buggy']:<7d} "
              f"{r['false_fail']:>5d}/{r['correct']:<7d}")
    problems = [p for r in (rep, pair)
                for p in r.sanity_errors + r.label_errors + r.nondeterministic]
    for p in problems:
        print("PROBLEM:", p, file=sys.stderr)
    print(f"\nsanity={'ok' if not rep.sanity_errors else 'FAIL'} "
          f"labels={'ok' if not rep.label_errors else 'FAIL'} "
          f"deterministic={'ok' if rep.deterministic else 'FAIL'}  "
          f"({elapsed:.1f}s) -> {out}/report.md")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
