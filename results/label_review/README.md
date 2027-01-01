# Blind label review by two LLMs

On January 1, 2027, two LLMs labeled 24 development submissions (12 buggy and 12 correct) without seeing the labels: OpenAI's Codex CLI (`gpt-6.2-sol`, high effort) and a separate Claude agent. Each worked alone from [`sheet.md`](sheet.md), which holds only specs and code, and could run the code. **No person has reviewed the labels.** Claude also wrote them, so the Codex review is the more independent of the two.

| | Claude | Codex |
|---|---:|---:|
| Buggy labels confirmed, with an input that fails when run | 12 of 12 | 12 of 12 |
| Correct labels confirmed | 7 of 12 | 6 of 12 |
| Called buggy, label says correct | 4 | 5 |
| Called unclear | 1 | 1 |
| Cohen's kappa on decided items | 0.65 | 0.56 |

Rebuild the detail with `uv run python -m taskforge.review score results/label_review/codex.csv` (or `claude.csv`).

## Rulings

No label was changed. Claude, who wrote the labels, also wrote these rulings. No person has checked them.

| Submission (label: correct) | Objection | Ruling |
|---|---|---|
| `fib/naive_recursive` | Both: `fib(1000)` never finishes or hits the recursion limit | **Open to dispute.** The spec sets no time or size limit, so the label stays. But the task's validator allows n = 1000, and the project already counts this as its one false reject. With the other label, the checker would have 0 false rejects of 39 instead of 1 of 40 |
| `topo_sort/dfs` | Both: a chain of about 1,000 nodes hits the recursion limit | Kept. The validator allows at most 50 nodes, where it is right |
| `average/sum_len` | Both: `[1e308, 1e308]` overflows | Kept. The validator allows numbers up to 1,000 |
| `compare_versions/index_loop` | Both: a part with 4,301 digits exceeds Python's `int()` limit | Kept. The validator allows at most 100 characters |
| `is_palindrome/two_pointer` | Codex: buggy, Claude: unclear. `'Σς'` matches under full case folding | Kept. The spec says "ignoring case" without saying how, and the checker compares lowercase forms |
| `dedupe/sorted_by_index` | Codex: unclear, it fails on iterators | Kept. "Do not modify the input" and the examples mean a list |

Most objections have one cause: **the sheet didn't state the input limits that the validators enforce.** That is a fault in the sheet, not in the reviewers. The sheet now says that running out of memory, stack or digits on huge inputs isn't a bug unless the spec sets a limit. These two reviews used the older sheet.
