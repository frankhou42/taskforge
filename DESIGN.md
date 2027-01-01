# Experiment design: model-proposed vs. random test inputs

**Status: FROZEN on January 1, 2027**, before any holdout submission was scored. The holdout's hash is under [Data](#data). Later changes go in a dated "Deviations" section.

## Question

Given the same budget of 5 extra test inputs per submission, do inputs proposed by a language model catch more buggy submissions than random inputs, without rejecting more correct ones?

## Arms

Every arm grades the same submissions.

| Arm | Role |
|---|---|
| `examples_only`, `hidden_exact`, `hidden_repr` | existing graders, reported for context |
| `hidden_checker` | existing best grader, first comparator |
| `checker_random5` | checker, then 5 inputs from the task's random generator. **Primary comparator** |
| `checker_edge5` | checker, then up to 5 simple edge cases made from the first visible example: empty, one item, duplicates, zero, negative, very large. **Secondary comparator** |
| `checker_model5` | checker, then up to 5 inputs proposed by a pinned model. **Treatment** |

All extended arms use the same rule: reject if the checker rejects, or if the submission gives an invalid answer on any extra input. The task's validity checker decides what is invalid. The model only proposes inputs and never sees or gives a verdict.

The model sees the spec, the visible examples and the submission's code. The random generator sees none of these, though its author knew the task. So a win means "a model that reads the code beats a hand-written generator", not "models pick better inputs in general".

The edge-case arm asks whether a fixed list of obvious inputs would do as well as the model. It sees no submission, and inputs the spec doesn't allow are skipped. The comparison with it is reported with its interval, but it never decides the outcome. Claude wrote its rules before seeing any score for it.

## What the public tasks already show

Measured on the 15 public tasks (35 buggy, 25 correct), with 3,000 random inputs per submission that passes the checker (`scripts/dev_pilot.py`):

| Grader | Buggy submissions accepted |
|---|---:|
| `hidden_checker` | 11/35 (31.4%) |
| + 1 random input | 8.8/35 expected (25.2%) |
| + 5 random inputs | 5.3/35 expected (15.3%) |
| + 20 random inputs | 2.4/35 expected (6.9%) |

Two consequences for the design:

1. **The headroom is small.** If the holdout looked like the public set, a perfect model arm could win by at most about 15 points. A 10-point win would need it to remove two-thirds of the baseline's misses.
2. **Extra inputs can only add rejections.** The model arm can never accept more bugs than the checker alone, so "no worse than the checker on false passes" is a code assertion here, not a success criterion. Its false rejects can come only from invalid inputs, timeouts or a wrong checker.

## Data

- **Development: 20 tasks.** The 15 public tasks plus 5 new ones. The public tasks and submissions were written with an AI model (Claude) and are public, so they are never used as evidence.
- **Holdout: 20 private tasks**, each with 3 correct and 5 buggy submissions (60 correct, 100 buggy), covering edge cases, ordering and ties, invalid-input behavior where the spec defines it, and partial implementations. An LLM writes them, not a person (next section).
- **Bug quota.** Of each task's 5 buggy submissions, 3 must pass `hidden_checker` and 2 must fail it. All extended arms contain the checker, so the quota favors none of them, and it raises the expected baseline to about 29% false passes. Nobody may select bugs by whether random or model inputs catch them.
- **The cost of the quota:** overall false-pass rates on the holdout are set partly by design. Only differences between arms are findings.

Order of work for the holdout, done by its writer:

1. Write specs, reference solutions, validity checkers, input validators and generators.
2. Freeze the hidden tests. If one later proves wrong, fix it, discard that task's submissions and write new ones.
3. Only then write submissions until the quota is met. Every buggy one needs a witness input. Every correct one must pass 300 random inputs.
4. Keep task families and near-duplicates of development tasks out.
5. Check labels against the spec, then hash the manifest.

The check can't prove that the tests were frozen first. That rests on the writer's instructions and log.

### LLMs as writer and reviewer

The first draft of this design asked a person to write the holdout and a person to review the development labels. The project's owner chose to use LLMs for both, before the model arm had run on anything.

- **Holdout writer:** OpenAI's Codex CLI, because the model being tested is a Claude model. A Claude agent starts the runs and passes on errors from the check, but writes no task. The session that develops the method gets only the hash and counts.
- **Label reviewers:** Codex and a separate Claude agent, each working alone from the blind sheet.

The holdout was finished on January 1, 2027, before the model arm had run on anything:

- **Hash:** `ab4b7f129c3ccae5dd139a3adbfde20437bb08d5309dde8859505b9d96f30e61` (20 tasks, 160 submissions)
- **Writer:** Codex CLI 0.170.0 at high effort. The configured model was `gpt-6.2-sol`; the logs don't name it.
- **Label check:** a fresh Codex session judged all 160 submissions without labels. It agreed on 156 and found 4 unclear, because of 2 ambiguous specs. Codex reworded 8 specs in all, the 2 ambiguous ones and others whose input limits weren't stated. No label changed. The blind check was not repeated after the rewording.
- **Order of work:** in 2 tasks a hidden test changed after freezing, and all 8 submissions were rewritten, as the rules require.
- **Possible cue:** correct submissions are longer on average (20.7 lines against 17.3).

This is weaker than using people, and every report of the result has to say so:

- The bugs are what an LLM thinks people get wrong, not mistakes people made. Another LLM may find them easier to spot than real ones, which would favor the model arm.
- The holdout is private, but its writer may have drawn on the same public code that the tested model was trained on.
- Two LLMs agreeing on a label is not a person confirming it.

The holdout stays out of this repo and out of any AI session used for development until scoring.

## Input rules, identical for all extended arms

