"""The Claude Code client, with a fake in place of the `claude` command."""
import json
import os
import subprocess
from types import SimpleNamespace as NS

import pytest

from taskforge import propose as P
from taskforge.claude_code import ClaudeCode
from taskforge.tasks import DEV_TASKS

PAIR = [(DEV_TASKS[0], DEV_TASKS[0].candidates[0])]


def reply(**changes):
    return {"is_error": False, "stop_reason": "tool_use", "session_id": "s",
            "structured_output": {"inputs": ["([1, 0],)"]},
            "modelUsage": {P.MODEL: {}},
            "usage": {"input_tokens": 2, "cache_creation_input_tokens": 1000,
                      "cache_read_input_tokens": 98, "output_tokens": 50}} | changes


class Fake:
    def __init__(self, out):
        self.out, self.calls = out, []

    def __call__(self, cmd, **kw):
        self.calls.append((cmd, kw, os.listdir(kw["cwd"])))
        if isinstance(self.out, Exception):
            raise self.out
        text = self.out if isinstance(self.out, str) else json.dumps(self.out)
        return NS(stdout=text, stderr="Not logged in")


def go(tmp_path, out):
    fake = Fake(out)
    path = tmp_path / "p.jsonl"
    P.propose(PAIR, path, 1, "v1", 10, client=ClaudeCode(fake))
    return fake, P.load_rows(path)


def test_a_call_is_isolated_and_uses_no_key(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    fake, (row,) = go(tmp_path, reply())
    cmd, kw, files = fake.calls[0]
    system, user = P.build_prompt(*PAIR[0], "v1")
    arg = lambda name: cmd[cmd.index(name) + 1]  # noqa: E731
    assert (arg("--model"), arg("--effort")) == ("claude-opus-5-5", "medium")
    assert (arg("--system-prompt"), arg("--tools"), kw["input"]) == (system, "", user)
    assert "--safe-mode" in cmd and "--no-session-persistence" in cmd
    assert files == [] and "ANTHROPIC_API_KEY" not in kw["env"]
    assert row["inputs"] == ["([1, 0],)"] and row["error"] is None
    assert (row["input_tokens"], row["output_tokens"]) == (1100, 50)


def test_refusal_and_timeout_are_recorded(tmp_path):
    _, (row,) = go(tmp_path, reply(stop_reason="refusal", is_error=True, structured_output=None))
    assert row["error"] == "stop_reason: refusal" and row["inputs"] == []
    (tmp_path / "b").mkdir()
    _, (row,) = go(tmp_path / "b", subprocess.TimeoutExpired("claude", 1))
    assert row["error"].startswith("transport")


@pytest.mark.parametrize("out", [
    "not json", reply(is_error=True, result="usage limit reached"),
    reply(modelUsage={P.MODEL: {}, "claude-haiku-5-5": {}})])
def test_limits_sign_in_and_other_models_stop_the_run(tmp_path, out):
    with pytest.raises(P.ProposerAborted):
        go(tmp_path, out)
    assert P.load_rows(tmp_path / "p.jsonl") == []
