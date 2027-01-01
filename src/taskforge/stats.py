"""Analysis for the experiment in DESIGN.md: rates, paired intervals, outcome.

Input rows are dicts, one per (task, candidate, arm):
    task, candidate, label ("correct"/"buggy"), arm,
    accept            mean acceptance over repeats or seeds, 0..1
    accept_by_repeat  list of 0/1, one per repeat or seed, or None

Intervals resample whole tasks, so the sample size is the number of tasks,
not the number of candidates.
"""
from __future__ import annotations

import math
import random

ARMS = ["examples_only", "hidden_exact", "hidden_repr", "hidden_checker",
        "checker_random5", "checker_edge5", "checker_model5"]
REQUIRED = ["hidden_checker", "checker_random5"]
EXTENDED = ["checker_random5", "checker_edge5", "checker_model5"]

PASS_GAIN = 0.10  # fewer false passes than checker_random5
STRETCH_GAIN = 0.15
REJECT_CAP = 0.05  # extra false rejects over either comparator
EPS = 1e-9  # so 10 of 100 counts as 10 points despite float rounding


def _index(rows):
    """arm -> {(task, candidate): row}. Raises on duplicate, missing or odd rows."""
    by_arm: dict[str, dict] = {}
    labels: dict[tuple, str] = {}
    for r in rows:
        key = (r["task"], r["candidate"])
        if r["arm"] not in ARMS:
            raise ValueError(f"unknown arm {r['arm']!r}")
        if r["label"] not in ("correct", "buggy"):
            raise ValueError(f"{key}: unknown label {r['label']!r}")
        if not 0 <= r["accept"] <= 1:
            raise ValueError(f"{key}: accept {r['accept']!r} is outside 0..1")
        reps = r.get("accept_by_repeat")
        if reps is not None and (not reps or abs(sum(reps) / len(reps) - r["accept"]) > EPS):
            raise ValueError(f"{key} in {r['arm']}: accept is not the mean of its repeats")
        if labels.setdefault(key, r["label"]) != r["label"]:
            raise ValueError(f"{key}: conflicting labels")
        arm = by_arm.setdefault(r["arm"], {})
        if key in arm:
            raise ValueError(f"duplicate row for {key} in {r['arm']}")
        arm[key] = r
    for name in REQUIRED:
        if name not in by_arm:
            raise ValueError(f"arm {name} is missing")
    for name, arm in by_arm.items():
        missing = sorted(labels.keys() - arm.keys())
        if missing:
            raise ValueError(f"{name} has no row for {missing[0]} ({len(missing)} missing)")
    for name in EXTENDED:
        for key, r in by_arm.get(name, {}).items():
            if r["accept"] > by_arm["hidden_checker"][key]["accept"] + EPS:
                raise ValueError(f"{name} accepts {key} more often than hidden_checker; "
                                 "extra inputs can only add rejections")
    return by_arm


def _error(row):
    """How wrong the verdict is: acceptance if buggy, rejection if correct."""
    return row["accept"] if row["label"] == "buggy" else 1 - row["accept"]


def _rate(arm, label):
    rows = [r for r in arm.values() if r["label"] == label]
    out = {"count": sum(_error(r) for r in rows), "total": len(rows)}
    out["rate"] = out["count"] / len(rows) if rows else None
    lengths = {len(r["accept_by_repeat"]) for r in rows if r.get("accept_by_repeat")}
    if len(lengths) > 1:
        raise ValueError(f"repeats differ in number: {sorted(lengths)}")
    if lengths:
        n = lengths.pop()
        # A candidate without repeats (the checker already rejected it) has the
        # same verdict in every repeat.
        reps = [r.get("accept_by_repeat") or [r["accept"]] * n for r in rows]
        out["by_repeat"] = [sum(a[i] if label == "buggy" else 1 - a[i] for a in reps)
                            for i in range(n)]
    return out


def _percentile(xs, q):
    pos = q * (len(xs) - 1)
    lo, hi = math.floor(pos), math.ceil(pos)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def _paired(arm_a, arm_b, label, seed, draws):
    """Error rate of arm_a minus arm_b, with a task-level bootstrap interval."""
    per_task: dict[str, list] = {}
    for key, a in arm_a.items():
        if a["label"] == label:
            t = per_task.setdefault(key[0], [0.0, 0])
            t[0] += _error(a) - _error(arm_b[key])
            t[1] += 1
    if not per_task:
        raise ValueError(f"no {label} candidates")
    tasks = [tuple(per_task[t]) for t in sorted(per_task)]
    rng = random.Random(seed)
    boot = []
    for _ in range(draws):
        pick = rng.choices(tasks, k=len(tasks))
        boot.append(sum(d for d, _ in pick) / sum(n for _, n in pick))
    boot.sort()
    return {
        "diff": sum(d for d, _ in tasks) / sum(n for _, n in tasks),
        "low": _percentile(boot, 0.025), "high": _percentile(boot, 0.975),
        "tasks": len(tasks), "tasks_above_zero": sum(d > EPS for d, _ in tasks),
    }


