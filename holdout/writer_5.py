from textwrap import dedent

from taskforge.core import Candidate, Task


ECHO_REFERENCE = dedent("""
    def prune_echoes(forest):
        def visit(nodes, parent, grandparent):
            result = []
            for label, children in nodes:
                descendants = visit(children, label, parent)
                if label == grandparent:
                    result.extend(descendants)
                else:
                    result.append((label, descendants))
            return result

        return visit(forest, None, None)
""")


def accepts_echoes(forest):
    if type(forest) is not list or len(forest) > 80:
        return False
    pending = forest[:]
    seen = 0
    while pending:
        node = pending.pop()
        seen += 1
        if seen > 80 or type(node) is not tuple or len(node) != 2:
            return False
        label, children = node
        if type(label) is not int or abs(label) > 2**60:
            return False
        if type(children) is not list or seen + len(pending) + len(children) > 80:
            return False
        pending.extend(children)
    return True


def gen_echoes(r):
    forest = []
    parents = [forest]
    palette = r.sample(range(-9, 10), r.randint(1, 8))
    if r.randrange(5) == 0:
        palette.extend([2**55, 2**55 + 1])
    for _ in range(r.randint(0, 48)):
        children = []
        siblings = r.choice(parents) if r.randrange(4) else parents[-1]
        siblings.append((r.choice(palette), children))
        parents.append(children)
    return (forest,)


def check_echoes(args, out):
    forest, = args
    pending = [(forest, out, ())]
    while pending:
        originals, actual, ancestry = pending.pop()
        if type(actual) is not list:
            return False
        frontier = [(node, ancestry) for node in reversed(originals)]
        cursor = 0
        while frontier:
            (label, children), path = frontier.pop()
            child_path = (*path[-1:], label)
            if len(path) == 2 and label == path[0]:
                frontier.extend((child, child_path) for child in reversed(children))
                continue
            if cursor == len(actual):
                return False
            node = actual[cursor]
            if type(node) is not tuple or len(node) != 2:
                return False
            value, subtrees = node
            if type(value) is not int or value != label:
                return False
            pending.append((children, subtrees, child_path))
            cursor += 1
        if cursor != len(actual):
            return False
    return True


ECHO_PARTS = dict(
    id="prune_echoes",
    entry="prune_echoes",
    spec=(
        "Given forest, a plain list of rooted trees, remove each node whose integer "
        "label equals its grandparent's label in the original forest. A node is a "
        "plain tuple (label, children), where children is a plain list of nodes in "
        "sibling order. "
        "The entire forest has at most 80 nodes, and labels are plain ints with "
        "absolute value at most 2**60. Negative and zero labels work the same as "
        "positive labels, and equal labels and identical subtrees are allowed. "
        "Roots and their direct children have no grandparent and always stay. "
        "When a node is removed, replace its occurrence in the sibling list with "
        "its children in order, applying the same removals within those children. "
        "All removal decisions use the original ancestry, even when an ancestor "
        "is also removed. Keep the original root order. Return a list of trees in "
        "the same tuple, int, and list format, with [] for an empty forest. "
        "Do not modify the input."
    ),
    reference=ECHO_REFERENCE,
    check=check_echoes,
    gen=gen_echoes,
    accepts=accepts_echoes,
    forbid_mutation=True,
    visible=[
        (([(1, [(2, [(1, [(3, [])])])])],), [(1, [(2, [(3, [])])])]),
        (([(3, [(3, [])])],), [(3, [(3, [])])]),
    ],
    hidden=[
        (([],), []),
        (([(5, [])],), [(5, [])]),
        (
            ([(2, [(2, [(2, [])])]), (2, [(3, [(3, []), (2, [])])])],),
            [(2, [(2, [])]), (2, [(3, [(3, [])])])],
        ),
        (
            ([(1, [(4, [(1, [(4, [(1, [(8, [])])])])])])],),
            [(1, [(4, [(8, [])])])],
        ),
        (
            ([(7, [(9, [(3, []), (7, [(4, []), (5, [])]), (6, [])]), (8, [])])],),
            [(7, [(9, [(3, []), (4, []), (5, []), (6, [])]), (8, [])])],
        ),
        (
            ([(0, [(-2, [(0, [(-3, [])]), (-2, []), (0, [])])])],),
            [(0, [(-2, [(-3, []), (-2, [])])])],
        ),
        (
            ([(5, [(1, [(5, [(4, [])]), (4, []), (5, [(4, [])])])])],),
            [(5, [(1, [(4, []), (4, []), (4, [])])])],
        ),
    ],
)


