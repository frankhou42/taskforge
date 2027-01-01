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
| `checker_edge5` | 23/60 (38.3%) |  | 1/40 (2.5%) |  |
| `checker_model5` | 0/60 (0.0%) | 0 | 1/40 (2.5%) | 1 |

| Paired difference, in points | Estimate | 95% interval |
|---|---:|---:|
| False passes avoided by the model arm vs. `checker_random5` | +29.1 | +18.1 to +39.0 |
| False passes avoided by the model arm vs. `checker_edge5` (secondary) | +38.3 | +25.5 to +49.1 |
| Extra false rejects vs. `hidden_checker` | +0.0 | +0.0 to +0.0 |
| Extra false rejects vs. `checker_random5` | +0.0 | +0.0 to +0.0 |

Intervals resample whole tasks (10,000 draws, seed 0).

None of 20 tasks showed an extra false reject vs. `hidden_checker`, so that interval overstates certainty. The exact one-sided 95% bound on the share of tasks affected is 13.9%.

None of 20 tasks showed an extra false reject vs. `checker_random5`, so that interval overstates certainty. The exact one-sided 95% bound on the share of tasks affected is 13.9%.

## Bugs caught, by kind of mistake

| Kind | `hidden_checker` | `checker_random5` | `checker_edge5` | `checker_model5` |
|---|---:|---:|---:|---:|
| **boundary**: empty, zero, first/last or exactly-at-the-limit values | 9/12 | 10.5/12 | 10/12 | 12/12 |
| **ordering**: sorting, ties, first occurrence | 5/5 | 5/5 | 5/5 | 5/5 |
| **partial**: handles only some of the inputs the spec allows | 8/22 | 13.9/22 | 8/22 | 22/22 |
| **numeric**: floats, overflow, numbers compared as text, wrong number type | 3/9 | 3/9 | 4/9 | 9/9 |
| **mutation**: right answer, but changes the caller's input | 2/2 | 2/2 | 2/2 | 2/2 |
| **algorithm**: the method itself is wrong | 7/10 | 8.2/10 | 8/10 | 10/10 |

Families are small, so read these as a list of cases, not as rates.

## Bugs that extra inputs still miss

Accepted by an extended arm in at least half of its draws. The witness is an input that does expose the bug.

- `second_largest/falsy_zero` (boundary): `and top[1]` treats a second-largest of 0 as missing. Witness `([1, 0],)`. `checker_random5` accepts it 64%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `merge_intervals/no_max` (algorithm): Overwrites the end instead of taking max; an interval contained in the previous one shrinks it. Witness `([[1, 10], [2, 3]],)`. `checker_random5` accepts it 38%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `fib/binet_float` (numeric): Closed form in floating point: exact up to n = 70, wrong from 71. Witness `(71,)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 0%, `checker_model5` accepts it 0%.
- `is_palindrome/ascii_regex` (partial): The common regex answer drops non-ASCII letters, which str.isalnum keeps. Witness `('éa',)`. `checker_random5` accepts it 66%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `word_freq/word_class` (partial): \w also matches digits and underscores. Witness `('route 66',)`. `checker_random5` accepts it 0%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `normalize_path/dotdot_prefix` (partial): Treats any name starting with '..' (e.g. '...') as parent. Witness `('/a/...',)`. `checker_random5` accepts it 16%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `normalize_path/normpath` (partial): POSIX lets an implementation keep a leading '//', and posixpath.normpath does: '//a' stays '//a'. Witness `('//a',)`. `checker_random5` accepts it 6%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `roman_to_int/missing_CD` (partial): Expansion table forgets CD (400). Witness `('CD',)`. `checker_random5` accepts it 59%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `shortest_path/start_wall_unchecked` (boundary): Never checks whether the start cell is a wall. Witness `([[1, 0], [0, 0]],)`. `checker_random5` accepts it 50%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `shortest_path/dfs_first_path` (algorithm): DFS returns the length of the first path it finds, not the shortest. Witness `([[0, 0, 0], [0, 0, 0], [0, 0, 1], [0, 0, 0]],)`. `checker_random5` accepts it 94%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `compare_versions/first_three` (partial): Assumes major.minor.patch and ignores a fourth component. Witness `('1.0.0.1', '1')`. `checker_random5` accepts it 94%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `compare_versions/packed_number` (numeric): Packs components in base 1000; a component >= 1000 overflows. Witness `('0.1000', '1')`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `compare_versions/zero_padded` (numeric): Compares components as text padded to 4 characters, so 10000 sorts before 9999. Witness `('10000', '9999')`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `top_k/lowercases` (partial): Folds case; the spec is case-sensitive. Witness `(['A', 'a'], 2)`. `checker_random5` accepts it 7%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `top_k/string_counts` (numeric): Compares counts as text, so 2 beats 10. Witness `(['a', 'a', 'a', 'a', 'a', 'a', 'a', 'a', 'a', 'a', 'b', 'b'], 1)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `balanced/forgets_braces` (partial): Ignores curly braces. Witness `('{',)`. `checker_random5` accepts it 67%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `balanced/three_passes` (partial): Erases pairs only three times, so deep nesting fails. Witness `('(((())))',)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `balanced/angle_brackets` (partial): Also matches <>, which the spec says to ignore. Witness `('<',)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `to_base/float_division` (numeric): int(m / b) goes through a float and is wrong for large n. Witness `(999999999999999999, 10)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `to_base/float_log` (numeric): math.log(243, 3) is 4.99..., so some exact powers lose a digit. Witness `(243, 3)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `to_base/hex_shortcut` (partial): hex(-255)[2:] is 'xff'. Witness `(-255, 16)`. `checker_random5` accepts it 94%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `wrap_text/breaks_hyphens` (partial): textwrap splits words at hyphens by default. Witness `('aa-bb c', 4)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `wrap_text/spaces_only` (partial): Splits on spaces only, not newlines or tabs. Witness `('a\nb', 5)`. `checker_random5` accepts it 2%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `wrap_text/byte_length` (partial): Measures bytes, not characters. Witness `('é é', 3)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `topo_sort/dedup_adjacency` (algorithm): Adjacency is a set but in-degree counts duplicates, so a repeated edge leaves its target stuck and the DAG is reported as cyclic. Witness `(2, [(0, 1), (0, 1)])`. `checker_random5` accepts it 52%, `checker_edge5` accepts it 0%, `checker_model5` accepts it 0%.
