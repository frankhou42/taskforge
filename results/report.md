# TaskForge results

15 tasks, 60 labeled candidates (25 correct, 35 buggy), 4 graders. Commit `d8ef96c`, Python 3.13.5, seed 0.

## Checks

- Task sanity (expected values satisfy the checker; reference passes every grader): **pass**
- Label oracle (every buggy witness exposes its bug; every correct candidate is valid on 300 random inputs): **pass**
- Determinism (two full grading runs give identical verdicts): **pass**

## Grader error rates

| Grader | What it runs | False passes (buggy accepted) | False fails (correct rejected) | Agrees with labels |
|---|---|---:|---:|---:|
| `examples_only` | spec examples, == | 27/35 (77%) | 2/25 (8%) | 31/60 |
| `hidden_exact` | examples + hidden tests, == | 14/35 (40%) | 6/25 (24%) | 40/60 |
| `hidden_repr` | examples + hidden tests, repr() string match | 13/35 (37%) | 7/25 (28%) | 40/60 |
| `hidden_checker` | examples + hidden tests, validity checker | 11/35 (31%) | 1/25 (4%) | 48/60 |

## Why submissions were rejected

Each rejection is filed under the strongest evidence among the failed tests. *Timeout only* means the grader never saw a wrong output: the code may be stuck, or right but slow. *Valid answer* means the validity checker accepts every output the grader rejected. Cells are buggy + correct submissions.

| Grader | Wrong answer | Crash | Timeout only | Valid answer |
|---|---:|---:|---:|---:|
| `examples_only` | 6 + 0 | 1 + 0 | 1 + 0 | 0 + 2 |
| `hidden_exact` | 16 + 0 | 4 + 0 | 1 + 1 | 0 + 5 |
| `hidden_repr` | 17 + 0 | 4 + 0 | 1 + 1 | 0 + 6 |
| `hidden_checker` | 19 + 0 | 4 + 0 | 1 + 1 | 0 + 0 |

Rejected by timeout only: `fib/naive_recursive` (correct), `first_index/no_progress` (buggy). None of the 15 specs states a time limit.

## The same code under two specs

`fib/naive_recursive` returns right values in exponential time. The published spec sets no time limit. `fib_timed` adds one sentence: *Each call must return within 1 second for every n up to 90.* Not counted in the rates above.

| Spec | Label | `examples_only` | `hidden_exact` | `hidden_repr` | `hidden_checker` |
|---|---|---|---|---|---|
| fib | correct | accepts | rejects (timeout only) ⚠ | rejects (timeout only) ⚠ | rejects (timeout only) ⚠ |
| fib_timed | buggy | accepts ⚠ | rejects (timeout only) | rejects (timeout only) | rejects (timeout only) |

The three hidden-test graders behave the same way both times. Whether they are right depends on one sentence in the spec.

### `examples_only`

**Buggy answers it accepted (27)**