ECHOES = Task(
    **ECHO_PARTS,
    candidates=[
        Candidate("echo_stack", "correct", dedent("""
            def prune_echoes(forest):
                result = []
                work = [(node, None, None, result) for node in reversed(forest)]
                while work:
                    (label, children), parent, grandparent, output = work.pop()
                    target = output
                    if label != grandparent:
                        target = []
                        output.append((label, target))
                    work.extend((node, label, parent, target) for node in reversed(children))
                return result
        """), "Streams retained nodes into the appropriate destination list."),
        Candidate("echo_records", "correct", dedent("""
            def prune_echoes(forest):
                records = []
                roots = []

                def index(nodes, parent, positions):
                    for label, children in nodes:
                        position = len(records)
                        child_positions = []
                        positions.append(position)
                        records.append((label, parent, child_positions))
                        index(children, position, child_positions)

                index(forest, None, roots)
                pieces = {}
                for position in reversed(range(len(records))):
                    label, parent, children = records[position]
                    grandparent = None if parent is None else records[parent][1]
                    descendants = [node for child in children for node in pieces[child]]
                    if grandparent is not None and records[grandparent][0] == label:
                        pieces[position] = descendants
                    else:
                        pieces[position] = [(label, descendants)]
                return [node for root in roots for node in pieces[root]]
        """), "Indexes original ancestry and reconstructs the forest from leaves upward."),
        Candidate("echo_routes", "correct", dedent("""
            def prune_echoes(forest):
                def survivors(node, path):
                    label, children = node
                    child_path = (*path[-1:], label)
                    if len(path) == 2 and path[0] == label:
                        for child in children:
                            yield from survivors(child, child_path)
                    else:
                        yield label, [
                            item
                            for child in children
                            for item in survivors(child, child_path)
                        ]

                return [item for root in forest for item in survivors(root, ())]
        """), "Uses a generator to emit the surviving roots of each fragment."),
        Candidate("echo_keys", "buggy", dedent("""
            def prune_echoes(forest):
                def emit(nodes, parent, ancestor):
                    output = []
                    for label, children in nodes:
                        key = float(label)
                        branch = emit(children, key, parent)
                        if key == ancestor:
                            output.extend(branch)
                        else:
                            output.append((label, branch))
                    return output

                return emit(forest, None, None)
        """), "Floating-point ancestry keys can collapse distinct integer labels.",
                  family="numeric",
                  witness=([(2**55, [(2, [(2**55 + 1, [])])])],)),
        Candidate("echo_roots", "buggy", dedent("""
            def prune_echoes(forest):
                def collect(nodes, path):
                    kept = []
                    for label, children in nodes:
                        branch = collect(children, (*path[-1:], label))
                        if len(path) == 2 and label == path[0]:
                            kept.extend(branch)
                        else:
                            kept.append((label, branch))
                    return kept

                ordered = sorted(forest, key=lambda node: node[0])
                return collect(ordered, ())
        """), "Sorts roots by label even though their supplied order must be preserved.",
                  family="ordering", witness=([(8, []), (1, [])],)),
        Candidate("echo_cache", "buggy", dedent("""
            def prune_echoes(forest):
                def pack(node):
                    label, children = node
                    return label, tuple(map(pack, children))

                memo = {}

                def expand(node, parent, grandparent):
                    if node not in memo:
                        label, children = node
                        branch = [
                            item
                            for child in children
                            for item in expand(child, label, parent)
                        ]
                        memo[node] = branch if label == grandparent else [(label, branch)]
                    return memo[node]

                return [item for root in forest for item in expand(pack(root), None, None)]
        """), "Memoizes by subtree alone. Identical subtrees can have different ancestors.",
                  family="algorithm",
                  witness=([(1, [(2, [(1, [])])]), (3, [(2, [(1, [])])])],)),
        Candidate("echo_filter", "buggy", dedent("""
            def prune_echoes(forest):
                result = []

                def retain(nodes, parent, grandparent, target):
                    for label, children in nodes:
                        if label != grandparent:
                            branch = []
                            target.append((label, branch))
                            retain(children, label, parent, branch)

                retain(forest, None, None, result)
                return result
        """), "Drops the whole subtree of a removed node instead of promoting its children.",
                  family="partial", witness=([(1, [(2, [(1, [(3, [])])])])],)),
        Candidate("echo_lineage", "buggy", dedent("""
            def prune_echoes(forest):
                def forward(nodes, parent, grandparent, output):
                    for label, children in nodes:
                        if label == grandparent:
                            forward(children, parent, grandparent, output)
                        else:
                            kept = []
                            output.append((label, kept))
                            forward(children, label, parent, kept)

                result = []
                forward(forest, None, None, result)
                return result
        """), "Computes a promoted child's ancestry after its parent has been removed.",
                  family="algorithm",
                  witness=([(1, [(4, [(1, [(4, [])])])])],)),
    ],
)


SEAM_REFERENCE = dedent("""
    def seam_plan(values, fee):
        size = len(values)
        suffixes = [None] * size + [(0, 0, ())]
        for start in range(size - 1, -1, -1):
            low = high = values[start]
            choices = []
            for end in range(start + 1, size + 1):
                value = values[end - 1]
                low = min(low, value)
                high = max(high, value)
                if value == values[start]:
                    cost, blocks, cuts = suffixes[end]
                    choices.append((fee + high - low + cost, blocks + 1, (end,) + cuts))
            suffixes[start] = min(choices)
        cost, _, cuts = suffixes[0]
        return cost, cuts
""")


def accepts_seams(values, fee):
    return (
        type(values) is list and len(values) <= 60
        and all(type(value) is int and abs(value) <= 2**60 for value in values)
        and type(fee) is int and 0 <= fee <= 2**60
    )


def gen_seams(r):
    palette = [r.randint(-15, 15) for _ in range(r.randint(1, 10))]
    if r.randrange(5) == 0:
        shift = r.choice([-1, 1]) * 2**55
        palette.extend([shift, shift + 1])
    if r.randrange(3) == 0:
        fee = r.choice([0, 1, 2, 2**55, 2**55 + 1])
    else:
        fee = r.randint(0, 24)
    return ([r.choice(palette) for _ in range(r.randint(0, 45))], fee)


