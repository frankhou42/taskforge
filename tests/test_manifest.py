"""Tests for the holdout checker."""
from pathlib import Path

import pytest

from taskforge.manifest import SEP, content_hash, load_tasks, main, validate

TEMPLATE = Path(__file__).parents[1] / "examples" / "holdout_template.py"


def _write(tmp_path, old="", new="", name="h.py"):
    text = TEMPLATE.read_text()
    assert old in text
    path = tmp_path / name
    path.write_text(text.replace(old, new) if old else text)
    return path


def test_template_passes(capsys):
    assert main([str(TEMPLATE), "--tasks", "1"]) == 0
    assert content_hash(TEMPLATE) in capsys.readouterr().out


def test_wrong_task_count_fails(capsys):
    assert main([str(TEMPLATE)]) == 1
    assert "expected 20 tasks, found 1" in capsys.readouterr().out


def test_broken_quota_is_reported():
    (task,) = load_tasks(TEMPLATE)
    task.candidates = [c for c in task.candidates if c.id != "through_float"]
    problems = validate([task])
    assert any("3 correct and 5 buggy" in p for p in problems)
    assert any("exactly 3 buggy" in p for p in problems)
    assert validate([task], quota=False) == []


def test_missing_or_too_strict_accepts_is_reported():
    (task,) = load_tasks(TEMPLATE)
    task.accepts = None
    assert validate([task]) == ["clamp: no accepts() validator"]
    task.accepts = lambda x, lo, hi: abs(x) < 100  # refuses the 2**53 + 1 witness
    assert any("refuses a witness" in p for p in validate([task]))


def test_slow_reference_is_reported(tmp_path):
    path = _write(tmp_path, "    return max(lo, min(x, hi))\n\"\"\")",
                  "    import time; time.sleep(0.3)\n        return max(lo, min(x, hi))\n\"\"\")")
    assert any("takes over" in p for p in validate(load_tasks(path)))


def test_mislabel_detail_is_hidden_by_default(tmp_path, capsys):
    path = _write(tmp_path, "return sorted([x, lo, hi])[1]", "return sorted([x, lo, hi])[0]")
    assert main([str(path), "--tasks", "1"]) == 1
    quiet = capsys.readouterr().out
    assert "clamp: a label contradicts" in quiet
    assert "median" not in quiet and SEP not in quiet
    assert main([str(path), "--tasks", "1", "--verbose"]) == 1
    assert "median" in capsys.readouterr().out


def test_load_error_does_not_leak(tmp_path, capsys):
    path = tmp_path / "h.py"
    path.write_text("raise ValueError('SECRET')\n")
    assert main([str(path)]) == 1
    out = capsys.readouterr()
    assert "SECRET" not in out.out + out.err


def test_id_collisions_are_refused(tmp_path):
    with pytest.raises(ValueError, match="development task"):
        load_tasks(_write(tmp_path, 'id="clamp"', 'id="fib"'))
    _write(tmp_path, name="h.py")
    _write(tmp_path, name="i.py")
    with pytest.raises(ValueError, match="used 2 times"):
        load_tasks(tmp_path)


def test_hash_changes_with_content_and_name(tmp_path):
    path = _write(tmp_path)
    before = content_hash(path)
    assert content_hash(path) == before
    path.write_text(path.read_text() + "\n")
    assert content_hash(path) != before
    assert content_hash(_write(tmp_path, name="other.py")) != before