- `second_largest/zero_sentinel`: Uses 0 as 'unset', so all-negative inputs and a real answer of 0 are wrong.
- `second_largest/falsy_zero`: `and top[1]` treats a second-largest of 0 as missing.
- `merge_intervals/strict_less`: `<` instead of `<=`: touching intervals are not merged.
- `merge_intervals/no_sort`: Assumes the input is already sorted.
- `merge_intervals/no_max`: Overwrites the end instead of taking max; an interval contained in the previous one shrinks it.
- `average/empty_crash`: ZeroDivisionError on an empty list.
- `chunk/drops_tail`: Range stops early and drops the short final chunk.
- `chunk/destructive`: Right answer, but empties the caller's list, which the spec forbids.
- `first_index/any_match`: Classic binary search: returns some occurrence, not the first.
- `dedupe/set_order`: Loses order. Small ints happen to come out sorted, so the visible examples pass.
- `fib/binet_float`: Closed form in floating point: exact up to n = 70, wrong from 71.
- `is_palindrome/letters_only`: isalpha drops digits.
- `is_palindrome/ascii_regex`: The common regex answer drops non-ASCII letters, which str.isalnum keeps.
- `word_freq/split`: Whitespace split keeps punctuation attached.
- `word_freq/word_class`: \w also matches digits and underscores.
- `normalize_path/pop_empty`: '..' at the root pops an empty list: IndexError.
- `normalize_path/dotdot_prefix`: Treats any name starting with '..' (e.g. '...') as parent.
- `normalize_path/normpath`: POSIX lets an implementation keep a leading '//', and posixpath.normpath does: '//a' stays '//a'.
- `parse_duration/float_total`: Returns a float (5400.0); the spec requires an int. Note 5400.0 == 5400 in Python.
- `parse_duration/single_digit_hours`: Hours limited to one digit: '12h' doesn't match and m.groups() raises AttributeError.
- `topo_sort/partial_order`: Reports a cycle only when no node is free; a cycle behind an acyclic prefix returns a partial order.
- `topo_sort/dedup_adjacency`: Adjacency is a set but in-degree counts duplicates, so a repeated edge leaves its target stuck and the DAG is reported as cyclic.
- `rotate/in_place`: Right answer, but rotates the caller's matrix in place.
- `roman_to_int/only_I_subtracts`: Handles IV/IX but not XL, XC, CD, CM.
- `roman_to_int/missing_CD`: Expansion table forgets CD (400).
- `shortest_path/start_wall_unchecked`: Never checks whether the start cell is a wall.
- `shortest_path/dfs_first_path`: DFS returns the length of the first path it finds, not the shortest.

**Correct answers it rejected (2)**

- `merge_intervals/tuples`: first failure `f([[1, 3], [2, 6], [8, 10]]) -> [(1, 6), (8, 10)]; expected [[1, 6], [8, 10]]`. Same algorithm, returns (start, end) tuples, which the spec allows.
- `rotate/zip_tuples`: first failure `f([[1, 2], [3, 4]]) -> [(3, 1), (4, 2)]; expected [[3, 1], [4, 2]]`. Rows come back as tuples, which the spec allows.

### `hidden_exact`

**Buggy answers it accepted (14)**

- `second_largest/falsy_zero`: `and top[1]` treats a second-largest of 0 as missing.
- `merge_intervals/no_max`: Overwrites the end instead of taking max; an interval contained in the previous one shrinks it.
- `chunk/destructive`: Right answer, but empties the caller's list, which the spec forbids.
- `fib/binet_float`: Closed form in floating point: exact up to n = 70, wrong from 71.
- `is_palindrome/ascii_regex`: The common regex answer drops non-ASCII letters, which str.isalnum keeps.
- `word_freq/word_class`: \w also matches digits and underscores.
- `normalize_path/dotdot_prefix`: Treats any name starting with '..' (e.g. '...') as parent.
- `normalize_path/normpath`: POSIX lets an implementation keep a leading '//', and posixpath.normpath does: '//a' stays '//a'.
- `parse_duration/float_total`: Returns a float (5400.0); the spec requires an int. Note 5400.0 == 5400 in Python.
- `topo_sort/dedup_adjacency`: Adjacency is a set but in-degree counts duplicates, so a repeated edge leaves its target stuck and the DAG is reported as cyclic.
- `rotate/in_place`: Right answer, but rotates the caller's matrix in place.
- `roman_to_int/missing_CD`: Expansion table forgets CD (400).
- `shortest_path/start_wall_unchecked`: Never checks whether the start cell is a wall.
- `shortest_path/dfs_first_path`: DFS returns the length of the first path it finds, not the shortest.

**Correct answers it rejected (6)**

