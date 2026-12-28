"""Rejection kinds, the two-spec pair, bug families and the blind label review."""
import csv

import pytest

from taskforge import families, review
from taskforge.core import Result
from taskforge.evaluate import check_task, grade_all, oracle
from taskforge.graders import GRADERS, rejection_kind
from taskforge.tasks import ALL_TASKS, DEV_TASKS
from taskforge.tasks.lists import FIB
from taskforge.tasks.variants import FIB_TIMED

G = {g.name: g for g in GRADERS}


def ok(value, args=()):
    return Result("ok", output=value, args_after=args)


@pytest.mark.parametrize("bad, kind", [
    ([Result("timeout")], "timeout only"),
    ([Result("timeout"), Result("error", error="E")], "crash"),
    ([Result("timeout"), Result("error", error="E"), ok(-1)], "wrong answer"),
    ([], ""),
])
def test_rejection_kind_reports_the_strongest_evidence(bad, kind):
    good = [ok(v) for _, v in FIB.suite]
    assert rejection_kind(G["hidden_checker"], FIB, bad + good[len(bad):]) == kind


def test_a_valid_answer_rejected_for_its_form_is_not_called_wrong():
    task = next(t for t in ALL_TASKS if t.id == "rotate")
    results = [Result("ok", output=[tuple(r) for r in v], args_after=a) for a, v in task.suite]
    assert rejection_kind(G["hidden_exact"], task, results) == "valid answer"
    assert rejection_kind(G["hidden_checker"], task, results) == ""


def test_stating_a_time_limit_flips_the_label_and_both_labels_hold():
    from concurrent.futures import ThreadPoolExecutor
    assert not check_task(FIB_TIMED)
    slow = {}
    for task in (FIB, FIB_TIMED):
        cand = next(c for c in task.candidates if c.id == "naive_recursive")
        slow[task.id] = cand
        assert oracle(task, cand)[1] is None
    assert slow["fib"].code == slow["fib_timed"].code
    assert (slow["fib"].label, slow["fib_timed"].label) == ("correct", "buggy")
    with ThreadPoolExecutor(2) as pool:
        kinds = {(v.task, v.kind) for v in grade_all([FIB, FIB_TIMED], pool)
                 if v.candidate == "naive_recursive" and v.grader == "hidden_checker"}
    assert kinds == {("fib", "timeout only"), ("fib_timed", "timeout only")}


def test_every_development_bug_has_one_family():
    bugs = {f"{t.id}/{c.id}" for t in DEV_TASKS for c in t.candidates if c.label == "buggy"}
    assert set(families.FAMILY) == bugs
    assert sum(len(b.split()) for b in families._MEMBERS.values()) == len(bugs)


def test_family_table_counts_catches_and_lists_misses():
    rows = [{"task": "fib", "candidate": c.id, "arm": a, "accept": v}
            for c in FIB.candidates if c.label == "buggy"
            for a, v in (("hidden_checker", 1.0 if c.id == "binet_float" else 0.0),
                         ("checker_random5", 0.75 if c.id == "binet_float" else 0.0))]
    text = families.render([FIB], rows)
    assert "| 0/1 | 0.2/1 |" in text or "| 0/1 | 0.3/1 |" in text
    assert "`fib/binet_float` (numeric)" in text and "fib/off_by_one`" not in text


def _answers(folder, fill):
    path = folder / "answers.csv"
    rows = list(csv.DictReader(path.open(newline="")))
    for row, (t, c) in zip(rows, review.sample(24, 0)):
        row.update(fill(t, c))
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=review.FIELDS)
        w.writeheader()
        w.writerows(rows)
    return path


def test_review_sheet_hides_labels_names_and_notes(tmp_path):
    review.make(tmp_path, 24, 0)
    sheet = (tmp_path / "sheet.md").read_text()
    picked = review.sample(24, 0)
    assert [c.label for _, c in picked].count("buggy") == 12
    for t, c in picked:
        assert c.code.strip() in sheet
        assert c.note not in sheet and f"{t.id}/{c.id}" not in sheet
    with pytest.raises(SystemExit):
        review.make(tmp_path, 24, 0)  # never overwrite someone's answers


def test_review_scores_agreement_and_runs_the_inputs(tmp_path):
    review.make(tmp_path, 24, 0)
    first = review.sample(24, 0)[0]

    def fill(t, c):
        flip = (t, c) == first
        verdict = {"correct": "buggy", "buggy": "correct"}[c.label] if flip else c.label
        return {"verdict": verdict, "failing_input": repr(c.witness) if c.witness else ""}

    text = review.score(_answers(tmp_path, fill))
    assert "Agrees with the label on 23 of 24" in text
    assert text.count("fails, as the reviewer says") == 12
    assert "does not fail" not in text


def test_review_refuses_missing_verdicts(tmp_path):
    review.make(tmp_path, 24, 0)
    with pytest.raises(SystemExit):
        review.score(tmp_path / "answers.csv")
