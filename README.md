# TaskForge

A small benchmark for **graders**, not for solvers. It contains 15 Python coding tasks and 60 candidate answers, each individually labeled correct or buggy. Claude, an AI model, wrote the tasks, candidates, labels and code; the automated checks below test the labels, and two LLMs reviewed a sample of them blind ([results](results/label_review/README.md)). No person has reviewed them. Four common ways of grading code are run over every candidate, and their verdicts are compared with the labels. The output answers two questions for each grader: which buggy answers did it let through, and which correct answers did it reject?

```
$ uv run taskforge
grader             false passes   false fails
examples_only        27/35          2/25
hidden_exact         14/35          6/25
hidden_repr          13/35          7/25
hidden_checker       11/35          1/25

sanity=ok labels=ok deterministic=ok  (17.3s) -> results/report.md
```

| Grader | What it runs | False passes (buggy accepted) | False fails (correct rejected) |
|---|---|---:|---:|
| `examples_only` | only the examples shown in the spec, compared with `==` | 27/35 (77%) | 2/25 (8%) |
| `hidden_exact` | examples + 2–7 hidden tests per task, `==` | 14/35 (40%) | 6/25 (24%) |
| `hidden_repr` | same tests, `repr()` string match (like a stdout-diff judge) | 13/35 (37%) | 7/25 (28%) |
| `hidden_checker` | same tests, judged by a per-task validity checker | 11/35 (31%) | 1/25 (4%) |

Full per-candidate verdicts, with the first failing test for each rejection, are in [`results/report.md`](results/report.md). Raw data is in [`results/verdicts.csv`](results/verdicts.csv) and [`results/oracle.csv`](results/oracle.csv). Settings are in [`results/summary.json`](results/summary.json).

## What the results show

**Example-only tests are a weak signal.** They accepted 27 of 35 buggy answers. The examples in a spec show what the function does. They are not chosen to exercise edge cases such as empty input, all-negative values, unsorted input, or `..` at the root.

**Exact-match grading rejects correct answers for reasons unrelated to correctness.** Six of 25 correct answers fail `hidden_exact`:

- *Several answers are valid, and the grader expects one.* Both topological sorts (`topo_sort/kahn`, `topo_sort/dfs`) output `[0, 2, 1, 3]`. That order is valid, but the expected value is `[0, 1, 2, 3]`.
- *The representation differs.* Some answers return tuples where the expected value holds lists (`merge_intervals/tuples`, `rotate/zip_tuples`), and the spec allows either.
- *Floats differ in the last bit.* `average/running_total` returns `0.20000000000000004` where the reference returns `0.19999999999999998`. Both are within 1e-16 of the true mean.
- *A timeout.* `fib/naive_recursive` is exponential but correct, and the spec sets no time limit. Even the best grader rejects it, so the problem lies in the spec, not the comparison (next section).

A `repr` judge adds one more false fail: a `Counter` compares equal to the expected `dict` but prints differently.

**A timeout isn't a wrong answer, and one sentence in the spec decides what it means.** The report files each rejection under the strongest evidence the grader saw:

| Grader | Wrong answer | Crash | Timeout only | Valid answer, rejected for its form |
|---|---:|---:|---:|---:|
| `examples_only` | 6 + 0 | 1 + 0 | 1 + 0 | 0 + 2 |
| `hidden_exact` | 16 + 0 | 4 + 0 | 1 + 1 | 0 + 5 |
| `hidden_repr` | 17 + 0 | 4 + 0 | 1 + 1 | 0 + 6 |
| `hidden_checker` | 19 + 0 | 4 + 0 | 1 + 1 | 0 + 0 |

*(buggy + correct submissions)*

Two submissions are rejected by timeout only. `first_index/no_progress` is stuck in an infinite loop. `fib/naive_recursive` is right but slow. The grader sees the same thing both times. To show what the spec changes, `fib_timed` is the same task plus "*Each call must return within 1 second for every n up to 90.*" The code is identical, but its label flips from correct to buggy, and the same rejection goes from a false fail to a correct verdict. It is reported separately and not counted in the rates.

**`==` lets through one bug that a string judge catches.** `parse_duration/float_total` returns `5400.0` where the spec requires an int. `5400.0 == 5400` is true in Python, so both `==` graders pass it. `hidden_repr` and the checker reject it.

**A validity checker fixes false fails but barely moves false passes.** With the checker, false passes go from 14 to 11. All 11 that remain are coverage gaps: no hidden test reaches the bug. Some examples:

| Candidate | Bug | Input that exposes it |
|---|---|---|
| `second_largest/falsy_zero` | `if top[1]` treats a 0 answer as missing | `[1, 0]` |
| `merge_intervals/no_max` | overwrites the end instead of `max` | `[[1, 10], [2, 3]]` |
| `fib/binet_float` | float closed form, wrong from n = 71 | `71` |
| `is_palindrome/ascii_regex` | the common `[^a-z0-9]` regex drops `é` | `"éa"` |
| `normalize_path/normpath` | `posixpath.normpath` keeps a leading `//` | `"//a"` |
| `topo_sort/dedup_adjacency` | a duplicate edge makes a DAG look cyclic | `(2, [(0,1), (0,1)])` |
| `shortest_path/dfs_first_path` | DFS returns the first path found, not the shortest | a 4×3 grid |

The two mutation bugs (`chunk/destructive`, `rotate/in_place`) show the other side. They return the right value but modify the caller's input, which the spec forbids. Only the checker, which compares the arguments before and after the call, catches them.

**Random testing is not a fix either.** The oracle column in the report shows how many of 300 random inputs exposed each bug. Some bugs show up often (`parse_duration/float_total` 300/300). Others almost never do: `shortest_path/dfs_first_path` 2/300, `second_largest/index_error` 0/300, `fib/binet_float` 0/300, because the generator keeps n ≤ 24. Bugs that need a specific input need someone to write that input.

