"""What kind of mistake each development bug is, and catch rates per kind.

Claude assigned the families by reading each bug's note, after the bugs were
written, and nobody has reviewed them. A bug that fits two families is filed
under the one its witness shows.
"""
from __future__ import annotations

from .core import Candidate, Task

DESCRIPTIONS = {
    "boundary": "empty, zero, first/last or exactly-at-the-limit values",
    "ordering": "sorting, ties, first occurrence",
    "partial": "handles only some of the inputs the spec allows",
    "numeric": "floats, overflow, numbers compared as text, wrong number type",
    "mutation": "right answer, but changes the caller's input",
    "algorithm": "the method itself is wrong",
}
_MEMBERS = {
    "boundary": """
        second_largest/zero_sentinel second_largest/index_error second_largest/falsy_zero
        merge_intervals/strict_less average/empty_crash chunk/drops_tail
        normalize_path/pop_empty shortest_path/start_wall_unchecked top_k/k_or_none
        to_base/empty_zero wrap_text/strict_less wrap_text/leading_blank
    """,
    "ordering": """
        merge_intervals/no_sort first_index/any_match dedupe/set_order
        top_k/reverse_ties top_k/first_seen_ties
    """,
    "partial": """
        is_palindrome/letters_only is_palindrome/no_filter is_palindrome/ascii_regex
        word_freq/split word_freq/word_class normalize_path/dotdot_prefix
        normalize_path/normpath parse_duration/single_digit_hours roman_to_int/additive_only
        roman_to_int/only_I_subtracts roman_to_int/missing_CD compare_versions/first_three
        compare_versions/zip_short top_k/lowercases balanced/forgets_braces
        balanced/three_passes balanced/angle_brackets to_base/hex_shortcut
        to_base/drops_sign wrap_text/breaks_hyphens wrap_text/spaces_only
        wrap_text/byte_length
    """,
    "numeric": """
        average/floor_div fib/binet_float parse_duration/float_total
        compare_versions/packed_number compare_versions/zero_padded compare_versions/string_compare
        top_k/string_counts to_base/float_division to_base/float_log
    """,
    "mutation": """
        chunk/destructive rotate/in_place
    """,
    "algorithm": """
        merge_intervals/no_max first_index/no_progress fib/off_by_one
        topo_sort/dfs_no_cycle_check topo_sort/partial_order topo_sort/dedup_adjacency
        rotate/counterclockwise shortest_path/dfs_first_path balanced/counts_only
        balanced/no_final_check
    """,
}
FAMILY = {bug: family for family, bugs in _MEMBERS.items() for bug in bugs.split()}


def family_of(task: Task, cand: Candidate) -> str | None:
    return cand.family or FAMILY.get(f"{task.id}/{cand.id}")


def render(tasks: list[Task], rows: list[dict]) -> str:
    """Markdown: bugs caught per family and arm, then the bugs still missed."""
    arms = [a for a in ("hidden_checker", "checker_random5", "checker_edge5", "checker_model5")
            if any(r["arm"] == a for r in rows)]
    accept = {(r["task"], r["candidate"], r["arm"]): r["accept"] for r in rows}
    bugs = [(t, c, family_of(t, c)) for t in tasks for c in t.candidates
            if c.label == "buggy"]
    if any(f is None for _, _, f in bugs):
        return ""
    lines = ["", "## Bugs caught, by kind of mistake", "",
             "| Kind | " + " | ".join(f"`{a}`" for a in arms) + " |",
             "|---|" + "---:|" * len(arms)]
    for fam in dict.fromkeys([*DESCRIPTIONS, *(f for _, _, f in bugs)]):
        mine = [(t.id, c.id) for t, c, f in bugs if f == fam]
        if not mine:
            continue
        cells = []
        for a in arms:
            caught = sum(1 - accept[t, c, a] for t, c in mine)
            cells.append(f"{caught:.1f}".removesuffix(".0") + f"/{len(mine)}")
        about = f": {DESCRIPTIONS[fam]}" if fam in DESCRIPTIONS else ""
        lines.append(f"| **{fam}**{about} | " + " | ".join(cells) + " |")
    lines += ["", "Families are small, so read these as a list of cases, not as rates.", "",
              "## Bugs that extra inputs still miss", "",
              "Accepted by an extended arm in at least half of its draws. The witness is an "
              "input that does expose the bug.", ""]
    extended = arms[1:]
    missed = [(max(accept[t.id, c.id, a] for a in extended), t, c, f) for t, c, f in bugs]
    for worst, t, c, f in sorted(missed, key=lambda m: -m[0]):
        if worst >= 0.5:
            rates = ", ".join(f"`{a}` accepts it {accept[t.id, c.id, a]:.0%}" for a in extended)
            lines.append(f"- `{t.id}/{c.id}` ({f}): {c.note} Witness `{c.witness!r}`. {rates}.")
    return "\n".join(lines) + "\n"