def check_seams(args, out):
    values, fee = args
    if type(out) is not tuple or len(out) != 2:
        return False
    cost, ends = out
    if type(cost) is not int or type(ends) is not tuple:
        return False
    if any(type(end) is not int for end in ends):
        return False
    best = [(0, 0, ())]
    for stop in range(1, len(values) + 1):
        last = values[stop - 1]
        lower = upper = last
        options = []
        for start in range(stop - 1, -1, -1):
            first = values[start]
            lower = min(lower, first)
            upper = max(upper, first)
            if first == last:
                old_cost, count, cuts = best[start]
                options.append((old_cost + fee + upper - lower, count + 1, cuts + (stop,)))
        best.append(min(options))
    expected_cost, _, expected_ends = best[-1]
    return (cost, ends) == (expected_cost, expected_ends)


SEAM_PARTS = dict(
    id="seam_plan",
    entry="seam_plan",
    spec=(
        "Partition values into consecutive nonempty blocks. Each block must begin "
        "and end with equal values, so every singleton is allowed. Each block "
        "costs fee plus the maximum value in that block minus the minimum value "
        "in that block. Minimize the sum of the block costs. Among partitions "
        "with the same minimum cost, choose the one with the fewest blocks. If "
        "still tied, choose the lexicographically smallest tuple of exclusive "
        "block end indices in left-to-right order, using zero-based indexing "
        "(the last exclusive end is len(values)). Return (total_cost, ends) "
        "as a tuple containing a plain int and a tuple of plain ints. For an "
        "empty list, return (0, ()). The input values is a plain list of at most 60 "
        "plain ints with absolute value at most 2**60. Negative and zero values "
        "and repeated values are allowed. fee is a plain int from 0 through "
        "2**60 inclusive. Do not modify values."
    ),
    reference=SEAM_REFERENCE,
    check=check_seams,
    gen=gen_seams,
    accepts=accepts_seams,
    forbid_mutation=True,
    visible=[
        (([7, 7], 5), (5, (2,))),
        (([1, 3, 2], 4), (12, (1, 2, 3))),
    ],
    hidden=[
        (([], 3), (0, ())),
        (([9], 0), (0, (1,))),
        (([-2, 3, -2], 6), (11, (3,))),
        (([3, -3, 3], 2), (6, (1, 2, 3))),
        (([2, 6, 2], 2), (6, (3,))),
        (([1, 2, 1, 2], 2), (5, (1, 4))),
        (([0, 0, -2, 0, 0], 0), (0, (2, 3, 5))),
        (([2, 5, 2, 8, 4, 8], 4), (15, (3, 6))),
    ],
)


