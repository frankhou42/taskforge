"""Model calls through the Claude Code CLI, which uses the signed-in plan, not an API key.

Stands in for `anthropic.Anthropic` in propose.py: same arguments, same shape of answer.
Each call runs in an empty folder without tools, settings, memory, skills or a saved session,
and with our system prompt instead of Claude Code's. Claude Code still adds some text of its
own, so the model doesn't see exactly what it would see through the API.

`cost_usd` in the rows is then the API list price of the tokens, not money spent.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from types import SimpleNamespace as NS

TIMEOUT = 600


class APIConnectionError(Exception):
    """One call hung. propose.py knows this name as a lost connection and records it."""


class ClaudeCodeError(RuntimeError):
    """Not signed in, plan limit reached, another model answered: stop the whole run."""


class ClaudeCode:
    def __init__(self, run=subprocess.run):
        self.run = run
        self.messages = self

    def create(self, *, model, max_tokens, system, messages, output_config):
        # A key in the environment would be billed instead of the plan.
        env = {k: v for k, v in os.environ.items()
               if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
        env["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = str(max_tokens)
        cmd = ["claude", "-p", "--model", model, "--effort", output_config["effort"],
               "--system-prompt", system, "--tools", "", "--safe-mode", "--strict-mcp-config",
               "--disable-slash-commands", "--no-session-persistence",
               "--output-format", "json",
               "--json-schema", json.dumps(output_config["format"]["schema"])]
        with tempfile.TemporaryDirectory() as empty:
            try:
                done = self.run(cmd, input=messages[0]["content"], capture_output=True,
                                text=True, cwd=empty, env=env, timeout=TIMEOUT)
            except subprocess.TimeoutExpired as e:
                raise APIConnectionError(f"no answer in {TIMEOUT} s") from e
        try:
            got = json.loads(done.stdout)
        except ValueError as e:
            raise ClaudeCodeError((done.stderr or done.stdout)[-300:]) from e
        used = set(got.get("modelUsage") or {})
        if used and used != {model}:
            raise ClaudeCodeError(f"answered by {sorted(used)}, not {model} alone")
        refused = got.get("stop_reason") == "refusal"
        if got.get("is_error") and not refused:
            raise ClaudeCodeError(str(got.get("result") or got.get("subtype"))[:300])
        answer = got.get("structured_output")
        u = got["usage"]
        return NS(
            model=model, _request_id=got.get("session_id"),
            stop_reason="refusal" if refused else "end_turn",
            content=[NS(type="text", text=json.dumps(answer) if answer is not None
                        else str(got.get("result") or ""))],
            usage=NS(input_tokens=u["input_tokens"] + u.get("cache_creation_input_tokens", 0)
                     + u.get("cache_read_input_tokens", 0), output_tokens=u["output_tokens"]))
