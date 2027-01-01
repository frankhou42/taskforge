"""Run the experiment in DESIGN.md.

    python -m taskforge.experiment propose --max-usd 10     # live model calls
    python -m taskforge.experiment score                    # replay, no network

Both use the 20 development tasks unless --holdout PATH is given. The holdout
is refused until DESIGN.md is committed, says FROZEN and contains its hash.
"""
from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from . import families, manifest, propose, stats
from .claude_code import ClaudeCode
from .core import Candidate, Task
from .evaluate import grade_all
from .extra import BUDGET, RANDOM_SEEDS, edge_draw, parse_args, random_draws, score_draws
from .tasks import DEV_TASKS

ROOT = Path(__file__).resolve().parents[2]
REPEATS = {"dev": 1, "holdout": 3}


def _git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True,
                          text=True, check=True).stdout.strip()


def load(holdout: Path | None) -> list[Task]:
    if holdout is None:
        return DEV_TASKS
    design = (ROOT / "DESIGN.md").read_text()
    problems = []
    if "**Status: FROZEN" not in design:
        problems.append("DESIGN.md is not marked FROZEN")
    if manifest.content_hash(holdout) not in design:
        problems.append("DESIGN.md does not contain this holdout's hash")
    if _git("status", "--porcelain", "--", "DESIGN.md", "src"):
        problems.append("DESIGN.md or src/ has uncommitted changes")
    if problems:
        sys.exit("refusing to touch the holdout: " + "; ".join(problems))
    return manifest.load_tasks(holdout)


def run_arms(tasks: list[Task], responses: dict | None, repeats: int,
             workers: int = 8) -> tuple[list[dict], list[dict]]:
    """Returns (one row per submission and arm, one log entry per draw set)."""
    rows, log = [], []
    with ThreadPoolExecutor(workers) as pool:
        verdicts = grade_all(tasks, pool)
        survives = {}
        for v in verdicts:
            rows.append({"task": v.task, "candidate": v.candidate, "label": v.label,
                         "arm": v.grader, "accept": float(v.passed),
                         "accept_by_repeat": None})
            if v.grader == "hidden_checker":
                survives[v.task, v.candidate] = v.passed

        def extended(tc: tuple[Task, Candidate]):
            t, c = tc
            arms = {"checker_random5": random_draws(t), "checker_edge5": [edge_draw(t)]}
            if responses is not None:
                arms["checker_model5"] = []
                for rep in range(repeats):
                    got = responses.get((t.id, c.id, rep))
                    if got is None and survives[t.id, c.id]:
                        sys.exit(f"no recorded response for {t.id}/{c.id} repeat {rep}")
                    arms["checker_model5"].append(
                        [parse_args(t, s) for s in (got or [])])
            out = []
            for arm, draws in arms.items():
                if survives[t.id, c.id]:
                    res, capped = score_draws(t, c, draws)
                    accepts = [float(d.accepted) for d in res]
                    log_row = {"task": t.id, "candidate": c.id, "label": c.label,
                               "arm": arm, "capped": capped}
                    if arm != "checker_random5":
                        log_row["draws"] = [asdict(d) for d in res]
                    else:
                        log_row["reject_rate"] = 1 - sum(accepts) / len(accepts)
                        log_row["timeouts"] = sum(d.timeouts for d in res)
                else:
                    accepts, log_row = [0.0] * len(draws), None
                out.append(({"task": t.id, "candidate": c.id, "label": c.label, "arm": arm,
                             "accept": sum(accepts) / len(accepts),
                             "accept_by_repeat": accepts if arm == "checker_model5"
                             else None}, log_row))
            return out

        for res in pool.map(extended, [(t, c) for t in tasks for c in t.candidates]):
            for row, log_row in res:
                rows.append(row)
                if log_row:
                    log.append(log_row)
    return rows, log


def read_responses(path: Path, version: str) -> tuple[dict, dict]:
    """Recorded proposals keyed by (task, candidate, repeat), plus usage totals."""
    got, use = {}, {"calls": 0, "errors": 0, "cost_usd": 0.0, "latency_s": 0.0,
                    "input_tokens": 0, "output_tokens": 0, "models": set()}
    for line in path.read_text().splitlines():
        r = json.loads(line)
        if r["prompt_version"] != version:
            continue
        key = (r["task"], r["candidate"], r["repeat"])
        if key in got:
            sys.exit(f"duplicate recorded response for {key}")
        got[key] = r["inputs"]
        use["calls"] += 1
        use["errors"] += r["error"] is not None
        for k in ("cost_usd", "latency_s", "input_tokens", "output_tokens"):
            use[k] += r[k] or 0
        use["models"].add(r["model"])
    use["models"] = sorted(use["models"])
    return got, use


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="taskforge.experiment")
    ap.add_argument("command", choices=["propose", "score"])
    ap.add_argument("--holdout", type=Path)
    ap.add_argument("--out", type=Path, help="default: results/experiment_{dev,holdout}")
    ap.add_argument("--version", default="v1", help="prompt version")
    ap.add_argument("--repeats", type=int)
    ap.add_argument("--max-usd", type=float, default=10.0,
                    help="hard spending cap; with claude-code, at API list prices")
    ap.add_argument("--via", choices=["api", "claude-code"], default="api",
                    help="claude-code uses the signed-in Claude plan instead of an API key")
    args = ap.parse_args(argv)

    split = "holdout" if args.holdout else "dev"
    tasks = load(args.holdout)
    out = args.out or ROOT / "results" / f"experiment_{split}"
    out.mkdir(parents=True, exist_ok=True)
    repeats = args.repeats or REPEATS[split]
    recorded = out / "responses.jsonl"

    if args.command == "propose":
        with ThreadPoolExecutor(8) as pool:
            survivors = {(v.task, v.candidate) for v in grade_all(tasks, pool)
                         if v.grader == "hidden_checker" and v.passed}
        todo = [(t, c) for t in tasks for c in t.candidates if (t.id, c.id) in survivors]
        print(f"{len(todo)} submissions pass the checker x {repeats} repeat(s)")
        client = ClaudeCode() if args.via == "claude-code" else None
        print(json.dumps(propose.propose(todo, recorded, repeats, args.version,
                                         args.max_usd, client=client), indent=2))
        return 0

    responses = usage = None
    if recorded.exists():
        responses, usage = read_responses(recorded, args.version)
        if not responses:
            responses = None
    if args.holdout and responses is None:
        sys.exit("no recorded model responses for the holdout")
    rows, log = run_arms(tasks, responses, repeats)
    result = stats.analyze(rows)
    result["meta"] = {"split": split, "commit": _git("rev-parse", "--short", "HEAD"),
                      "python": platform.python_version(), "budget": BUDGET,
                      "random_seeds": RANDOM_SEEDS, "repeats": repeats,
                      "prompt_version": args.version if responses else None,
                      "model_usage": usage if responses else None}
    (out / "rows.json").write_text(json.dumps(rows, indent=1) + "\n")
    (out / "draws.json").write_text(json.dumps(log, indent=1) + "\n")
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    md = stats.render_markdown(result, f"Experiment: {split} tasks",
                               evidence=split == "holdout") + families.render(tasks, rows)
    (out / "report.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