## How the labels are checked

Three automated guards protect the labels:

1. **Task sanity.** Every expected value in every test must pass the task's checker. The reference solution, run in the same sandbox, must pass all four graders. This check caught a wrong expected value: the mean of `[0.1, 0.2, 0.3]` was written as `0.20000000000000004`, but since Python 3.12 `sum()` uses compensated summation and returns `0.19999999999999998`. The repo therefore requires Python ≥ 3.12.
2. **Label oracle.** Every **buggy** label must come with a *witness* input on which the candidate gives an invalid answer, and the run fails if it doesn't. Every **correct** label must produce valid answers on 300 seeded random inputs. Random testing can't prove an answer correct, but it does catch a mislabel.
3. **Determinism.** The whole grading pass runs twice, and the run fails if any verdict differs. Candidates run with `PYTHONHASHSEED=0`. Without it, `dedupe/set_order` can come out in a different order on each run, because string hashing is randomized per process.

Each candidate runs in a separate Python process with a per-call `SIGALRM` timeout (1 s for graders, 2 s for the oracle). Exceptions and timeouts both count as failures. The timeout exception derives from `BaseException`, so a candidate's `except Exception` can't swallow it. This process boundary handles crashes and hangs. It is **not** a security sandbox, and it is meant only for the candidates in this repo.

## Limits

- **The rates are not an estimate of grader error rates in general.** The same author (Claude) wrote the candidates, the bugs and the hidden tests. With different bugs or more tests the percentages would change. The numbers are useful for comparing graders on the same 60 candidates and for listing the kinds of failure. They don't predict how often the graders are wrong in general.
- The sample is small: 35 buggy and 25 correct candidates. A difference of one or two candidates is noise.
- Some labels depend on how the spec is read. Where it matters, the spec states the rule (tuples allowed, int required, don't mutate the input, `...` is an ordinary name). The note on each candidate explains its label.
- The checker grader uses the same validity checker as the oracle. Its low false-fail rate is partly by construction. Its false-pass rate is not, because it runs only the hidden tests.

## Next: do model-proposed tests beat random ones?

[DESIGN.md](DESIGN.md) is the protocol for an experiment on a private holdout. It has not been run yet. The holdout is written by another company's LLM, not by a person, and DESIGN.md says what that weakens. The model arm runs through Claude Code.

The random arm and a secondary arm of simple edge cases (empty, one item, duplicates, zero, negative, very large) have been run on the 20 development tasks. They were used to build the method, so this is a guide to what to look for, not a result. Bugs caught, by kind of mistake:

| Kind | Bugs | Checker | + 5 random inputs | + up to 5 edge cases |
|---|---:|---:|---:|---:|
| boundary | 12 | 9 | 10.5 | 10 |
| ordering | 5 | 5 | 5 | 5 |
| partial (handles only some allowed inputs) | 22 | 8 | 13.9 | 8 |
| numeric | 9 | 3 | **3** | 4 |
| mutation | 2 | 2 | 2 | 2 |
| algorithm | 10 | 7 | 8.2 | 8 |
| **all** | 60 | 34 | 42.6 | 37 |

The simple edge cases catch 3 bugs that the checker misses, and random inputs catch 8.6 on average. Random inputs help most with partial implementations and not at all with numeric bugs, which need one particular value: `fib(71)`, a version component of 1000 or more, `243` in base 3. A model that reads the code has the most room to help there. All the misses, each with an input that exposes it, are in [`results/experiment_dev/report.md`](results/experiment_dev/report.md). Claude assigned the kinds, and nobody has reviewed them.

```sh
uv run python -m taskforge.experiment score                              # checker, random and edge-case arms, no network
uv run python -m taskforge.experiment propose --via claude-code          # model arm, with your Claude plan
uv run --extra experiment python -m taskforge.experiment propose --max-usd 10   # the same through the API, costs money
uv run python -m taskforge.manifest PATH                                 # check a holdout (see HOLDOUT.md)
uv run python -m taskforge.review make --out ../label-review             # 24 specs and submissions, no labels
uv run python -m taskforge.review score ../label-review/answers.csv      # compare the answers with the labels
```

`review` is for a second reviewer, a person or an LLM. The sheet leaves out submission names, notes and labels. The score lists every disagreement and every spec the reviewer found unclear, and runs the failing inputs they give.

## Run it

Requires Python ≥ 3.12 and [uv](https://docs.astral.sh/uv/). There are no runtime dependencies.

```sh
uv sync
uv run taskforge              # writes results/; exits 1 on any sanity/label/determinism failure
uv run pytest -q              # harness tests (runner, graders, oracle) + one full run
```

## Layout

```
src/taskforge/core.py         Task/Candidate types, subprocess runner
src/taskforge/_child.py       sandbox child: per-call timeout, captures mutation
src/taskforge/graders.py      the four graders + validity function
src/taskforge/evaluate.py     sanity checks, label oracle, double grading run
src/taskforge/__main__.py     CLI and report writer
src/taskforge/families.py     kinds of mistakes, and catch rates per kind
src/taskforge/review.py       blind label review by a second reviewer
src/taskforge/tasks/*.py      the 15 tasks, 5 development tasks and the timed Fibonacci variant, with candidates, notes, witnesses
tests/test_harness.py         tests for the harness itself
```

To add a task, define a `Task` with a spec, a reference solution, visible and hidden tests, a `check(args, output)` validity function, and a random input generator. Then list its candidates, giving each buggy one a witness. `uv run taskforge` refuses to report until the task passes the sanity check and the label oracle.
