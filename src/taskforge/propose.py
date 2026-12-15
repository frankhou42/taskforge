"""Model arm of the experiment in DESIGN.md: ask a pinned model for test inputs.

The model sees the spec, the function name, the visible examples and the
submission's code. It never sees the label, note, witness, hidden tests or
submission id. It only proposes inputs; the task's checker judges them.

Every call becomes one row of a JSONL file, so scoring can be replayed without
the API. Needs the `anthropic` package and credentials only for live calls.
"""
from __future__ import annotations

import json
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path
from typing import Any, Iterable

from .core import Candidate, Task

MODEL = "claude-opus-5-5"
EFFORT = "medium"
MAX_TOKENS = 16_000  # includes thinking
MAX_RETRIES = 3
USD_PER_MTOK_IN = 4.00
USD_PER_MTOK_OUT = 20.00
# Charged against the cap when a call's cost is unknown (no response arrived).
UNKNOWN_COST_USD = (10_000 * USD_PER_MTOK_IN + MAX_TOKENS * USD_PER_MTOK_OUT) / 1e6

FIELDS = ("task", "candidate", "repeat", "prompt_version", "model", "effort", "raw",
          "inputs", "stop_reason", "error", "input_tokens", "output_tokens",
          "cost_usd", "latency_s", "request_id")

SCHEMA = {
    "type": "object",
    "properties": {"inputs": {"type": "array", "items": {"type": "string"}}},
    "required": ["inputs"],
    "additionalProperties": False,
}

# version -> (system, user template). Never edit a version that has been run;
# add a new one. DESIGN.md allows at most 3.
PROMPTS = {
    "v1": (
        "You write test inputs for Python functions. You get a specification and one "
        "implementation, which may or may not satisfy it. Propose the inputs most "
        "likely to make the implementation violate the specification, if any exist.",
        """\
Specification of `{entry}`:
{spec}

Examples:
{examples}

Implementation:
```python
{code}
```

Propose up to 5 different test inputs, strongest first. Only the first 5 count.

- Each input is a string holding a Python literal tuple of the positional arguments, \
for example "([1, 2], 3)" for two arguments or "('abc',)" for one.
- Use literals only: write every value out in full, with no names, calls or \
expressions such as 'a' * 10 or 10**9.
- Every input must satisfy all preconditions in the specification. An invalid input \
is discarded and not replaced.
- Keep inputs small: at most 20 elements per list and 60 characters per string.
- Do not give expected outputs.""",
    ),
}


class ProposerAborted(RuntimeError):
    """The run stopped on an error that would repeat for every call."""


def build_prompt(task: Task, cand: Candidate, version: str) -> tuple[str, str]:
    system, template = PROMPTS[version]
    examples = "\n".join(
        f"{task.entry}({', '.join(map(repr, args))}) -> {expected!r}"
        for args, expected in task.visible)
    return system, template.format(entry=task.entry, spec=task.spec, examples=examples,
                                   code=cand.code.strip())


def _cost(tokens_in: int, tokens_out: int) -> float:
    return (tokens_in * USD_PER_MTOK_IN + tokens_out * USD_PER_MTOK_OUT) / 1e6


def _reservation(system: str, user: str) -> float:
    """Upper bound on one response: a token is at least one byte of prompt."""
    prompt = len((system + user + json.dumps(SCHEMA)).encode()) + 1_000
    return _cost(prompt, MAX_TOKENS)


def _parse(raw: str) -> list[str]:
    inputs = json.loads(raw)["inputs"]
    if not isinstance(inputs, list) or not all(isinstance(x, str) for x in inputs):
        raise ValueError("inputs is not a list of strings")
    return inputs


# Matched by class name so this module never has to import the SDK.
_SPEND_LIMIT = {"ContractSpendLimitReachedError", "EnforcedSpendLimitReachedError"}
_TRANSPORT = {"APIConnectionError", "RateLimitError", "InternalServerError",
              "RequestTimeoutError", "ConflictError"}


def _is_transport(e: Exception) -> bool:
    names = {c.__name__ for c in type(e).__mro__}
    return bool(names & _TRANSPORT) and not names & _SPEND_LIMIT