SEAMS = Task(
    **SEAM_PARTS,
    candidates=[
        Candidate("seam_links", "correct", dedent("""
            def seam_plan(values, fee):
                size = len(values)
                scores = [(0, 0)] * (size + 1)
                links = [size] * (size + 1)
                for start in range(size - 1, -1, -1):
                    low = high = values[start]
                    best = None
                    for index in range(start, size):
                        value = values[index]
                        low = min(low, value)
                        high = max(high, value)
                        if value == values[start]:
                            tail_cost, tail_count = scores[index + 1]
                            option = (fee + high - low + tail_cost, 1 + tail_count, index + 1)
                            if best is None or option < best:
                                best = option
                    cost, count, links[start] = best
                    scores[start] = cost, count
                cuts = []
                start = 0
                while start < size:
                    start = links[start]
                    cuts.append(start)
                return scores[0][0], tuple(cuts)
        """), "Stores one link per suffix and compares the first cut when scores tie."),
        Candidate("seam_push", "correct", dedent("""
            def seam_plan(values, fee):
                positions = {}
                for index, value in enumerate(values):
                    positions.setdefault(value, []).append(index)

                best = [(0, 0, ())] + [None] * len(values)
                for start, value in enumerate(values):
                    cost, blocks, cuts = best[start]
                    for end in positions[value]:
                        if end < start:
                            continue
                        block = values[start:end + 1]
                        option = (cost + fee + max(block) - min(block), blocks + 1, cuts + (end + 1,))
                        if best[end + 1] is None or option < best[end + 1]:
                            best[end + 1] = option
                cost, _, cuts = best[-1]
                return cost, cuts
        """), "Relaxes prefixes forward using an index of matching endpoint values."),
        Candidate("seam_layers", "correct", dedent("""
            def seam_plan(values, fee):
                size = len(values)
                if not size:
                    return 0, ()
                choices = [[] for _ in values]
                for start, first in enumerate(values):
                    low = high = first
                    for end in range(start, size):
                        low = min(low, values[end])
                        high = max(high, values[end])
                        if values[end] == first:
                            choices[start].append((end + 1, fee + high - low))

                layer = {0: (0, ())}
                best = None
                for blocks in range(1, size + 1):
                    following = {}
                    for start, (cost, cuts) in layer.items():
                        if start == size:
                            continue
                        for end, price in choices[start]:
                            option = cost + price, cuts + (end,)
                            if end not in following or option < following[end]:
                                following[end] = option
                    if size in following:
                        cost, cuts = following[size]
                        option = cost, blocks, cuts
                        if best is None or option < best:
                            best = option
                    layer = following
                return best[0], best[2]
        """), "Builds separate layers for exact block counts and compares their complete partitions."),
        Candidate("seam_cash", "buggy", dedent("""
            def seam_plan(values, fee):
                best = [(0, 0, ())] + [None] * len(values)
                for left, first in enumerate(values):
                    cost, count, cuts = best[left]
                    low = high = first
                    for right in range(left, len(values)):
                        last = values[right]
                        low = min(low, last)
                        high = max(high, last)
                        if first == last:
                            stop = right + 1
                            option = (cost + fee + high - low, count + 1, cuts + (stop,))
                            current = best[stop]
                            if current is None or (float(option[0]), *option[1:]) < (float(current[0]), *current[1:]):
                                best[stop] = option
                return best[-1][0], best[-1][2]
        """), "Compares costs as floats and can mistake a more expensive solution for a tie.",
                  family="numeric", witness=([0, 2**55 + 1, 0], 2**54)),
        Candidate("seam_reopen", "buggy", dedent("""
            def seam_plan(values, fee):
                best = [(0, 0, ())] + [None] * len(values)
                for start, first in enumerate(values):
                    total, count, cuts = best[start]
                    low = high = first
                    for index in range(start, len(values)):
                        last = values[index]
                        low = min(low, last)
                        high = max(high, last)
                        if last == first:
                            end = index + 1
                            option = (total + fee + high - low, count + 1, cuts + (end,))
                            if best[end] is None or option < best[end]:
                                best[end] = option
                            if index > start:
                                break
                return best[-1][0], best[-1][2]
        """), "Stops at the first matching endpoint beyond the singleton, skipping later valid ends.",
                  family="partial", witness=([1, 3, 1, 3, 1], 5)),
        Candidate("seam_cost_table", "buggy", dedent("""
            def seam_plan(values, fee):
                from sys import maxsize

                scores = [(0, 0, ())] + [(maxsize, 0, ())] * len(values)
                for end, last in enumerate(values, 1):
                    low = high = last
                    for start in range(end - 1, -1, -1):
                        value = values[start]
                        low = min(low, value)
                        high = max(high, value)
                        if value == last:
                            total, blocks, cuts = scores[start]
                            option = (total + fee + high - low, blocks + 1, cuts + (end,))
                            scores[end] = min(scores[end], option)
                return scores[-1][0], scores[-1][2]
        """), "Uses a machine-sized initial cost, which can be less than every legal cost.",
                  family="numeric", witness=([0, 1, 2, 3, 4, 5, 6, 7], 2**60)),
        Candidate("seam_window", "buggy", dedent("""
            def seam_plan(values, fee):
                size = len(values)
                best = [(0, 0, ())] * (size + 1)
                for start in range(size - 1, -1, -1):
                    total, count, cuts = best[start + 1]
                    winner = (total + fee, count + 1, (start + 1,) + cuts)
                    low = high = values[start]
                    for end in range(start + 2, size):
                        edge = values[end - 1]
                        low = min(low, edge)
                        high = max(high, edge)
                        if edge == values[start]:
                            total, count, cuts = best[end]
                            option = (total + fee + high - low, count + 1, (end,) + cuts)
                            winner = min(winner, option)
                    best[start] = winner
                return best[0][0], best[0][2]
        """), "The range for exclusive ends omits the end of the input.",
                  family="boundary", witness=([8, 8], 3)),
        Candidate("seam_ties", "buggy", dedent("""
            def seam_plan(values, fee):
                size = len(values)
                best = [(0, 0, ())] * (size + 1)
                for start in range(size - 1, -1, -1):
                    first = low = high = values[start]
                    winner = None
                    for index in range(start, size):
                        last = values[index]
                        low = min(low, last)
                        high = max(high, last)
                        if last == first:
                            end = index + 1
                            total, count, cuts = best[end]
                            option = (total + fee + high - low, count + 1, (end,) + cuts)
                            if winner is None or option[:2] <= winner[:2]:
                                winner = option
                    best[start] = winner
                return best[0][0], best[0][2]
        """), "Replaces a tied partition with the one whose first cut is later.",
                  family="ordering", witness=([1, 2, 1, 2], 2)),
    ],
)


TALLY_REFERENCE = dedent("""
    def path_tallies(reports, quorum):
        tallies = {}
        for report in reports:
            pending = [((), report)]
            while pending:
                prefix, mapping = pending.pop()
                for key, value in mapping.items():
                    path = prefix + (key,)
                    if type(value) is dict:
                        pending.append((path, value))
                    else:
                        count, total = tallies.get(path, (0, 0))
                        tallies[path] = count + 1, total + value
        return [(path, total) for path, (count, total) in sorted(tallies.items()) if count >= quorum]
""")


def accepts_tallies(reports, quorum):
    if type(reports) is not list or len(reports) > 12:
        return False
    if type(quorum) is not int or not 1 <= quorum <= 12:
        return False
    if any(type(report) is not dict for report in reports):
        return False
    remaining = 140
    pending = reports[:]
    while pending:
        mapping = pending.pop()
        remaining -= len(mapping)
        if remaining < 0:
            return False
        for key, value in mapping.items():
            if type(key) is not str or len(key) > 16:
                return False
            if type(value) is dict:
                pending.append(value)
            elif type(value) is not int or abs(value) > 2**60:
                return False
    return True


