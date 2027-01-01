"""End-to-end test of the scoring command on recorded responses, plus the freeze guard."""
import json

import pytest

from taskforge import experiment, manifest, propose, stats
from taskforge.extra import passes_checker
from taskforge.tasks import DEV_TASKS


def _row(task, cand, inputs, version="v1"):
    row = dict.fromkeys(propose.FIELDS)
    row.update(task=task.id, candidate=cand.id, repeat=0, prompt_version=version,
               model="fake", inputs=inputs, cost_usd=0.01, latency_s=1.0,
               input_tokens=10, output_tokens=10)
    return row


@pytest.mark.slow
def test_score_with_perfect_and_useless_proposals(tmp_path):
    """Proposing every witness catches every bug and rejects no extra correct code."""
    pairs = [(t, c) for t in DEV_TASKS for c in t.candidates if passes_checker(t, c)]

    def score(name, inputs_for):
        out = tmp_path / name
        out.mkdir()
        (out / "responses.jsonl").write_text("".join(
            json.dumps(_row(t, c, inputs_for(t, c))) + "\n" for t, c in pairs))
        assert experiment.main(["score", "--out", str(out)]) == 0
        rows = json.loads((out / "rows.json").read_text())
        return {(r["task"], r["candidate"], r["arm"]): r for r in rows}

    perfect = score("perfect", lambda t, c: [repr(c.witness)] if c.witness else ["(0,)"])
    useless = score("useless", lambda t, c: ["not python"])
    for (task, cand, arm), r in perfect.items():
        if arm != "checker_model5":
            continue
        checker = perfect[task, cand, "hidden_checker"]["accept"]
        assert r["accept"] == (0 if r["label"] == "buggy" else checker)
        assert useless[task, cand, arm]["accept"] == checker


def test_missing_response_is_an_error(tmp_path):
    t = DEV_TASKS[0]
    with pytest.raises(SystemExit, match="no recorded response"):
        experiment.run_arms([t], {}, 1)


def test_unfrozen_design_blocks_the_holdout(tmp_path):
    f = tmp_path / "h.py"
    f.write_text("raise RuntimeError('holdout was opened')\n")
    with pytest.raises(SystemExit, match="refusing to touch the holdout"):
        experiment.main(["score", "--holdout", str(f), "--out", str(tmp_path)])


def test_published_holdout_is_the_one_that_was_frozen():
    design = (experiment.ROOT / "DESIGN.md").read_text()
    assert manifest.content_hash(experiment.ROOT / "holdout") in design


def test_recorded_holdout_rows_give_the_published_result():
    folder = experiment.ROOT / "results" / "experiment_holdout"
    result = json.loads((folder / "result.json").read_text())
    again = json.loads(json.dumps(stats.analyze(json.loads((folder / "rows.json").read_text()))))
    assert {k: result[k] for k in again} == again
    assert stats.outcome(again) == "stretch"