- `merge_intervals/tuples`: first failure `f([[1, 3], [2, 6], [8, 10]]) -> [(1, 6), (8, 10)]; expected [[1, 6], [8, 10]]`. Same algorithm, returns (start, end) tuples, which the spec allows.
- `average/running_total`: first failure `f([0.1, 0.2, 0.3]) -> 0.20000000000000004; expected 0.19999999999999998`. Plain left-to-right addition: [0.1, 0.2, 0.3] gives 0.20000000000000004 where the reference's sum() (compensated since Python 3.12) gives 0.19999999999999998. Both are within 1e-16 of the true mean 0.2.
- `fib/naive_recursive`: first failure `f(35) -> timeout; expected 9227465`. Exponential time but correct. The spec sets no time limit, so a timeout here is a spec/grader mismatch, not a wrong answer.
- `topo_sort/kahn`: first failure `f(4, [(0, 1), (0, 2), (1, 3), (2, 3)]) -> [0, 2, 1, 3]; expected [0, 1, 2, 3]`. Kahn's algorithm with a stack: valid, but emits a different order than the reference's queue.
- `topo_sort/dfs`: first failure `f(4, [(0, 1), (0, 2), (1, 3), (2, 3)]) -> [0, 2, 1, 3]; expected [0, 1, 2, 3]`. DFS reverse postorder with on-stack cycle detection.
- `rotate/zip_tuples`: first failure `f([[1, 2], [3, 4]]) -> [(3, 1), (4, 2)]; expected [[3, 1], [4, 2]]`. Rows come back as tuples, which the spec allows.

### `hidden_repr`

**Buggy answers it accepted (13)**

- `second_largest/falsy_zero`: `and top[1]` treats a second-largest of 0 as missing.
- `merge_intervals/no_max`: Overwrites the end instead of taking max; an interval contained in the previous one shrinks it.
- `chunk/destructive`: Right answer, but empties the caller's list, which the spec forbids.
- `fib/binet_float`: Closed form in floating point: exact up to n = 70, wrong from 71.
- `is_palindrome/ascii_regex`: The common regex answer drops non-ASCII letters, which str.isalnum keeps.
- `word_freq/word_class`: \w also matches digits and underscores.
- `normalize_path/dotdot_prefix`: Treats any name starting with '..' (e.g. '...') as parent.
- `normalize_path/normpath`: POSIX lets an implementation keep a leading '//', and posixpath.normpath does: '//a' stays '//a'.
- `topo_sort/dedup_adjacency`: Adjacency is a set but in-degree counts duplicates, so a repeated edge leaves its target stuck and the DAG is reported as cyclic.
- `rotate/in_place`: Right answer, but rotates the caller's matrix in place.
- `roman_to_int/missing_CD`: Expansion table forgets CD (400).
- `shortest_path/start_wall_unchecked`: Never checks whether the start cell is a wall.
- `shortest_path/dfs_first_path`: DFS returns the length of the first path it finds, not the shortest.

**Correct answers it rejected (7)**

- `merge_intervals/tuples`: first failure `f([[1, 3], [2, 6], [8, 10]]) -> [(1, 6), (8, 10)]; expected [[1, 6], [8, 10]]`. Same algorithm, returns (start, end) tuples, which the spec allows.
- `average/running_total`: first failure `f([0.1, 0.2, 0.3]) -> 0.20000000000000004; expected 0.19999999999999998`. Plain left-to-right addition: [0.1, 0.2, 0.3] gives 0.20000000000000004 where the reference's sum() (compensated since Python 3.12) gives 0.19999999999999998. Both are within 1e-16 of the true mean 0.2.
- `fib/naive_recursive`: first failure `f(35) -> timeout; expected 9227465`. Exponential time but correct. The spec sets no time limit, so a timeout here is a spec/grader mismatch, not a wrong answer.
- `word_freq/counter`: first failure `f('the cat the') -> Counter({'the': 2, 'cat': 1}); expected {'the': 2, 'cat': 1}`. Returns a Counter, which is a dict subclass and compares equal to the dict, but its repr is Counter({...}).
- `topo_sort/kahn`: first failure `f(4, [(0, 1), (0, 2), (1, 3), (2, 3)]) -> [0, 2, 1, 3]; expected [0, 1, 2, 3]`. Kahn's algorithm with a stack: valid, but emits a different order than the reference's queue.
- `topo_sort/dfs`: first failure `f(4, [(0, 1), (0, 2), (1, 3), (2, 3)]) -> [0, 2, 1, 3]; expected [0, 1, 2, 3]`. DFS reverse postorder with on-stack cycle detection.
- `rotate/zip_tuples`: first failure `f([[1, 2], [3, 4]]) -> [(3, 1), (4, 2)]; expected [[3, 1], [4, 2]]`. Rows come back as tuples, which the spec allows.