- Budget: 5 inputs per submission. Duplicates and invalid inputs use up budget and are not replaced. Only the first 5 proposals count.
- Each task has an `accepts` validator that encodes the spec's preconditions and a size limit. Without it, an input such as `fib(-1)` would reject correct code. It also excludes inputs where the spec is ambiguous, such as characters whose lowercase form is longer than the original in `is_palindrome`.
- An input also counts as invalid if the reference solution fails or takes over 0.1 s on it.
- A submission that exceeds 1 s on a valid input is rejected. Timeouts are counted separately as well.
- Model calls are retried up to 3 times on transport errors. After that, or if the output can't be parsed, the submission gets no extra inputs and stays in the results.
- Logged per submission: raw response, valid, invalid and duplicate inputs, timeouts, latency, tokens and cost.

## Repeats

- **Random arm:** averaged over 200 seeds, so one lucky or unlucky draw can't decide the result.
- **Edge-case arm:** one fixed set per task, so nothing to repeat.
- **Model arm:** 3 independent proposal sets per submission. Only submissions that pass the checker need calls, because the others are already rejected: up to 360 calls on the holdout (60 correct and 60 buggy, 3 times each). Counts are reported for each repeat as well as the mean.

## Choices made on development data only

One repeat per submission is run on development data. At most 3 prompt versions are tried. The one with the fewest development false passes wins, provided its false-reject rate is no more than 5 points above the checker's. The prompt, model ID and parameters are then frozen.

**Chosen: prompt `v1`, the only one tried.** On the development tasks the model arm caught all 26 bugs that the checker misses, in 65 calls without an error, and rejected no extra correct submission. No other version could do better there. This says little about the holdout: Claude wrote the development bugs, and the model is a Claude model.

The model is `claude-opus-5-5` at `medium` effort. If it refuses, no other model steps in, because that would no longer test the pinned model. The submission simply gets no extra inputs. Spending is capped in code, at $10 by default.

Calls go through the Claude Code CLI, signed in with the owner's Claude plan, because there is no API account to bill. Each call starts in an empty folder with this project's system prompt and without tools, settings, memory or earlier messages. Claude Code still adds some text of its own, so the results are for this model through Claude Code. Costs are reported at API list prices. If the plan's limit is reached, the run stops and continues later with the calls that are missing.

## Analysis

- Primary outcome: false-pass rate of `checker_random5` minus `checker_model5`.
- Secondary outcomes: false-reject rate of `checker_model5` minus `hidden_checker` and minus `checker_random5`, and false-pass rate of `checker_edge5` minus `checker_model5`.
- 95% percentile intervals from resampling whole tasks (10,000 draws, seed 0), carrying all submissions and repeats of a task together. The sample size is 20 tasks, not 160 submissions.
- If no task shows an extra false reject, the bootstrap interval collapses to [0, 0], which overstates certainty. In that case also report the exact one-sided 95% bound on the share of tasks affected: 13.9% for 0 of 20.

Simulated power with the quota (`scripts/power_sim.py`; assumes the holdout's surviving bugs are as hard for random inputs as the public ones):

| True advantage | 20 tasks: interval excludes zero | 40 tasks |
|---:|---:|---:|
| 5 points | 21% | 35% |
| 10 points | 61% | 86% |
| 15 points | 90% | 100% |
| 20 points | 100% | 100% |

With 20 tasks, an advantage under about 10 points will often come out inconclusive.

## Outcome rules

Rows are checked in this order, and the first match is the result:

| Result | Condition on the holdout |
|---|---|
| **Over the cap** | false rejects are more than 5 points above either comparator. Disclosed, with no claim of a win |
| **Inconclusive** | the interval for the primary outcome includes zero. Reported in those words, even if the point estimate looks good |
| **Stretch** | at least 15 points fewer false passes than `checker_random5`, and the upper bound on extra false rejects is at most 5 points. Then repeat on 20 new holdout tasks with nothing changed |
| **Pass** | at least 10 points fewer false passes than `checker_random5` |
| **No win** | the interval excludes zero, but the advantage is under 10 points or the model arm is worse |

The result is published whichever row it lands in. Any change after freezing goes in a dated "Deviations" section.

## Related work

None of the ingredients is new:

- [EvalPlus](https://arxiv.org/abs/2305.01210) extended HumanEval with model- and mutation-generated inputs and showed that weak tests overstate correctness.
- [TestCase-Eval](https://arxiv.org/abs/2506.12278) measures whether models can write an input that breaks a specific wrong solution, and reports about 40% for strong models.
- [TCGBench](https://arxiv.org/abs/2506.06821) finds that most models struggle to write targeted tests that expose bugs in human code.

This experiment is a small, controlled comparison: the same submissions and budget, a hand-written random generator as the baseline, and false rejects reported next to false passes.

## Deliverables

- One command that replays the results from recorded model outputs, and a separate one for a live rerun.
- Frozen labels, paired verdicts, and a script that rebuilds every table and interval.
- A two-page note: the tradeoff, three concrete failures, limits and the next experiment.
- A peer reproduces the main table from a clean checkout.

## Done before freezing

1. Done: the holdout is written and its hash is recorded above.
2. Done: the model arm ran once on the development tasks, and prompt `v1` is chosen.
3. Done: the two blind label reviews are scored, and every disagreement has a [written ruling](results/label_review/README.md).

## Deviations

- **January 1, 2027, before any scoring:** the run stopped after 341 of 360 calls at the $10 cap, which counts API list prices. No money was being spent, because the calls used the owner's Claude plan. The cap was raised to $12 for the 19 missing calls, all in the third repeat. Nothing else changed, and no verdict had been computed.