def analyze(rows, seed: int = 0, draws: int = 10_000) -> dict:
    by_arm = _index(rows)
    out = {
        "seed": seed, "draws": draws,
        "tasks": len({t for t, _ in by_arm["hidden_checker"]}),
        "arms": {a: {"false_pass": _rate(by_arm[a], "buggy"),
                     "false_reject": _rate(by_arm[a], "correct")}
                 for a in ARMS if a in by_arm},
        "false_pass_gain": None, "extra_false_rejects": None,
    }
    model = by_arm.get("checker_model5")
    if model is None:
        return out
    out["false_pass_gain"] = _paired(by_arm["checker_random5"], model, "buggy", seed, draws)
    if "checker_edge5" in by_arm:  # secondary: it never decides the outcome
        out["gain_over_edge"] = _paired(by_arm["checker_edge5"], model, "buggy", seed, draws)
    out["extra_false_rejects"] = {}
    for name in REQUIRED:
        d = _paired(model, by_arm[name], "correct", seed, draws)
        if d["tasks_above_zero"] == 0:
            # The bootstrap can't see events that never happened. This bounds
            # the share of tasks affected, not the false-reject rate.
            d["zero_event_task_bound"] = 1 - 0.05 ** (1 / d["tasks"])
        out["extra_false_rejects"][name] = d
    return out


def outcome(result: dict) -> str:
    """over_cap, inconclusive, stretch, pass or no_win, checked in that order."""
    gain = result["false_pass_gain"]
    if gain is None:
        raise ValueError("no outcome without checker_model5")
    rejects = result["extra_false_rejects"].values()
    if any(r["diff"] > REJECT_CAP + EPS for r in rejects):
        return "over_cap"
    if gain["low"] <= EPS and gain["high"] >= -EPS:
        return "inconclusive"
    if gain["diff"] >= STRETCH_GAIN - EPS and all(
            r["high"] <= REJECT_CAP + EPS for r in rejects):
        return "stretch"
    if gain["diff"] >= PASS_GAIN - EPS:
        return "pass"
    return "no_win"


OUTCOME_TEXT = {
    "over_cap": "**Over the cap.** False rejects rose by more than 5 points, so no win is claimed.",
    "inconclusive": "**Inconclusive.** The interval for the difference in false passes "
                    "includes zero.",
    "stretch": "**Stretch target met.** It still needs repeating on 20 new holdout tasks.",
    "pass": "**Pass.** At least 10 points fewer false passes, within the false-reject cap.",
    "no_win": "**Target missed.** The interval excludes zero, but the model arm did not "
              "reach 10 points fewer false passes.",
}


def _num(x):
    return f"{x:.0f}" if abs(x - round(x)) < EPS else f"{x:.1f}"


def _cell(r):
    if not r["total"]:
        return "n/a"
    return f"{_num(r['count'])}/{r['total']} ({r['rate']:.1%})"


def _repeats(r):
    reps = r.get("by_repeat")
    if not reps:
        return ""
    if len(reps) <= 5:
        return ", ".join(_num(x) for x in reps)
    return f"{_num(min(reps))} to {_num(max(reps))} over {len(reps)} seeds"


def _points(x):
    return f"{100 * x + 0.0:+.1f}"


def render_markdown(result: dict, title: str, evidence: bool) -> str:
    L = [f"# {title}", ""]
    if not evidence:
        L += ["**These are development data, not evidence.** They were used to build and "
              "tune the method, so no verdict is given.", ""]
    L += [f"{result['tasks']} tasks. Counts can be fractional because they are averaged "
          "over seeds or repeats.", "",
          "| Arm | Buggy accepted (false pass) | per repeat | Correct rejected "
          "(false reject) | per repeat |", "|---|---:|---:|---:|---:|"]
    for name, a in result["arms"].items():
        fp, fr = a["false_pass"], a["false_reject"]
        L.append(f"| `{name}` | {_cell(fp)} | {_repeats(fp)} | {_cell(fr)} | {_repeats(fr)} |")
    L.append("")
    gain = result["false_pass_gain"]
    if gain is None:
        L.append("The model arm has not been run, so there is no comparison yet.")
        return "\n".join(L) + "\n"

    def row(text, d):
        return (f"| {text} | {_points(d['diff'])} | "
                f"{_points(d['low'])} to {_points(d['high'])} |")

    rejects = result["extra_false_rejects"]
    L += ["| Paired difference, in points | Estimate | 95% interval |", "|---|---:|---:|",
          row("False passes avoided by the model arm vs. `checker_random5`", gain)]
    if "gain_over_edge" in result:
        L.append(row("False passes avoided by the model arm vs. `checker_edge5` (secondary)",
                     result["gain_over_edge"]))
    L += [row(f"Extra false rejects vs. `{n}`", d) for n, d in rejects.items()]
    L += ["", f"Intervals resample whole tasks ({result['draws']:,} draws, "
              f"seed {result['seed']})."]
    for name, d in rejects.items():
        if "zero_event_task_bound" in d:
            L += ["", f"None of {d['tasks']} tasks showed an extra false reject vs. `{name}`, "
                      "so that interval overstates certainty. The exact one-sided 95% bound "
                      f"on the share of tasks affected is {d['zero_event_task_bound']:.1%}."]
    if evidence:
        L += ["", "## Outcome", "", OUTCOME_TEXT[outcome(result)]]
    return "\n".join(L) + "\n"
