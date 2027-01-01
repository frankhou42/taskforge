# Experiment: holdout tasks

20 tasks. Counts can be fractional because they are averaged over seeds or repeats.

| Arm | Buggy accepted (false pass) | per repeat | Correct rejected (false reject) | per repeat |
|---|---:|---:|---:|---:|
| `examples_only` | 80/100 (80.0%) |  | 0/60 (0.0%) |  |
| `hidden_exact` | 61/100 (61.0%) |  | 0/60 (0.0%) |  |
| `hidden_repr` | 61/100 (61.0%) |  | 0/60 (0.0%) |  |
| `hidden_checker` | 60/100 (60.0%) |  | 0/60 (0.0%) |  |
| `checker_random5` | 39.6/100 (39.6%) |  | 0/60 (0.0%) |  |
| `checker_edge5` | 54/100 (54.0%) |  | 0/60 (0.0%) |  |
| `checker_model5` | 0.3/100 (0.3%) | 0, 1, 0 | 0/60 (0.0%) | 0, 0, 0 |

| Paired difference, in points | Estimate | 95% interval |
|---|---:|---:|
| False passes avoided by the model arm vs. `checker_random5` | +39.3 | +33.5 to +44.8 |
| False passes avoided by the model arm vs. `checker_edge5` (secondary) | +53.7 | +48.7 to +58.0 |
| Extra false rejects vs. `hidden_checker` | +0.0 | +0.0 to +0.0 |
| Extra false rejects vs. `checker_random5` | +0.0 | +0.0 to +0.0 |

Intervals resample whole tasks (10,000 draws, seed 0).

None of 20 tasks showed an extra false reject vs. `hidden_checker`, so that interval overstates certainty. The exact one-sided 95% bound on the share of tasks affected is 13.9%.

None of 20 tasks showed an extra false reject vs. `checker_random5`, so that interval overstates certainty. The exact one-sided 95% bound on the share of tasks affected is 13.9%.

## Outcome

**Stretch target met.** It still needs repeating on 20 new holdout tasks.

## Bugs caught, by kind of mistake

| Kind | `hidden_checker` | `checker_random5` | `checker_edge5` | `checker_model5` |
|---|---:|---:|---:|---:|
| **boundary**: empty, zero, first/last or exactly-at-the-limit values | 7/21 | 10.7/21 | 10/21 | 20.7/21 |
| **ordering**: sorting, ties, first occurrence | 7/14 | 10.5/14 | 7/14 | 14/14 |
| **partial**: handles only some of the inputs the spec allows | 9/17 | 10.9/17 | 9/17 | 17/17 |
| **numeric**: floats, overflow, numbers compared as text, wrong number type | 2/18 | 4.8/18 | 3/18 | 18/18 |
| **mutation**: right answer, but changes the caller's input | 5/6 | 6/6 | 5/6 | 6/6 |
| **algorithm**: the method itself is wrong | 10/24 | 17.4/24 | 12/24 | 24/24 |

Families are small, so read these as a list of cases, not as rates.

## Bugs that extra inputs still miss

Accepted by an extended arm in at least half of its draws. The witness is an input that does expose the bug.

