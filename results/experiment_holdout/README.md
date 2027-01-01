# Do model-proposed test inputs catch more bugs than random ones?

**Yes, on this test set, by a wide margin.** With five inputs from Claude Opus 5.5, graders accepted 0.3% of the buggy submissions, against 39.6% with five random inputs. No correct submission was rejected. But an LLM wrote these bugs, so this doesn't show how often the method catches bugs that people write.

A coding agent (Claude Code) ran the experiment and wrote this note. [DESIGN.md](../../DESIGN.md) was [frozen before the run](https://github.com/frankhou42/taskforge/tree/design-frozen). The full tables are in [report.md](report.md).

## Setup

- **Test set:** 20 tasks by OpenAI's Codex, each with 3 correct and 5 buggy submissions. Of the 5 buggy ones, 3 had to pass the hidden tests. The session that built the method saw only the hash until scoring. The set is now public in [`holdout/`](../../holdout).
- **Same budget for all:** the hidden tests, then up to 5 extra inputs. The task's checker decides whether an output is valid. The model only proposes inputs and never gives a verdict.
- **Model:** `claude-opus-5-5`, medium effort, through Claude Code. It sees the spec, the examples and the submission's code. 3 repeats, 360 calls, none failed.

## Result

| Grader | Buggy accepted, of 100 | Correct rejected, of 60 |
|---|---:|---:|
| Hidden tests with the checker | 60 | 0 |
| + up to 5 simple edge cases | 54 | 0 |
| + 5 random inputs, average of 200 draws | 39.6 | 0 |
| + 5 model inputs, average of 3 repeats | **0.3** (0, 1, 0) | 0 |

- **Fewer false passes than random:** 39.3 points, 95% interval 33.5 to 44.8. The interval resamples whole tasks.
- **Outcome by the rules fixed beforehand:** "Stretch", the highest. That calls for a repeat on 20 new tasks, which hasn't been done.
- **False rejects:** none in 20 tasks. That still allows for up to 13.9% of tasks being affected (one-sided 95% bound).
- **Cost:** 2.9 cents per submission at API list prices, $10.29 in all. The calls used a Claude plan, so nothing was paid per call. The median call took 10 seconds. Random inputs cost almost nothing.

**More random inputs don't close the gap.** This wasn't planned and was computed after the result: 50 random inputs still let about 24 bugs through, and 200 about 20 ([recount](../../scripts/recount_holdout.py)).

## Three failures

**1. The model missed a size limit once.** `offset_agreement/offset_words` keeps only 32 columns, so it goes wrong on lists longer than 32. In two repeats the model wrote such lists. In the third, its longest list had 20 entries. Our own prompt says "at most 20 elements per list", so the model caught this bug only by breaking that rule. The prompt was frozen, so it stayed.

**2. Some inputs were thrown away.** 19 of 1,800 were unusable. Four weren't plain literals, such as a list built with `for`. The other 15 broke a rule of the task, mostly with numbers just above its limit of 2**60. They cost budget, but no bug got through because of them.

**3. Random inputs can't reach some bugs at all.** `unpack_fields/bounded_counter` stores a length in 16 bits, so it accepts `65536|` as an empty field. The random generator writes lengths up to 17. None of 400 random inputs exposed 17 of the 60 bugs that pass the hidden tests. The model read `& 0xffff` in the code and proposed `65536|` first.

## What this doesn't show

- **The bugs may be easier than real ones.** An LLM wrote them, and many are visible in the code: a mask, a fixed size, a conversion to float. Mistakes by people may be harder to spot. This is the biggest limit.
- **The model had more to go on.** It read the code and the spec, and random inputs saw neither. The result says that reading the code helps. It doesn't say that models choose better inputs in general.
- **Random inputs depend on their generator.** Codex wrote it and was told not to aim it at the bugs. A generator with large numbers and long lists would do better.
- **The rates are partly set by design.** 60 bugs pass the hidden tests because the quota says so. Only the differences between graders mean something.
- **No person has reviewed the tasks or labels.** A second Codex session checked the labels and agreed on 156 of 160. The other 4 were unclear.
- **One deviation:** the run stopped after 341 calls at the cost cap, which was then raised, before anything was scored.

## Next

Repeat it with bugs that people wrote, such as wrong submissions from a programming course. Add a better random generator as a fourth arm, and a model arm that sees only the spec, to separate "reads the code" from "chooses good inputs".

## Check it

```sh
uv run python -m taskforge.experiment score --holdout holdout            # the tables again, from the recorded answers
PYTHONHASHSEED=0 uv run python -W ignore scripts/recount_holdout.py      # a second count with separate code
```