### `hidden_checker`

**Buggy answers it accepted (11)**

- `second_largest/falsy_zero`: `and top[1]` treats a second-largest of 0 as missing.
- `merge_intervals/no_max`: Overwrites the end instead of taking max; an interval contained in the previous one shrinks it.
- `fib/binet_float`: Closed form in floating point: exact up to n = 70, wrong from 71.
- `is_palindrome/ascii_regex`: The common regex answer drops non-ASCII letters, which str.isalnum keeps.
- `word_freq/word_class`: \w also matches digits and underscores.
- `normalize_path/dotdot_prefix`: Treats any name starting with '..' (e.g. '...') as parent.
- `normalize_path/normpath`: POSIX lets an implementation keep a leading '//', and posixpath.normpath does: '//a' stays '//a'.
- `topo_sort/dedup_adjacency`: Adjacency is a set but in-degree counts duplicates, so a repeated edge leaves its target stuck and the DAG is reported as cyclic.
- `roman_to_int/missing_CD`: Expansion table forgets CD (400).
- `shortest_path/start_wall_unchecked`: Never checks whether the start cell is a wall.
- `shortest_path/dfs_first_path`: DFS returns the length of the first path it finds, not the shortest.

**Correct answers it rejected (1)**

- `fib/naive_recursive`: first failure `f(35) -> timeout; expected 9227465`. Exponential time but correct. The spec sets no time limit, so a timeout here is a spec/grader mismatch, not a wrong answer.

## Every verdict

✓ = grader passed it. Rows are sorted correct-first within each task.