def gen_tallies(r):
    reports = []
    keys = ["bay", "Bay", " rack", "slot", "bin", "", "A.1", "line\t", "left", "right"]
    routes = [
        tuple(r.sample(keys, r.randint(1, 4)))
        for _ in range(r.randint(3, 12))
    ]
    for _ in range(r.randint(0, 8)):
        report = {}
        for route in r.sample(routes, r.randint(0, min(4, len(routes)))):
            mapping = report
            for key in route[:-1]:
                if type(mapping.get(key)) is not dict:
                    mapping[key] = {}
                mapping = mapping[key]
            value = r.randint(-12, 12)
            if r.randrange(12) == 0:
                value += r.choice([-1, 1]) * 2**55
            mapping[route[-1]] = {} if r.randrange(6) == 0 else value
        reports.append(report)
    return reports, r.randint(1, min(12, len(reports) + 2))


def check_tallies(args, out):
    from itertools import groupby

    reports, quorum = args
    if type(out) is not list:
        return False
    for row in out:
        if type(row) is not tuple or len(row) != 2:
            return False
        path, total = row
        if type(path) is not tuple or type(total) is not int:
            return False
        if any(type(key) is not str for key in path):
            return False

    def leaves(mapping, prefix):
        for key, value in mapping.items():
            new_path = (*prefix, key)
            if type(value) is dict:
                yield from leaves(value, new_path)
            else:
                yield new_path, value

    rows = sorted(row for report in reports for row in leaves(report, ()))
    expected = []
    for path, group in groupby(rows, key=lambda row: row[0]):
        values = [value for _, value in group]
        if len(values) >= quorum:
            expected.append((path, sum(values)))
    return out == expected


TALLY_PARTS = dict(
    id="path_tallies",
    entry="path_tallies",
    spec=(
        "reports is a plain list of at most 12 dicts. All dicts, including nested "
        "ones, must have the exact built-in dict type. Every dict key is a plain str "
        "of at most 16 characters. Use keys exactly as supplied, including case, "
        "whitespace, and empty keys. Every value is another dict or a plain int "
        "with absolute value at most 2**60, including negative values and zero. "
        "The total number of dict entries across all reports, counting entries "
        "at every depth, is at most 140. quorum is a plain int from 1 through 12. "
        "A report supplies a value for a path if following that exact tuple of "
        "keys from the report root reaches an int. Dicts, including empty ones, "
        "supply no value at their own paths. A path may be an int in one report "
        "and a dict in another. For each path supplied by at least quorum reports, "
        "return (path, sum_of_values) with the sum over all reports supplying it, "
        "even if the sum is zero. Each list position counts as a separate report, "
        "including identical reports. Return a list of 2-tuples sorted by path "
        "in Python's lexicographic tuple order. Each path is a tuple of strings "
        "and each sum is an int. Return [] when no path qualifies, including "
        "when reports is empty. Do not modify the input."
    ),
    reference=TALLY_REFERENCE,
    check=check_tallies,
    gen=gen_tallies,
    accepts=accepts_tallies,
    forbid_mutation=True,
    visible=[
        (([{"tray": {"slot": 3}}, {"tray": {"slot": -1}}, {"slot": 9}], 2), [(("tray", "slot"), 2)]),
        (([{"p": 2}, {"p": 7}], 2), [(("p",), 9)]),
    ],
    hidden=[
        (([], 1), []),
        (([{}, {"nest": {}}], 1), []),
        (([{"x": 0, "n": -2}, {"n": 2, "x": 5}, {"x": -1}], 2), [(("n",), 0), (("x",), 4)]),
        (
            ([{"box": 8}, {"box": {"pin": -3}}, {"box": {"pin": -4}}], 1),
            [(("box",), 8), (("box", "pin"), -7)],
        ),
        (
            ([{"a": {"Z": 1, " z": 2}, "A": 3, "": 4, " a": 5}], 1),
            [(("",), 4), ((" a",), 5), (("A",), 3), (("a", " z"), 2), (("a", "Z"), 1)],
        ),
        (
            ([{"u": {"id": 7}, "v": {"id": 9}}, {"v": {"id": -1}}, {"w": {"id": 4}}], 2),
            [(("v", "id"), 8)],
        ),
        (([{"open": 1}, {"open": 2}], 4), []),
        (
            ([{"a": {"b": {"c": 1}}, "z": 3}, {"a": {"b": {"c": -1}}, "z": 5}, {"a": {"b": {}}, "z": -2}], 3),
            [(("z",), 6)],
        ),
    ],
)