- `odd_patch_area/strip_coordinates` (numeric): Float conversion can merge distinct integer coordinates. Witness `([(36028797018963968, 0, 36028797018963969, 3)],)`. `checker_random5` accepts it 44%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `odd_patch_area/ordered_scan` (mutation): Sorts the caller's rectangles in place. Witness `([(4, 0, 5, 1), (0, 0, 1, 1)],)`. `checker_random5` accepts it 0%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `odd_patch_area/corner_order` (algorithm): The multi-rectangle case orders corners as pairs, which drops negative-slope corner pairs. Witness `([(0, 2, 3, 0), (5, 0, 6, 1)],)`. `checker_random5` accepts it 0%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `stencil_anchors/column_blocks` (ordering): Column blocks can put a lower row before a higher row in the next block. Witness `(['000000000', '000000000'], ['0'])`. `checker_random5` accepts it 72%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `stencil_anchors/window_cache` (algorithm): Caches by the outside rows, so different interior rows share results. Witness `(['0', '0', '0', '1', '0'], ['0', '0', '0'])`. `checker_random5` accepts it 96%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `stencil_anchors/word_rows` (numeric): The signed-word mask discards column 31 of a full-width board. Witness `(['00000000000000000000000000000001'], ['1'])`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `ray_beacons/primary_coordinate` (ordering): Minimizing signed horizontal displacement favors farther westward beacons. Witness `((0, 0), [(-1, 1), (-4, 4)])`. `checker_random5` accepts it 0%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `ray_beacons/distance_key` (numeric): Rounded Euclidean distances can tie for two distinct beacons on one ray. Witness `((0, 0), [(72057594037927937, 0), (72057594037927936, 0)])`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `ray_beacons/range_initialization` (boundary): The initial distance accounts for endpoint coordinates but can be smaller than their difference. Witness `((-1152921504606846976, 0), [(1152921504606846976, 0)])`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `settle_slabs/relax_rows` (algorithm): Rescanning runs merges previously separate slabs when they touch sideways. Witness `(['.X.', 'X..', '#..', '...'],)`. `checker_random5` accepts it 8%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `settle_slabs/column_words` (boundary): The obstacle mask drops the last row of a height-32 board. Witness `(['X', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', '.', 'X'],)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `settle_slabs/linear_positions` (ordering): Uses height as the row stride, which can process a higher slab before a lower one. Witness `(['....X', 'XXXXX', '.....'],)`. `checker_random5` accepts it 83%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `mask_switches/bom_prefix` (boundary): Strips a leading byte-order mark even though it is a literal character. Witness `('\ufeffstart',)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `mask_switches/end_terminator` (partial): Accepts the end of the string in place of a directive's final semicolon. Witness `('done ^hide',)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `mask_switches/unicode_breaks` (boundary): Also preserves Unicode line and paragraph separators when masking. Witness `('^hide;\u2028',)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `unpack_fields/bounded_counter` (numeric): Stores the decimal length in a wrapping 16-bit counter. Witness `('65536|',)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `unpack_fields/strip_terminator` (boundary): Treats final line endings as transport framing and discards them. Witness `('1|\n',)`. `checker_random5` accepts it 73%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `unpack_fields/terminal_empties` (partial): Drops trailing empty fields as if they were padding. Witness `('1|a0|',)`. `checker_random5` accepts it 86%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `fold_edits/escaped_payloads` (partial): Expands escape-like text in values that must be copied literally. Witness `(['m=\\n'],)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `fold_edits/identifier_key` (algorithm): Treats underscores as stylistic and conflates otherwise distinct names. Witness `(['a_b=X', 'ab=Y'],)`. `checker_random5` accepts it 2%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `fold_edits/append_buffers` (algorithm): Deletes the base field while leaving buffered appends for the same name. Witness `(['x=A', 'x+=B', 'x!', 'x+=C'],)`. `checker_random5` accepts it 55%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `fit_cells/expression_literals` (algorithm): Interprets literal rules as regular expressions. Witness `(('=a.b',), ('acb',))`. `checker_random5` accepts it 67%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `fit_cells/nonempty_wildcard` (partial): Requires a nonempty cell for a wildcard match. Witness `(('_',), ('',))`. `checker_random5` accepts it 62%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `fit_cells/numbered_names` (numeric): Canonicalizes trailing digits as numbers, discarding significant zeros in names. Witness `(('+t01',), ('v',))`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `ink_escrow/ink_names` (boundary): Treats an empty hold name as an absent identifier. Witness `(3, [('hold', '', 2)])`. `checker_random5` accepts it 0%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `ink_escrow/ink_storage` (numeric): Applies the input amount limit to accumulated free ink. Witness `(1152921504606846976, [('adjust', None, 1)])`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `review_carousel/review_limit` (algorithm): Checks equality with the quota, although urgent-only reviews can carry the count beyond it. Witness `(1, [('submit', 'a'), ('escalate', 'a'), ('review',), ('submit', 'b'), ('escalate', 'b'), ('review',), ('submit', 'c'), ('submit', 'd'), ('escalate', 'd'), ('review',)])`. `checker_random5` accepts it 70%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `review_carousel/review_intake` (boundary): Skips submissions whose names are empty. Witness `(1, [('submit', ''), ('review',)])`. `checker_random5` accepts it 0%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `review_carousel/review_abandon` (partial): Resets the burst counter when the last regular name is cancelled. Witness `(1, [('submit', 'a'), ('escalate', 'a'), ('review',), ('submit', 'b'), ('cancel', 'b'), ('submit', 'c'), ('submit', 'd'), ('escalate', 'd'), ('review',)])`. `checker_random5` accepts it 96%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `specimen_cache/cache_payloads` (numeric): Represents payloads as floating-point numbers internally, rounding large integers. Witness `(1, [('write', 'a', 9007199254740993, 3), ('read', 'a')])`. `checker_random5` accepts it 72%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `specimen_cache/cache_calendar` (algorithm): Schedules only one expiration per tick, overwriting a previous entry with that deadline. Witness `(2, [('write', 'a', 5, 2), ('write', 'b', 8, 1), ('read', 'a')])`. `checker_random5` accepts it 33%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `specimen_cache/cache_slots` (partial): Makes room for a new key before checking whether a zero-lifetime write will store anything. Witness `(1, [('write', 'a', 3, 9), ('write', 'b', 6, 0), ('read', 'a')])`. `checker_random5` accepts it 86%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `shuttle_duel/duel_arrivals` (boundary): Marks a shuttle docked only when it reaches the dock directly. Witness `([1, 1], [(0, 2), (0, -2)])`. `checker_random5` accepts it 62%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `shuttle_duel/duel_transfers` (algorithm): Runs a conveyor on the displaced shuttle at its return position. Witness `([1, -1, 0, 0], [(0, 1), (1, 3), (0, 1)])`. `checker_random5` accepts it 47%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `shuttle_duel/duel_endgame` (boundary): Stops recording turns once both shuttles have docked. Witness `([], [(0, 1), (1, 1), (0, 0)])`. `checker_random5` accepts it 34%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `allocate_rebate/fractional_priority` (numeric): Float quota calculation can turn distinct remainders into a tie. Witness `(1, [1152921504606846976, 1152921504606846977])`. `checker_random5` accepts it 66%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `allocate_rebate/weight_priority` (ordering): Breaks ties in fractional parts by weight before considering index. Witness `(2, [1, 3])`. `checker_random5` accepts it 96%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `label_ink/print_columns` (partial): Processes at most 21 columns, even for a larger minimum width. Witness `(5, 5, 24)`. `checker_random5` accepts it 82%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `marker_weekdays/phase_advance` (algorithm): Counts a stationary phase once even when the schedule revisits it. Witness `(1, 1, 801, 1, 4800, 1)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `marker_weekdays/calendar_recurrence` (numeric): Uses a 28-year calendar repetition for whole-year strides across Gregorian century exceptions. Witness `(2080, 1, 2110, 1, 12, 1)`. `checker_random5` accepts it 82%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `nearest_tick/tick_tiebreak` (ordering): Uses the tick count in a tie between representations of the same mark. Witness `(1, 2, [4, 2])`. `checker_random5` accepts it 4%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `nearest_tick/point_tiebreak` (numeric): Compares equally distant marks as floats, which can collapse distinct marks. Witness `(13835058055282163717, 12, [2, 3])`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `nearest_tick/rounded_marks` (boundary): At an exact half tick, rounds to an even tick instead of the smaller mark. Witness `(3, 2, [1])`. `checker_random5` accepts it 99%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `prune_echoes/echo_keys` (numeric): Floating-point ancestry keys can collapse distinct integer labels. Witness `([(36028797018963968, [(2, [(36028797018963969, [])])])],)`. `checker_random5` accepts it 62%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `prune_echoes/echo_roots` (ordering): Sorts roots by label even though their supplied order must be preserved. Witness `([(8, []), (1, [])],)`. `checker_random5` accepts it 4%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `prune_echoes/echo_cache` (algorithm): Memoizes by subtree alone. Identical subtrees can have different ancestors. Witness `([(1, [(2, [(1, [])])]), (3, [(2, [(1, [])])])],)`. `checker_random5` accepts it 0%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `seam_plan/seam_cash` (numeric): Compares costs as floats and can mistake a more expensive solution for a tie. Witness `([0, 36028797018963969, 0], 18014398509481984)`. `checker_random5` accepts it 98%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `seam_plan/seam_reopen` (partial): Stops at the first matching endpoint beyond the singleton, skipping later valid ends. Witness `([1, 3, 1, 3, 1], 5)`. `checker_random5` accepts it 0%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `seam_plan/seam_cost_table` (numeric): Uses a machine-sized initial cost, which can be less than every legal cost. Witness `([0, 1, 2, 3, 4, 5, 6, 7], 1152921504606846976)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `path_tallies/tally_precision` (numeric): Converts exact integer values to floating point when summing them. Witness `([{'x': 36028797018963969}, {'x': -36028797018963968}], 2)`. `checker_random5` accepts it 54%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `path_tallies/tally_dotted` (ordering): Sorts joined path strings, which do not have the same ordering as tuples of raw keys. Witness `([{'a!': 3, 'a': {'k': 4}}], 1)`. `checker_random5` accepts it 88%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `offset_agreement/offset_magnitude` (numeric): Computes shift magnitudes as floats. Distinct large magnitudes can compare equal. Witness `([0], [-36028797018963969, 36028797018963968])`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `offset_agreement/offset_words` (boundary): Masks the alignment state to 32 columns, but the right list can be longer. Witness `([0, 1], [9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 0, 1])`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 33%.
- `offset_agreement/offset_cursor` (algorithm): Commits to every feasible left entry. Skipping an early entry can allow more pairs later. Witness `([10, 0, 1, 4], [0, 1, 4, 10])`. `checker_random5` accepts it 2%, `checker_edge5` accepts it 100%, `checker_model5` accepts it 0%.
- `path_tallies/tally_snapshots` (algorithm): Deduplicates identical reports even though each report position counts separately. Witness `([{'k': 2}, {'k': 2}], 2)`. `checker_random5` accepts it 100%, `checker_edge5` accepts it 0%, `checker_model5` accepts it 0%.
- `label_ink/signed_sections` (boundary): Omits the zero label when a negative-start range ends at zero. Witness `(-1, 0, 2)`. `checker_random5` accepts it 97%, `checker_edge5` accepts it 0%, `checker_model5` accepts it 0%.
- `allocate_rebate/direct_recipient` (boundary): The one-recipient fast path returns a scalar. Witness `(9, [4])`. `checker_random5` accepts it 86%, `checker_edge5` accepts it 0%, `checker_model5` accepts it 0%.
- `marker_weekdays/single_marker` (boundary): The single-visit path lets a day beyond the end of the month spill into the next month. Witness `(2023, 2, 2023, 2, 1, 31)`. `checker_random5` accepts it 80%, `checker_edge5` accepts it 0%, `checker_model5` accepts it 0%.
- `label_ink/paired_ranges` (algorithm): Assumes the negative magnitude range contains the entire positive range across zero. Witness `(-1, 3, 1)`. `checker_random5` accepts it 78%, `checker_edge5` accepts it 0%, `checker_model5` accepts it 0%.
