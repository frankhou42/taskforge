# Experiment: dev tasks

**These are development data, not evidence.** They were used to build and tune the method, so no verdict is given.

20 tasks. Counts can be fractional because they are averaged over seeds or repeats.

| Arm | Buggy accepted (false pass) | per repeat | Correct rejected (false reject) | per repeat |
|---|---:|---:|---:|---:|
| `examples_only` | 48/60 (80.0%) |  | 2/40 (5.0%) |  |
| `hidden_exact` | 29/60 (48.3%) |  | 6/40 (15.0%) |  |
| `hidden_repr` | 28/60 (46.7%) |  | 7/40 (17.5%) |  |
| `hidden_checker` | 26/60 (43.3%) |  | 1/40 (2.5%) |  |
| `checker_random5` | 17.4/60 (29.1%) |  | 1/40 (2.5%) |  |

The model arm has not been run, so there is no comparison yet.