def _call(client: Any, key: tuple, system: str, user: str) -> dict:
    row = dict.fromkeys(FIELDS)
    row.update(zip(("task", "candidate", "repeat", "prompt_version"), key),
               model=MODEL, effort=EFFORT, raw="", inputs=[])
    t0 = time.monotonic()
    try:
        # No refusal fallback model on purpose: it would answer with a model other
        # than the pinned one. A refusal counts as no extra inputs.
        resp = client.messages.create(
            model=MODEL, max_tokens=MAX_TOKENS, system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"effort": EFFORT,
                           "format": {"type": "json_schema", "schema": SCHEMA}})
    except Exception as e:
        if not _is_transport(e):
            raise
        got_status = getattr(e, "status_code", None) is not None
        row.update(error=f"transport: {type(e).__name__}: {e}",
                   latency_s=round(time.monotonic() - t0, 3),
                   request_id=getattr(e, "request_id", None),
                   cost_usd=0.0 if got_status else None)
        return row
    usage = resp.usage
    row.update(
        model=resp.model, stop_reason=resp.stop_reason,
        raw="".join(b.text for b in resp.content if b.type == "text"),
        input_tokens=usage.input_tokens, output_tokens=usage.output_tokens,
        cost_usd=_cost(usage.input_tokens, usage.output_tokens),
        latency_s=round(time.monotonic() - t0, 3),
        request_id=getattr(resp, "_request_id", None))
    if resp.stop_reason != "end_turn":
        row["error"] = f"stop_reason: {resp.stop_reason}"
    else:
        try:
            row["inputs"] = _parse(row["raw"])
        except (ValueError, KeyError, TypeError) as e:
            row["error"] = f"unparseable: {type(e).__name__}: {e}"
    return row


def _key(row: dict) -> tuple:
    return row["task"], row["candidate"], row["repeat"], row["prompt_version"]


def load_rows(path: Path) -> list[dict]:
    if not Path(path).exists():
        return []
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line]


def _spent(row: dict) -> float:
    return UNKNOWN_COST_USD if row["cost_usd"] is None else row["cost_usd"]


def propose(tasks_and_cands: Iterable[tuple[Task, Candidate]], out: Path, repeats: int,
            version: str, max_usd: float, client: Any = None, workers: int = 4) -> dict:
    """Append one row per (task, candidate, repeat) to `out` and return a summary.

    Resuming: rows already in `out` are skipped, whatever their outcome.

    Failures: a refusal, a cut-off or unparseable answer, and a transport error
    that outlasts the SDK's retries are all recorded with `error` set and
    `inputs` empty. As DESIGN.md requires, that submission gets no extra inputs
    and stays in the results. A resumed run does not retry such rows but counts
    them in the summary's `errors`. Delete a row to retry it, and disclose that.

    Any other error (bad credentials, no credit, a rejected request) would hit
    every call, so it raises ProposerAborted and writes no row for that call.
    Answers already in flight are still saved.

    Cap: a call starts only if spend in `out` plus the worst case of every
    running call fits in `max_usd`. A call that ends without a response has
    cost_usd null and counts as UNKNOWN_COST_USD. Billing for attempts the SDK
    retried internally can't be seen here.
    """
    out = Path(out)
    existing = load_rows(out)
    for r in existing:
        if not r["model"].startswith(MODEL) or r["effort"] != EFFORT:
            raise ValueError(f"{out} has rows from {r['model']} at effort {r['effort']}; "
                             f"this run uses {MODEL} at {EFFORT}")
    done = {_key(r) for r in existing}
    spent = sum(map(_spent, existing))

    todo = []
    pairs = list(tasks_and_cands)
    for repeat in range(repeats):
        for task, cand in pairs:
            key = (task.id, cand.id, repeat, version)
            if key not in done:
                todo.append((key, *build_prompt(task, cand, version)))
    planned = len(todo)

    if client is None and todo:
        import anthropic
        client = anthropic.Anthropic(max_retries=MAX_RETRIES)

    rows: list[dict] = []
    running: dict = {}  # future -> reserved USD
    abort: Exception | None = None
    out.parent.mkdir(parents=True, exist_ok=True)
    todo.reverse()
    with open(out, "a") as f, ThreadPoolExecutor(workers) as pool:
        while True:
            while todo and abort is None and len(running) < workers:
                key, system, user = todo[-1]
                need = _reservation(system, user)
                if spent + sum(running.values()) + need > max_usd:
                    break
                todo.pop()
                running[pool.submit(_call, client, key, system, user)] = need
            if not running:
                break
            for fut in wait(running, return_when=FIRST_COMPLETED).done:
                del running[fut]
                try:
                    row = fut.result()
                except Exception as e:  # noqa: BLE001 - re-raised below
                    abort = abort or e
                    continue
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
                spent += _spent(row)
                rows.append(row)
    if abort is not None:
        raise ProposerAborted(f"{type(abort).__name__}: {abort}") from abort
    return {
        "planned": planned, "completed": len(rows), "skipped_existing": len(existing),
        "not_started": len(todo), "capped": bool(todo),
        "errors": sum(r["error"] is not None for r in existing + rows),
        "spent_usd": round(spent, 4), "max_usd": max_usd,
    }