TALLIES = Task(
    **TALLY_PARTS,
    candidates=[
        Candidate("tally_index", "correct", dedent("""
            def path_tallies(reports, quorum):
                tables = []
                for report in reports:
                    table = {}
                    stack = [((), report)]
                    while stack:
                        route, branch = stack.pop()
                        for name, item in branch.items():
                            key = route + (name,)
                            if isinstance(item, dict):
                                stack.append((key, item))
                            else:
                                table[key] = item
                    tables.append(table)

                paths = sorted(set().union(*tables))
                rows = []
                for key in paths:
                    values = [table[key] for table in tables if key in table]
                    if len(values) >= quorum:
                        rows.append((key, sum(values)))
                return rows
        """), "Flattens each report separately and looks up each distinct path in the resulting tables."),
        Candidate("tally_columns", "correct", dedent("""
            def path_tallies(reports, quorum):
                pending = [((), reports)]
                rows = []
                while pending:
                    prefix, branches = pending.pop()
                    columns = {}
                    for branch in branches:
                        for key, value in branch.items():
                            columns.setdefault(key, []).append(value)
                    for key, values in columns.items():
                        path = (*prefix, key)
                        scores = [value for value in values if type(value) is int]
                        if len(scores) >= quorum:
                            rows.append((path, sum(scores)))
                        children = [value for value in values if type(value) is dict]
                        if children:
                            pending.append((path, children))
                return sorted(rows)
        """), "Walks the reports together and handles the available values and child dicts at each path."),
        Candidate("tally_merge", "correct", dedent("""
            def path_tallies(reports, quorum):
                from heapq import merge
                from itertools import groupby
                from operator import itemgetter

                def items(mapping, path=()):
                    for name in sorted(mapping):
                        value = mapping[name]
                        next_path = path + (name,)
                        if type(value) is int:
                            yield next_path, value
                        else:
                            yield from items(value, next_path)

                rows = []
                streams = [items(report) for report in reports]
                for path, group in groupby(merge(*streams, key=itemgetter(0)), key=itemgetter(0)):
                    count = total = 0
                    for _, value in group:
                        count += 1
                        total += value
                    if count >= quorum:
                        rows.append((path, total))
                return rows
        """), "Merges sorted leaf streams and totals each run with a common path."),
        Candidate("tally_precision", "buggy", dedent("""
            def path_tallies(reports, quorum):
                from math import fsum

                columns = {}
                pending = [((), report) for report in reports]
                while pending:
                    path, mapping = pending.pop()
                    for key, value in mapping.items():
                        route = path + (key,)
                        if type(value) is int:
                            columns.setdefault(route, []).append(value)
                        else:
                            pending.append((route, value))
                return [
                    (path, int(fsum(values)))
                    for path, values in sorted(columns.items())
                    if len(values) >= quorum
                ]
        """), "Converts exact integer values to floating point when summing them.",
                  family="numeric", witness=([{"x": 2**55 + 1}, {"x": -(2**55)}], 2)),
        Candidate("tally_dotted", "buggy", dedent("""
            def path_tallies(reports, quorum):
                totals = {}

                def visit(mapping, prefix):
                    for key, item in mapping.items():
                        route = (*prefix, key)
                        if type(item) is dict:
                            visit(item, route)
                        else:
                            count, total = totals.get(route, (0, 0))
                            totals[route] = count + 1, total + item

                for report in reports:
                    visit(report, ())
                paths = sorted(totals, key=".".join)
                return [(path, totals[path][1]) for path in paths if totals[path][0] >= quorum]
        """), "Sorts joined path strings, which do not have the same ordering as tuples of raw keys.",
                  family="ordering", witness=([{"a!": 3, "a": {"k": 4}}], 1)),
        Candidate("tally_snapshots", "buggy", dedent("""
            def path_tallies(reports, quorum):
                columns = {}
                seen = []
                for report in reports:
                    if report in seen:
                        continue
                    seen.append(report)
                    pending = [((), report)]
                    while pending:
                        prefix, mapping = pending.pop()
                        for name, item in mapping.items():
                            path = prefix + (name,)
                            if type(item) is dict:
                                pending.append((path, item))
                            else:
                                columns.setdefault(path, []).append(item)
                return [(path, sum(items)) for path, items in sorted(columns.items()) if len(items) >= quorum]
        """), "Deduplicates identical reports even though each report position counts separately.",
                  family="algorithm", witness=([{"k": 2}, {"k": 2}], 2)),
        Candidate("tally_routes", "buggy", dedent("""
            def path_tallies(reports, quorum):
                def collect(mapping, route, rows):
                    for key, value in mapping.items():
                        route.append(key)
                        if type(value) is dict:
                            collect(value, route, rows)
                        else:
                            rows.append((route, value))
                        route.pop()

                totals = {}
                for report in reports:
                    rows = []
                    collect(report, [], rows)
                    for route, value in rows:
                        path = tuple(route)
                        count, total = totals.get(path, (0, 0))
                        totals[path] = count + 1, total + value
                return [(path, total) for path, (count, total) in sorted(totals.items()) if count >= quorum]
        """), "Stores the mutable traversal route by reference. Backtracking empties the remembered paths.",
                  family="mutation", witness=([{"k": 5}], 1)),
        Candidate("tally_scopes", "buggy", dedent("""
            def path_tallies(reports, quorum):
                tallies = {}
                for report in reports:
                    pending = [((), report)]
                    while pending:
                        route, mapping = pending.pop()
                        for key, value in mapping.items():
                            path = (*route, key)
                            if type(value) is dict:
                                pending.append((path, value))
                                score = 0
                            else:
                                score = value
                            count, total = tallies.get(path, (0, 0))
                            tallies[path] = count + 1, total + score
                return [(path, total) for path, (count, total) in sorted(tallies.items()) if count >= quorum]
        """), "Treats dicts as zero-valued observations at their own paths.",
                  family="boundary", witness=([{"nest": {}}], 1)),
    ],
)