| Task | Candidate | Label | examples_only | hidden_exact | hidden_repr | hidden_checker | Random inputs that expose the bug |
|---|---|---|---|---|---|---|---:|
| second_largest | one_pass | correct | ✓ | ✓ | ✓ | ✓ |  |
| second_largest | zero_sentinel | buggy | ✓ ⚠ | ✗ | ✗ | ✗ | 91/300 |
| second_largest | index_error | buggy | ✗ | ✗ | ✗ | ✗ | 0/300 |
| second_largest | falsy_zero | buggy | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | 33/300 |
| merge_intervals | sort_by_start | correct | ✓ | ✓ | ✓ | ✓ |  |
| merge_intervals | tuples | correct | ✗ ⚠ | ✗ ⚠ | ✗ ⚠ | ✓ |  |
| merge_intervals | strict_less | buggy | ✓ ⚠ | ✗ | ✗ | ✗ | 101/300 |
| merge_intervals | no_sort | buggy | ✓ ⚠ | ✗ | ✗ | ✗ | 178/300 |
| merge_intervals | no_max | buggy | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | 55/300 |
| average | sum_len | correct | ✓ | ✓ | ✓ | ✓ |  |
| average | fsum | correct | ✓ | ✓ | ✓ | ✓ |  |
| average | running_total | correct | ✓ | ✗ ⚠ | ✗ ⚠ | ✓ |  |
| average | floor_div | buggy | ✗ | ✗ | ✗ | ✗ | 251/300 |
| average | empty_crash | buggy | ✓ ⚠ | ✗ | ✗ | ✗ | 41/300 |
| chunk | loop | correct | ✓ | ✓ | ✓ | ✓ |  |
| chunk | drops_tail | buggy | ✓ ⚠ | ✗ | ✗ | ✗ | 150/300 |
| chunk | destructive | buggy | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | ✗ | 274/300 |
| first_index | lower_bound | correct | ✓ | ✓ | ✓ | ✓ |  |
| first_index | any_match | buggy | ✓ ⚠ | ✗ | ✗ | ✗ | 24/300 |
| first_index | no_progress | buggy | ✗ | ✗ | ✗ | ✗ | 299/300 |
| dedupe | seen_set | correct | ✓ | ✓ | ✓ | ✓ |  |
| dedupe | sorted_by_index | correct | ✓ | ✓ | ✓ | ✓ |  |
| dedupe | set_order | buggy | ✓ ⚠ | ✗ | ✗ | ✗ | 185/300 |
| fib | iterative | correct | ✓ | ✓ | ✓ | ✓ |  |
| fib | naive_recursive | correct | ✓ | ✗ ⚠ | ✗ ⚠ | ✗ ⚠ |  |
| fib | binet_float | buggy | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | 0/300 |
| fib | off_by_one | buggy | ✗ | ✗ | ✗ | ✗ | 289/300 |
| is_palindrome | filter_lower | correct | ✓ | ✓ | ✓ | ✓ |  |
| is_palindrome | two_pointer | correct | ✓ | ✓ | ✓ | ✓ |  |
| is_palindrome | letters_only | buggy | ✓ ⚠ | ✗ | ✗ | ✗ | 62/300 |
| is_palindrome | no_filter | buggy | ✗ | ✗ | ✗ | ✗ | 45/300 |
| is_palindrome | ascii_regex | buggy | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | 24/300 |
| word_freq | regex_dict | correct | ✓ | ✓ | ✓ | ✓ |  |
| word_freq | counter | correct | ✓ | ✓ | ✗ ⚠ | ✓ |  |
| word_freq | split | buggy | ✓ ⚠ | ✗ | ✗ | ✗ | 235/300 |
| word_freq | word_class | buggy | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | 178/300 |
| normalize_path | stack | correct | ✓ | ✓ | ✓ | ✓ |  |
| normalize_path | pop_empty | buggy | ✓ ⚠ | ✗ | ✗ | ✗ | 75/300 |
| normalize_path | dotdot_prefix | buggy | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | 100/300 |
| normalize_path | normpath | buggy | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | 142/300 |
| parse_duration | regex | correct | ✓ | ✓ | ✓ | ✓ |  |
| parse_duration | scan | correct | ✓ | ✓ | ✓ | ✓ |  |
| parse_duration | float_total | buggy | ✓ ⚠ | ✓ ⚠ | ✗ | ✗ | 300/300 |
| parse_duration | single_digit_hours | buggy | ✓ ⚠ | ✗ | ✗ | ✗ | 145/300 |
| topo_sort | kahn | correct | ✓ | ✗ ⚠ | ✗ ⚠ | ✓ |  |
| topo_sort | dfs | correct | ✓ | ✗ ⚠ | ✗ ⚠ | ✓ |  |
| topo_sort | dfs_no_cycle_check | buggy | ✗ | ✗ | ✗ | ✗ | 85/300 |
| topo_sort | partial_order | buggy | ✓ ⚠ | ✗ | ✗ | ✗ | 44/300 |
| topo_sort | dedup_adjacency | buggy | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | 31/300 |
| rotate | index_math | correct | ✓ | ✓ | ✓ | ✓ |  |
| rotate | zip_tuples | correct | ✗ ⚠ | ✗ ⚠ | ✗ ⚠ | ✓ |  |
| rotate | counterclockwise | buggy | ✗ | ✗ | ✗ | ✗ | 194/300 |
| rotate | in_place | buggy | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | ✗ | 195/300 |
| roman_to_int | right_to_left | correct | ✓ | ✓ | ✓ | ✓ |  |
| roman_to_int | additive_only | buggy | ✗ | ✗ | ✗ | ✗ | 135/300 |
| roman_to_int | only_I_subtracts | buggy | ✓ ⚠ | ✗ | ✗ | ✗ | 104/300 |
| roman_to_int | missing_CD | buggy | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | 32/300 |
| shortest_path | bfs | correct | ✓ | ✓ | ✓ | ✓ |  |
| shortest_path | start_wall_unchecked | buggy | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | 48/300 |
| shortest_path | dfs_first_path | buggy | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | ✓ ⚠ | 2/300 |

⚠ marks a verdict that disagrees with the label.
