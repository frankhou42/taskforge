"""Tests for the model proposer. A fake client stands in for the API."""
import json
from dataclasses import replace
from types import SimpleNamespace as NS

import pytest

from taskforge import propose as P
from taskforge.tasks import DEV_TASKS

PAIRS = [(t, c) for t in DEV_TASKS for c in t.candidates]
GOOD = json.dumps({"inputs": ["([1, 0],)", "([],)"]})


class APIConnectionError(Exception):  # same names as the SDK's classes
    pass


class AuthenticationError(Exception):
    status_code = 401


class FakeClient:
    def __init__(self, answer=GOOD, stop="end_turn", exc=None, tokens=(100, 200)):
        self.answer, self.stop, self.exc, self.tokens = answer, stop, exc, tokens
        self.calls = []
        self.messages = self

    def create(self, **kw):
        self.calls.append(kw)
        if self.exc:
            raise self.exc
        return NS(model=P.MODEL, stop_reason=self.stop, _request_id="req_x",
                  content=[NS(type="thinking", thinking=""), NS(type="text", text=self.answer)],
                  usage=NS(input_tokens=self.tokens[0], output_tokens=self.tokens[1]))


def go(tmp_path, client, pairs=PAIRS[:3], repeats=1, max_usd=100.0, **kw):
    out = tmp_path / "p.jsonl"
    return P.propose(pairs, out, repeats, "v1", max_usd, client=client, **kw), P.load_rows(out)


@pytest.mark.parametrize("version", P.PROMPTS)
def test_prompt_leaks_nothing(version):
    for task, cand in PAIRS:
        prompt = "\n".join(P.build_prompt(task, cand, version))
        assert cand.note not in prompt
        assert "buggy" not in prompt and "witness" not in prompt
        assert task.spec in prompt and cand.code.strip() in prompt
        # Changing anything the model must not see leaves the prompt unchanged.
        other = replace(cand, id="ZZZ", note="ZZZ",
                        label="correct" if cand.label == "buggy" else "buggy",
                        witness=None if cand.label == "buggy" else ("ZZZ",))
        blind = replace(task, id="ZZZ", hidden=[], candidates=[other])
        assert "\n".join(P.build_prompt(blind, other, version)) == prompt


def test_rows_and_request(tmp_path):
    client = FakeClient()
    summary, rows = go(tmp_path, client, repeats=2)
    assert summary["completed"] == len(rows) == 6 and summary["errors"] == 0
    assert all(tuple(r) == P.FIELDS for r in rows)
    assert rows[0]["inputs"] == ["([1, 0],)", "([],)"]
    assert rows[0]["cost_usd"] == pytest.approx((100 * 4 + 200 * 20) / 1e6)
    kw = client.calls[0]
    assert kw["model"] == "claude-opus-5-5" and kw["output_config"]["effort"] == "medium"
    assert "fallbacks" not in kw


def test_resume_skips_existing_rows_and_counts_their_spend(tmp_path):
    first, _ = go(tmp_path, FakeClient())
    client = FakeClient()
    summary, rows = go(tmp_path, client, repeats=2)
    assert len(client.calls) == 3 and len(rows) == 6
    assert summary["skipped_existing"] == 3
    assert summary["spent_usd"] == pytest.approx(2 * first["spent_usd"])


def test_cap_holds_even_if_every_call_costs_the_maximum(tmp_path):
    client = FakeClient(tokens=(1_000, P.MAX_TOKENS))
    summary, rows = go(tmp_path, client, pairs=PAIRS[:20], max_usd=1.5, workers=8)
    assert summary["capped"] and 0 < len(rows) < 20
    assert summary["spent_usd"] <= 1.5
    again = FakeClient()
    summary, _ = go(tmp_path, again, pairs=PAIRS[:20], max_usd=1.5)
    assert not again.calls and summary["capped"]


def test_reservation_is_released_when_calls_are_cheap(tmp_path):
    summary, rows = go(tmp_path, FakeClient(), pairs=PAIRS[:20], max_usd=0.6)
    assert not summary["capped"] and len(rows) == 20


@pytest.mark.parametrize("client, error", [
    (FakeClient(answer="", stop="refusal"), "stop_reason: refusal"),
    (FakeClient(answer='{"inputs": ["(1', stop="max_tokens"), "stop_reason: max_tokens"),
    (FakeClient(answer="not json"), "unparseable"),
    (FakeClient(answer='{"inputs": [1, 2]}'), "unparseable"),
    (FakeClient(answer="[]"), "unparseable"),
])
def test_bad_answers_give_no_inputs_but_stay_on_record(tmp_path, client, error):
    summary, rows = go(tmp_path, client)
    assert summary["errors"] == len(rows) == 3
    assert all(r["inputs"] == [] and r["error"].startswith(error) for r in rows)
    assert all(r["cost_usd"] > 0 for r in rows)


def test_transport_failure_is_recorded_and_still_reported_on_resume(tmp_path):
    _, rows = go(tmp_path, FakeClient(exc=APIConnectionError("down")))
    assert all(r["error"].startswith("transport") and r["cost_usd"] is None for r in rows)
    client = FakeClient()
    summary, rows = go(tmp_path, client)
    assert not client.calls and summary["errors"] == 3
    assert summary["spent_usd"] == pytest.approx(3 * P.UNKNOWN_COST_USD, abs=1e-3)


def test_auth_error_aborts_without_rows(tmp_path):
    client = FakeClient(exc=AuthenticationError("bad key"))
    with pytest.raises(P.ProposerAborted, match="bad key"):
        go(tmp_path, client, pairs=PAIRS[:20], workers=2)
    assert len(client.calls) <= 2
    assert P.load_rows(tmp_path / "p.jsonl") == []