OFFSET_REFERENCE = dedent("""
    def offset_agreement(left, right):
        from bisect import bisect_left

        tails = {}
        for first in left:
            for index in reversed(range(len(right))):
                shift = right[index] - first
                bounds = tails.setdefault(shift, [])
                place = bisect_left(bounds, index)
                if place == len(bounds):
                    bounds.append(index)
                else:
                    bounds[place] = index
        if not tails:
            return 0, 0
        shift = min(tails, key=lambda delta: (-len(tails[delta]), abs(delta), delta))
        return len(tails[shift]), shift
""")


def accepts_offsets(left, right):
    return all(
        type(row) is list and len(row) <= 36
        and all(type(value) is int and abs(value) <= 2**60 for value in row)
        for row in (left, right)
    )


def gen_offsets(r):
    palette = [r.randint(-18, 18) for _ in range(r.randint(1, 14))]
    if r.randrange(6) == 0:
        origin = r.choice([-1, 1]) * 2**57
        palette += [origin, origin + 1, origin + 5]
    shift = r.randint(-10, 10)
    left = [r.choice(palette) for _ in range(r.randint(0, 32))]
    if r.randrange(2) and left:
        right = [value + shift for value in left if r.randrange(3)]
        for _ in range(r.randint(0, min(9, 36 - len(right)))):
            right.insert(r.randint(0, len(right)), r.choice(palette))
    else:
        right = [r.choice(palette) + shift for _ in range(r.randint(0, 32))]
    return left, right


def check_offsets(args, out):
    from collections import Counter

    if type(out) is not tuple or len(out) != 2 or any(type(item) is not int for item in out):
        return False
    left, right = args
    frequencies = Counter(y - x for x in left for y in right)
    best_count = best_shift = 0
    for shift in sorted(frequencies, key=lambda value: (abs(value), value)):
        if frequencies[shift] <= best_count:
            continue
        row = [0] * (len(right) + 1)
        for first in left:
            next_row = [0]
            for column, second in enumerate(right):
                score = max(row[column + 1], next_row[column])
                if second - first == shift:
                    score = max(score, row[column] + 1)
                next_row.append(score)
            row = next_row
        if row[-1] > best_count:
            best_count, best_shift = row[-1], shift
    return out == (best_count, best_shift)


OFFSET_PARTS = dict(
    id="offset_agreement",
    entry="offset_agreement",
    spec=(
        "left and right are plain lists of at most 36 plain ints each, with absolute "
        "value at most 2**60. Choose the same number of entries from each list, "
        "keeping their original order in each list. The choices need not be "
        "contiguous. Each index can be used only once. Pair the first chosen "
        "entry on the left with the first chosen entry on the right, and so on. "
        "All pairs must have the same signed shift, defined as the right value "
        "minus the left value. Maximize the number of pairs. Among shifts that "
        "achieve that maximum, prefer the one with the smallest absolute value, "
        "then the smaller signed value. Negative and zero entries and shifts "
        "are allowed. Repeated values at different indices are separate entries. "
        "Return (number_of_pairs, shift) as a tuple of two plain ints. Return "
        "(0, 0) if either list is empty. Do not modify either list."
    ),
    reference=OFFSET_REFERENCE,
    check=check_offsets,
    gen=gen_offsets,
    accepts=accepts_offsets,
    forbid_mutation=True,
    visible=[
        (([1, 3], [10, 12]), (2, 9)),
        (([3, 6], [8, 6]), (1, 0)),
    ],
    hidden=[
        (([], [6, 7]), (0, 0)),
        (([4], []), (0, 0)),
        (([5], [2]), (1, -3)),
        (([0], [4, -4]), (1, -4)),
        (([0, 4], [3, 7, 4, 8]), (2, 3)),
        (([0, 2, 5], [5, 2, 0]), (1, 0)),
        (([1, 1, 1, 3], [4, 4, 6]), (3, 3)),
        (([-3, 0, 4, 8], [9, -2, 3, 7, 11]), (3, 3)),
        (([2**60 - 1, 2**60], [-2**60, -2**60 + 1]), (2, -(2**61 - 1))),
    ],
)


