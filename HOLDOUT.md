# Writing the private holdout

Thank you for helping. This page is all you need to read.

> This page was written for a person. For the current holdout an LLM does the writing, and every rule below applies except the one against AI. See [DESIGN.md](DESIGN.md).

## What it is for

TaskForge measures how often automatic graders accept wrong code and reject right code. The next experiment asks whether test inputs suggested by an AI model catch more bugs than random ones. That is only a fair test on tasks that neither the project's author nor an AI model has seen. You write those tasks.

A finished set has **20 small Python tasks**, each with 3 correct and 5 buggy submissions. Try **2 tasks first** and run the check on them. You'll see how long a task takes before you commit to the rest.

## Rules

- **Write everything yourself.** No AI-written or AI-edited specs, tests or submissions.
- **Keep it private.** Don't show the tasks to the author, put them in a public repo or paste them into an AI tool.
- **Don't pick bugs by what would catch them.** Never try random inputs or a model on a bug to decide whether to keep it. The label check below does run random inputs, but it won't tell you which bugs they caught.
- **Leave no hints in submission code.** No comments or names that point at the bug, because the model reads the code. Put explanations in the `note` field, which it never sees.
- **Avoid repeats.** Skip anything close to the tasks in `src/taskforge/tasks/`, the template's `clamp`, or another of your own tasks.

## Order of work, for each task

1. Write the spec, a reference solution, `check` (is this answer valid?), `accepts` (is this input legal?) and `gen` (a random legal input).
2. Write the visible examples and hidden tests. **Then freeze them.** Don't change them after you start on submissions.
3. Write 3 correct submissions that differ from each other.
4. Write 5 buggy ones with mistakes a person might really make: edge cases, ordering or ties, partial solutions, or invalid input where the spec says what to do with it. Give each a `witness`, an input where it goes wrong, and if you like a `family`, one word for the kind of mistake (`boundary`, `ordering`, `partial`, `numeric`, `mutation`, `algorithm`).
5. Exactly 3 of the 5 must slip past your hidden tests, and 2 must be caught. If the split is off, write different bugs. Don't edit the tests.
6. Read every label against the spec once more.

If a hidden test turns out to be wrong, fix it, discard that task's submissions and write new ones.

Use [`examples/holdout_template.py`](examples/holdout_template.py) as the pattern. Put your files in a folder **outside this repo**. Each file ends with a `TASKS` list.

## Check your work

You need [uv](https://docs.astral.sh/uv/) and a copy of this repo. From the repo folder:

```sh
uv run python -m taskforge.manifest /path/to/holdout --tasks 2 --verbose
```

Change `--tasks` to the number you have written. `--verbose` shows details meant only for you. When everything passes, it prints a `sha256` line.

## What to send

1. **When all 20 pass, send only the `sha256` line.** It proves later that the files didn't change. The author records it before any scoring.
2. **Keep the files unchanged.** Even an edited comment changes the hash.
3. **Send the files only when the author says scoring is starting.**
