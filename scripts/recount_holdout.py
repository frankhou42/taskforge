"""Counts the holdout result a second time.

Shares only the task files and the recorded model answers with the rest of the project: its own
runner, input parsing, bootstrap and random inputs. Takes about a minute.

    PYTHONHASHSEED=0 uv run python -W ignore scripts/recount_holdout.py
"""
import ast
import copy
import importlib.util
import inspect
import json
import multiprocessing as mp
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DRAWS = 400


def load_tasks():
    tasks = []
    for f in sorted((ROOT / "holdout").glob("*.py")):
        spec = importlib.util.spec_from_file_location(f"holdout_{f.stem}", f)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        tasks += module.TASKS
    return tasks


def work(code, entry, calls, q):
    ns = {"__name__": "submission"}
    exec(code, ns)
    for i, args in enumerate(calls):
        args = copy.deepcopy(args)
        try:
            q.put((i, True, ns[entry](*args), args))
        except BaseException as e:  # noqa: BLE001
            q.put((i, False, repr(e), None))
    q.put(None)


def run(code, entry, calls, limit=3):
    """One (finished, output, arguments afterwards) per call. A call that hangs is skipped."""
    out, start = [(False, "timeout", None)] * len(calls), 0
    while start < len(calls):
        q = mp.Queue()
        p = mp.Process(target=work, args=(code, entry, calls[start:], q))
        p.start()
        at = start
        try:
            while (got := q.get(timeout=limit)) is not None:
                out[start + got[0]] = got[1:]
                at = start + got[0] + 1
            at = len(calls)
        except Exception:  # noqa: BLE001 - queue.Empty: this call hangs
            at += 1
        p.terminate()
        p.join()
        start = at
    return out


def right(task, args, result):
    finished, output, after = result
    try:
        return finished and bool(task.check(args, output)) and (not task.forbid_mutation or after == args)
    except Exception:  # noqa: BLE001
        return False


def parse(task, text):
    try:
        value = ast.literal_eval(text.strip())
    except (ValueError, SyntaxError):
        return None
    arity = len(inspect.signature(task.ref_fn).parameters)
    if arity == 1 and not isinstance(value, tuple):
        value = (value,)
    try:
        return value if len(value) == arity and task.accepts(*value) else None
    except Exception:  # noqa: BLE001
        return None


def main():
    lines = (ROOT / "results/experiment_holdout/responses.jsonl").read_text().splitlines()
    answers = {(r["task"], r["candidate"], r["repeat"]): r["inputs"] for r in map(json.loads, lines)}
    rows, proposed, unusable = [], 0, 0
    for t in load_tasks():
        for c in t.candidates:
            suite = [a for a, _ in t.visible + t.hidden]
            if not all(right(t, a, r) for a, r in zip(suite, run(c.code, t.entry, suite))):
                rows.append((t.id, c.id, c.label, False, [0, 0, 0], 0.0))
                continue
            model = []
            for repeat in range(3):
                texts = answers[t.id, c.id, repeat][:5]
                inputs = [a for a in (parse(t, x) for x in texts) if a is not None]
                proposed, unusable = proposed + len(texts), unusable + len(texts) - len(inputs)
                model.append(int(all(right(t, a, r) for a, r in zip(inputs, run(c.code, t.entry, inputs)))))
            rng = random.Random(f"recount {t.id}")
            pool = [t.gen(rng) for _ in range(DRAWS)]
            ok = sum(right(t, a, r) for a, r in zip(pool, run(c.code, t.entry, pool)))
            rows.append((t.id, c.id, c.label, True, model, ok / DRAWS))

    for label in ("buggy", "correct"):
        mine = [r for r in rows if r[2] == label]
        print(f"{label}: {len(mine)} submissions. Accepted by the checker: {sum(r[3] for r in mine)}, "
              f"with model inputs, per repeat: {[sum(r[4][i] for r in mine) for i in range(3)]}, "
              + ", ".join(f"with {n} random inputs: {sum(r[5] ** n for r in mine):.1f}" for n in (5, 50, 200)))
    never = sum(r[2] == "buggy" and r[3] and r[5] == 1 for r in rows)
    print(f"Buggy, accepted by the checker and never exposed by {DRAWS} random inputs: {never}")
    print(f"{unusable} of {proposed} proposed inputs were unusable")
    print("Missed by the model:", [(r[0], r[1], r[4]) for r in rows if r[2] == "buggy" and any(r[4])])

    gain = {}
    for task, _, label, _, model, p in rows:
        if label == "buggy":
            gain[task] = gain.get(task, 0) + (p**5 - sum(model) / 3) / 5
    gains, rng = list(gain.values()), random.Random(7)
    boot = sorted(sum(rng.choices(gains, k=len(gains))) / len(gains) for _ in range(20_000))
    print(f"Fewer false passes than 5 random inputs: {100 * sum(gains) / len(gains):.1f} points, "
          f"95% interval {100 * boot[500]:.1f} to {100 * boot[19_500]:.1f}")


if __name__ == "__main__":
    mp.set_start_method("fork")
    main()