OFFSETS = Task(
    **OFFSET_PARTS,
    candidates=[
        Candidate("offset_rows", "correct", dedent("""
            def offset_agreement(left, right):
                from collections import Counter

                frequencies = Counter(b - a for a in left for b in right)
                best = (0, 0, 0)
                for shift, limit in frequencies.most_common():
                    if limit < -best[0]:
                        break
                    previous = [0] * (len(right) + 1)
                    for a in left:
                        current = [0]
                        for j, b in enumerate(right):
                            if b - a == shift:
                                current.append(previous[j] + 1)
                            else:
                                current.append(max(current[j], previous[j + 1]))
                        previous = current
                    best = min(best, (-previous[-1], abs(shift), shift))
                return -best[0], best[2]
        """), "Runs prefix matching for feasible shifts, with a frequency bound to skip uncompetitive shifts."),
        Candidate("offset_prefix_max", "correct", dedent("""
            def offset_agreement(left, right):
                from collections import defaultdict

                columns = defaultdict(list)
                for j, value in enumerate(right):
                    columns[value].append(j)
                shifts = {b - a for a in left for b in columns}
                best = (0, 0, 0)
                for shift in shifts:
                    tree = [0] * (len(right) + 1)
                    length = 0
                    for a in left:
                        for column in reversed(columns.get(a + shift, ())):
                            index = column
                            prefix = 0
                            while index:
                                prefix = max(prefix, tree[index])
                                index -= index & -index
                            index = column + 1
                            while index < len(tree):
                                tree[index] = max(tree[index], prefix + 1)
                                index += index & -index
                            length = max(length, prefix + 1)
                    best = min(best, (-length, abs(shift), shift))
                return -best[0], best[2]
        """), "Queries and updates a Fenwick tree of prefix maxima over matching right indices."),
        Candidate("offset_bits", "correct", dedent("""
            def offset_agreement(left, right):
                masks = {}
                for column, value in enumerate(right):
                    masks[value] = masks.get(value, 0) | (1 << column)
                states = {}
                for value in left:
                    for target, mask in masks.items():
                        shift = target - value
                        state = states.get(shift, 0)
                        reach = state | mask
                        states[shift] = reach & ~(reach - ((state << 1) | 1))
                best = min(
                    ((-state.bit_count(), abs(shift), shift) for shift, state in states.items()),
                    default=(0, 0, 0),
                )
                return -best[0], best[2]
        """), "Represents the alignment row differences as an integer bitset for each shift."),
        Candidate("offset_magnitude", "buggy", dedent("""
            def offset_agreement(left, right):
                from math import fabs

                shifts = {b - a for a in left for b in right}
                best = (0, 0, 0)
                for shift in shifts:
                    row = [0] * (len(right) + 1)
                    for a in left:
                        diagonal = 0
                        for j, b in enumerate(right, 1):
                            above = row[j]
                            if b - a == shift:
                                row[j] = diagonal + 1
                            else:
                                row[j] = max(row[j - 1], above)
                            diagonal = above
                    best = min(best, (-row[-1], fabs(shift), shift))
                return -best[0], best[2]
        """), "Computes shift magnitudes as floats. Distinct large magnitudes can compare equal.",
                  family="numeric", witness=([0], [-(2**55 + 1), 2**55])),
        Candidate("offset_words", "buggy", dedent("""
            def offset_agreement(left, right):
                masks = {}
                for index, value in enumerate(right):
                    masks[value] = masks.get(value, 0) | (1 << index)
                best = (0, 0, 0)
                for shift in {b - a for a in left for b in masks}:
                    state = 0
                    for a in left:
                        options = state | masks.get(a + shift, 0)
                        lower = (state << 1) | 1
                        state = (options & ~(options - lower)) & 0xffffffff
                    best = min(best, (-state.bit_count(), abs(shift), shift))
                return -best[0], best[2]
        """), "Masks the alignment state to 32 columns, but the right list can be longer.",
                  family="boundary", witness=([0, 1], [9] * 32 + [0, 1])),
        Candidate("offset_cursor", "buggy", dedent("""
            def offset_agreement(left, right):
                from bisect import bisect_left

                positions = {}
                for index, value in enumerate(right):
                    positions.setdefault(value, []).append(index)
                winner = (0, 0, 0)
                for shift in {b - a for a in left for b in positions}:
                    cursor = count = 0
                    for a in left:
                        columns = positions.get(a + shift, ())
                        spot = bisect_left(columns, cursor)
                        if spot < len(columns):
                            cursor = columns[spot] + 1
                            count += 1
                    winner = min(winner, (-count, abs(shift), shift))
                return -winner[0], winner[2]
        """), "Commits to every feasible left entry. Skipping an early entry can allow more pairs later.",
                  family="algorithm", witness=([10, 0, 1, 4], [0, 1, 4, 10])),
        Candidate("offset_counts", "buggy", dedent("""
            def offset_agreement(left, right):
                from collections import Counter

                source = Counter(left)
                target = Counter(right)
                winner = (0, 0, 0)
                for shift in {b - a for a in source for b in target}:
                    length = sum(min(count, target[a + shift]) for a, count in source.items())
                    winner = min(winner, (-length, abs(shift), shift))
                return -winner[0], winner[2]
        """), "Counts value multiplicities without enforcing the order of either selected subsequence.",
                  family="algorithm", witness=([0, 2, 5], [5, 2, 0])),
        Candidate("offset_seeds", "buggy", dedent("""
            def offset_agreement(left, right):
                if not left or not right:
                    return 0, 0
                shifts = {b - left[0] for b in right} | {right[0] - a for a in left}
                best = (0, 0, 0)
                for shift in shifts:
                    row = [0] * (len(right) + 1)
                    for a in left:
                        following = [0]
                        for column, b in enumerate(right):
                            if b == a + shift:
                                following.append(row[column] + 1)
                            else:
                                following.append(max(following[-1], row[column + 1]))
                        row = following
                    best = min(best, (-row[-1], abs(shift), shift))
                return -best[0], best[2]
        """), "Considers only shifts that can pair the first entry of at least one list.",
                  family="partial", witness=([-3, 0, 4, 8], [9, -2, 3, 7, 11])),
    ],
)


TASKS = [ECHOES, SEAMS, TALLIES, OFFSETS]
