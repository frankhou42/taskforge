from textwrap import dedent

from taskforge.core import Candidate, Task


PATCH_SPEC = (
    "odd_patch_area(patches) takes a list of at most 20 tuples, each containing "
    "four integers (x0, y0, x1, y1) with absolute value at most 2**60. Booleans "
    "are excluded. The two points are opposite corners of an axis-aligned "
    "rectangle. Either order is allowed on each axis independently. For each "
    "rectangle, count one layer on each unit square [x, x+1) by [y, y+1) whose "
    "integer lower-left corner lies in the rectangle's half-open extent "
    "[min(x0,x1), max(x0,x1)) by [min(y0,y1), max(y0,y1)). A zero-width or "
    "zero-height rectangle covers no squares. Count duplicate rectangles once "
    "per occurrence. Return the number of unit squares with an odd number of "
    "layers as an int, or 0 if there are no such squares, including for an "
    "empty list. Do not modify patches."
)

PATCH_REFERENCE = dedent("""
    def odd_patch_area(patches):
        boxes = [
            (min(a, c), min(b, d), max(a, c), max(b, d))
            for a, b, c, d in patches
        ]
        xs = sorted({x for a, _, c, _ in boxes for x in (a, c)})
        ys = sorted({y for _, b, _, d in boxes for y in (b, d)})
        area = 0
        for x, next_x in zip(xs, xs[1:]):
            for y, next_y in zip(ys, ys[1:]):
                layers = sum(a <= x < c and b <= y < d for a, b, c, d in boxes)
                if layers % 2:
                    area += (next_x - x) * (next_y - y)
        return area
""")


def patch_check(args, out):
    if type(out) is not int:
        return False
    patches, = args
    events = {}
    for i, (a, b, c, d) in enumerate(patches):
        if a != c and b != d:
            extent = (i, min(b, d), max(b, d))
            events.setdefault(min(a, c), []).append((True, extent))
            events.setdefault(max(a, c), []).append((False, extent))
    active = set()
    expected = 0
    prev_x = 0
    for x, changes in sorted(events.items()):
        ends = sorted(y for _, low, high in active for y in (low, high))
        length = sum(high - low for low, high in zip(ends[::2], ends[1::2]))
        expected += (x - prev_x) * length
        for opening, extent in changes:
            if opening:
                active.add(extent)
            else:
                active.remove(extent)
        prev_x = x
    return out == expected


def patch_accepts(patches):
    return (
        type(patches) is list
        and len(patches) <= 20
        and all(
            type(patch) is tuple
            and len(patch) == 4
            and all(type(v) is int and abs(v) <= 2**60 for v in patch)
            for patch in patches
        )
    )


def patch_gen(r):
    ox, oy = r.randint(-30, 30), r.randint(-30, 30)
    if r.randrange(6) == 0:
        ox += r.choice((-1, 1)) * 2**57
    radius = r.randint(2, 16)
    patches = []
    for _ in range(r.randint(0, 16)):
        if patches and r.randrange(6) == 0:
            patches.append(r.choice(patches))
        else:
            patches.append((
                ox + r.randint(-radius, radius),
                oy + r.randint(-radius, radius),
                ox + r.randint(-radius, radius),
                oy + r.randint(-radius, radius),
            ))
    return (patches,)


PATCH_VISIBLE = [
    (([(0, 0, 3, 2), (1, 1, 4, 3)],), 8),
    (([(2, 2, 0, 0), (0, 0, 2, 2)],), 0),
]

PATCH_HIDDEN = [
    (([],), 0),
    (([(0, 0, 0, 7), (3, -2, 8, -2)],), 0),
    (([(3, -2, -1, 1)],), 12),
    (([(-3, 0, -1, 3), (-1, 0, 1, 3), (4, -1, 5, 1)],), 14),
    (([(0, 0, 4, 4), (1, 1, 3, 3)],), 12),
    (([(1, 0, 4, 2), (1, 0, 4, 2)],), 0),
    (([(0, 0, 4, 2), (1, 0, 5, 2), (2, 0, 6, 2)],), 8),
    (([(-2**59, 1, 2**59, 4)],), 3 * 2**60),
]


ODD_PATCH_AREA = Task(
    id="odd_patch_area",
    entry="odd_patch_area",
    spec=PATCH_SPEC,
    reference=PATCH_REFERENCE,
    visible=PATCH_VISIBLE,
    hidden=PATCH_HIDDEN,
    check=patch_check,
    gen=patch_gen,
    accepts=patch_accepts,
    forbid_mutation=True,
    candidates=[
        Candidate("strip_mask", "correct", dedent("""
            def odd_patch_area(patches):
                ys = sorted({y for _, a, _, b in patches for y in (a, b)})
                index = {y: i for i, y in enumerate(ys)}
                events = {}
                for a, b, c, d in patches:
                    a, c = sorted((a, c))
                    low, high = sorted((index[b], index[d]))
                    mask = (1 << high) - (1 << low)
                    for x in (a, c):
                        events[x] = events.get(x, 0) ^ mask
                total = 0
                mask = 0
                previous = 0
                for x, change in sorted(events.items()):
                    height = sum(
                        top - bottom
                        for i, (bottom, top) in enumerate(zip(ys, ys[1:]))
                        if mask & (1 << i)
                    )
                    total += (x - previous) * height
                    previous, mask = x, mask ^ change
                return total
            """), "Sweep x with a bit for each elementary y band."),
        Candidate("corner_grid", "correct", dedent("""
            def odd_patch_area(patches):
                xs = sorted({x for a, _, c, _ in patches for x in (a, c)})
                ys = sorted({y for _, b, _, d in patches for y in (b, d)})
                xi = {x: i for i, x in enumerate(xs)}
                yi = {y: i for i, y in enumerate(ys)}
                states = [[0] * len(ys) for x in xs]
                for a, b, c, d in patches:
                    for x in (a, c):
                        for y in (b, d):
                            states[xi[x]][yi[y]] ^= 1
                total = 0
                for i in range(len(xs) - 1):
                    run = 0
                    for j in range(len(ys) - 1):
                        run ^= states[i][j]
                        above = states[i - 1][j] if i else 0
                        states[i][j] = run ^ above
                        total += states[i][j] * (xs[i+1] - xs[i]) * (ys[j+1] - ys[j])
                return total
            """), "Take two-dimensional XOR prefix sums of corner toggles."),
        Candidate("interval_ends", "correct", dedent("""
            def odd_patch_area(patches):
                rectangles = [
                    (*sorted((a, c)), *sorted((b, d))) for a, b, c, d in patches
                ]
                levels = sorted({y for _, _, b, d in rectangles for y in (b, d)})
                total = 0
                for low, high in zip(levels, levels[1:]):
                    ends = sorted(
                        x for a, c, b, d in rectangles if b <= low < d
                        for x in (a, c)
                    )
                    width = sum(b - a for a, b in zip(ends[::2], ends[1::2]))
                    total += width * (high - low)
                return total
            """), "Pair consecutive x endpoints in each horizontal band."),
        Candidate("strip_coordinates", "buggy", dedent("""
            def odd_patch_area(patches):
                rectangles = [
                    (*sorted((float(a), float(c))), *sorted((float(b), float(d))))
                    for a, b, c, d in patches
                ]
                levels = sorted({y for _, _, b, d in rectangles for y in (b, d)})
                total = 0
                for low, high in zip(levels, levels[1:]):
                    ends = sorted(
                        x for a, c, b, d in rectangles if b <= low < d
                        for x in (a, c)
                    )
                    width = sum(b - a for a, b in zip(ends[::2], ends[1::2]))
                    total += width * (high - low)
                return int(total)
            """), "Float conversion can merge distinct integer coordinates.",
            witness=([(2**55, 0, 2**55 + 1, 3)],), family="numeric"),
        Candidate("ordered_scan", "buggy", dedent("""
            def odd_patch_area(patches):
                patches.sort(key=lambda p: min(p[0], p[2]))
                xs = sorted({x for a, _, c, _ in patches for x in (a, c)})
                total = 0
                for left, right in zip(xs, xs[1:]):
                    ends = []
                    for a, b, c, d in patches:
                        if min(a, c) > left:
                            break
                        if left < max(a, c):
                            ends.extend((b, d))
                    ends.sort()
                    span = sum(b - a for a, b in zip(ends[::2], ends[1::2]))
                    total += span * (right - left)
                return total
            """), "Sorts the caller's rectangles in place.",
            witness=([(4, 0, 5, 1), (0, 0, 1, 1)],), family="mutation"),
        Candidate("corner_order", "buggy", dedent("""
            def odd_patch_area(patches):
                if len(patches) == 1:
                    a, b, c, d = patches[0]
                    return abs((c - a) * (d - b))
                rectangles = [
                    (*min((a, b), (c, d)), *max((a, b), (c, d)))
                    for a, b, c, d in patches
                ]
                levels = sorted({y for _, b, _, d in rectangles for y in (b, d)})
                total = 0
                for low, high in zip(levels, levels[1:]):
                    ends = sorted(
                        x for a, b, c, d in rectangles if b <= low < d
                        for x in (a, c)
                    )
                    width = sum(b - a for a, b in zip(ends[::2], ends[1::2]))
                    total += width * (high - low)
                return total
            """), "The multi-rectangle case orders corners as pairs, which drops negative-slope corner pairs.",
            witness=([(0, 2, 3, 0), (5, 0, 6, 1)],), family="algorithm"),
        Candidate("covered_bands", "buggy", dedent("""
            def odd_patch_area(patches):
                rectangles = [
                    (*sorted((a, c)), *sorted((b, d))) for a, b, c, d in patches
                ]
                levels = sorted({y for _, _, b, d in rectangles for y in (b, d)})
                total = 0
                for low, high in zip(levels, levels[1:]):
                    edges = sorted(
                        edge for a, c, b, d in rectangles if b <= low < d
                        for edge in ((a, 1), (c, -1))
                    )
                    cover = 0
                    previous = 0
                    for x, delta in edges:
                        if cover > 0:
                            total += (x - previous) * (high - low)
                        previous = x
                        cover += delta
                return total
            """), "Counts squares with any coverage, including even coverage.",
            witness=([(0, 0, 4, 3), (1, 1, 3, 2)],), family="partial"),
        Candidate("unique_footprints", "buggy", dedent("""
            def odd_patch_area(patches):
                rectangles = {
                    (*sorted((a, c)), *sorted((b, d))) for a, b, c, d in patches
                }
                levels = sorted({y for _, _, b, d in rectangles for y in (b, d)})
                total = 0
                for low, high in zip(levels, levels[1:]):
                    ends = sorted(
                        x for a, c, b, d in rectangles if b <= low < d
                        for x in (a, c)
                    )
                    width = sum(b - a for a, b in zip(ends[::2], ends[1::2]))
                    total += width * (high - low)
                return total
            """), "A set collapses coincident footprints that must count as separate layers.",
            witness=([(0, 0, 2, 2), (2, 2, 0, 0)],), family="algorithm"),
    ],
)


STENCIL_SPEC = (
    "stencil_anchors(board, stencil) takes two lists of strings, with equal "
    "row lengths within each list. The board has 0 to 32 rows and at most "
    "32 columns. An empty board has zero columns, and rows of length zero "
    "are allowed. Board characters are '0' and '1'. The stencil has 1 to 16 "
    "rows and 1 to 16 columns. Its characters are '0', '1' and '?'. No other "
    "characters, including whitespace, are allowed. Place the stencil without "
    "rotating or reflecting it. Its entire rectangle, including '?' cells, "
    "must fit in the board. At each position a '0' or '1' must match the "
    "underlying character exactly and a '?' matches either character. Return "
    "a list of (row, column) tuples of zero-based ints giving the top-left "
    "corner of every matching placement, sorted by row then column. Include "
    "each position once, even when placements overlap. Return [] when there "
    "are no matches, including when a board dimension is zero. Do not modify "
    "either input."
)

STENCIL_REFERENCE = dedent("""
    def stencil_anchors(board, stencil):
        if not board:
            return []
        height, width = len(stencil), len(stencil[0])
        return [
            (row, col)
            for row in range(len(board) - height + 1)
            for col in range(len(board[0]) - width + 1)
            if all(
                symbol == '?' or board[row + dy][col + dx] == symbol
                for dy, line in enumerate(stencil)
                for dx, symbol in enumerate(line)
            )
        ]
""")


def stencil_check(args, out):
    if type(out) is not list or not all(
        type(point) is tuple
        and len(point) == 2
        and all(type(v) is int for v in point)
        for point in out
    ):
        return False
    from re import compile

    board, stencil = args
    rows = [compile(row.replace("?", "[01]")) for row in stencil]
    width = len(stencil[0])
    expected = []
    for r in range(len(board) - len(rows) + 1):
        for c in range(len(board[r]) - width + 1):
            if all(pattern.fullmatch(board[r + i], c, c + width)
                   for i, pattern in enumerate(rows)):
                expected.append((r, c))
    return out == expected


def stencil_accepts(board, stencil):
    if type(board) is not list or type(stencil) is not list:
        return False
    if len(board) > 32 or not 1 <= len(stencil) <= 16:
        return False
    if any(type(row) is not str for row in board + stencil):
        return False
    width = len(board[0]) if board else 0
    size = len(stencil[0])
    return (
        width <= 32
        and 1 <= size <= 16
        and all(len(row) == width and set(row) <= {"0", "1"} for row in board)
        and all(len(row) == size and set(row) <= {"0", "1", "?"} for row in stencil)
    )


def stencil_gen(r):
    height, width = r.randint(0, 12), r.randint(0, 14)
    bias = r.choice(("000001", "01", "111110"))
    board = ["".join(r.choice(bias) for _ in range(width)) for _ in range(height)]
    sh, sw = r.randint(1, 7), r.randint(1, 8)
    if sh <= height and sw <= width and r.randrange(2):
        y, x = r.randint(0, height - sh), r.randint(0, width - sw)
        stencil = [
            "".join(r.choice((symbol, symbol, "?")) for symbol in line[x:x + sw])
            for line in board[y:y + sh]
        ]
    else:
        stencil = ["".join(r.choice("01??") for _ in range(sw)) for _ in range(sh)]
    return board, stencil


STENCIL_VISIBLE = [
    ((["010", "111"], ["?1", "1?"]), [(0, 0)]),
    ((["0000"], ["00"]), [(0, 0), (0, 1), (0, 2)]),
]

STENCIL_HIDDEN = [
    (([], ["1"]), []),
    ((["", ""], ["?"]), []),
    ((["10", "11"], ["???"]), []),
    ((["110", "111"], ["11", "?1", "??"]), []),
    ((["001", "111", "100"], ["1?", "00"]), [(1, 1)]),
    ((["010", "111", "000"], ["??", "??"]), [(0, 0), (0, 1), (1, 0), (1, 1)]),
    ((["101", "010"], ["1?1", "0?0"]), [(0, 0)]),
    ((["1101", "0101"], ["0"]), [(0, 2), (1, 0), (1, 2)]),
]


STENCIL_ANCHORS = Task(
    id="stencil_anchors",
    entry="stencil_anchors",
    spec=STENCIL_SPEC,
    reference=STENCIL_REFERENCE,
    visible=STENCIL_VISIBLE,
    hidden=STENCIL_HIDDEN,
    check=stencil_check,
    gen=stencil_gen,
    accepts=stencil_accepts,
    forbid_mutation=True,
    candidates=[
        Candidate("row_masks", "correct", dedent("""
            def stencil_anchors(board, stencil):
                if not board or not board[0]:
                    return []
                width = len(stencil[0])
                rows = [int(row[::-1], 2) for row in board]
                masks = [int(row[::-1].translate(str.maketrans('01?', '110')), 2)
                         for row in stencil]
                values = [int(row[::-1].replace('?', '0'), 2) for row in stencil]
                return [
                    (i, j)
                    for i in range(len(board) - len(stencil) + 1)
                    for j in range(len(board[0]) - width + 1)
                    if all((rows[i+k] >> j) & mask == value
                           for k, (mask, value) in enumerate(zip(masks, values)))
                ]
            """), "Encode each row with its leftmost cell at the low bit."),
        Candidate("shifted_cells", "correct", dedent("""
            def stencil_anchors(board, stencil):
                width = len(board[0]) if board else 0
                starts = {
                    (r, c) for r in range(len(board) - len(stencil) + 1)
                    for c in range(width - len(stencil[0]) + 1)
                }
                cells = {'0': set(), '1': set()}
                for r, row in enumerate(board):
                    for c, symbol in enumerate(row):
                        cells[symbol].add((r, c))
                for dy, row in enumerate(stencil):
                    for dx, symbol in enumerate(row):
                        if symbol in cells:
                            starts.intersection_update(
                                (r - dy, c - dx) for r, c in cells[symbol]
                            )
                return sorted(starts)
            """), "Intersect shifted sets of the required board characters."),
        Candidate("row_windows", "correct", dedent("""
            def stencil_anchors(board, stencil):
                from re import compile

                if not board:
                    return []
                width = len(stencil[0])
                available = range(len(board[0]) - width + 1)
                matches = []
                for line in stencil:
                    pattern = compile(line.replace('?', '.'))
                    matches.append([
                        {c for c in available if pattern.fullmatch(row, c, c + width)}
                        for row in board
                    ])
                result = []
                for r in range(len(board) - len(stencil) + 1):
                    columns = set.intersection(*(match[r+i] for i, match in enumerate(matches)))
                    result.extend((r, c) for c in sorted(columns))
                return result
            """), "Precompute each stencil row's matching windows, then join by column."),
        Candidate("column_blocks", "buggy", dedent("""
            def stencil_anchors(board, stencil):
                if not board:
                    return []
                height, width = len(stencil), len(stencil[0])
                columns = len(board[0]) - width + 1
                cells = [(i, j, value) for i, row in enumerate(stencil)
                         for j, value in enumerate(row) if value != '?']
                positions = []
                for left in range(0, columns, 8):
                    for r in range(len(board) - height + 1):
                        for c in range(left, min(left + 8, columns)):
                            if all(board[r+i][c+j] == value for i, j, value in cells):
                                positions.append((r, c))
                return positions
            """), "Column blocks can put a lower row before a higher row in the next block.",
            witness=(["0" * 9, "0" * 9], ["0"]), family="ordering"),
        Candidate("window_cache", "buggy", dedent("""
            def stencil_anchors(board, stencil):
                if not board:
                    return []
                height, width = len(stencil), len(stencil[0])
                cache = {}
                result = []
                for r in range(len(board) - height + 1):
                    band = board[r:r+height]
                    key = (band[0], band[-1])
                    if key not in cache:
                        cache[key] = [
                            c for c in range(len(board[0]) - width + 1)
                            if all(value == '?' or line[c+j] == value
                                   for pattern, line in zip(stencil, band)
                                   for j, value in enumerate(pattern))
                        ]
                    result.extend((r, c) for c in cache[key])
                return result
            """), "Caches by the outside rows, so different interior rows share results.",
            witness=(["0", "0", "0", "1", "0"], ["0", "0", "0"]), family="algorithm"),
        Candidate("word_rows", "buggy", dedent("""
            def stencil_anchors(board, stencil):
                if not board or not board[0]:
                    return []
                rows = [int(row[::-1], 2) & 0x7fffffff for row in board]
                required = [int(row[::-1].replace('?', '0'), 2) for row in stencil]
                mask = [int(''.join('0' if c == '?' else '1' for c in row[::-1]), 2)
                        for row in stencil]
                result = []
                for i in range(len(board) - len(stencil) + 1):
                    for j in range(len(board[0]) - len(stencil[0]) + 1):
                        if all((rows[i+k] >> j) & bits == required[k]
                               for k, bits in enumerate(mask)):
                            result.append((i, j))
                return result
            """), "The signed-word mask discards column 31 of a full-width board.",
            witness=(["0" * 31 + "1"], ["1"]), family="numeric"),
        Candidate("placement_ranges", "buggy", dedent("""
            def stencil_anchors(board, stencil):
                if not board:
                    return []
                cells = [(i, j, ch) for i, row in enumerate(stencil)
                         for j, ch in enumerate(row) if ch != '?']
                result = []
                for r in range(len(board) - len(stencil)):
                    for c in range(len(board[0]) - len(stencil[0])):
                        if all(board[r+i][c+j] == ch for i, j, ch in cells):
                            result.append((r, c))
                return result
            """), "The placement ranges omit the last fitting row and column.",
            witness=(["10"], ["10"]), family="boundary"),
        Candidate("active_pixels", "buggy", dedent("""
            def stencil_anchors(board, stencil):
                if not board:
                    return []
                height, width = len(stencil), len(stencil[0])
                ones = [(y, x) for y, row in enumerate(stencil)
                        for x, ch in enumerate(row) if ch == '1']
                return [
                    (r, c) for r in range(len(board) - height + 1)
                    for c in range(len(board[0]) - width + 1)
                    if all(board[r+y][c+x] == '1' for y, x in ones)
                ]
            """), "Checks required ones while treating required zeros as unconstrained.",
            witness=(["111"], ["10"]), family="partial"),
    ],
)


BEACON_SPEC = (
    "ray_beacons(origin, beacons) takes an origin point and a list of at most "
    "60 beacon points. Each point is a tuple (x, y) of two integers with "
    "absolute value at most 2**60. Booleans are excluded. Coordinates use "
    "positive x to the right and positive y up. Ignore any beacon at the "
    "origin. Two other beacons are on the same ray if their displacement "
    "vectors from the origin are positive scalar multiples of each other. "
    "For each ray represented, retain only the nearest beacon to the origin "
    "by Euclidean distance. Repeated copies of a point yield at most one "
    "copy in the result. Distinct points on the same ray cannot tie in "
    "distance. Return a list of the retained (x, y) tuples of ints ordered "
    "by increasing counterclockwise angle from the positive x direction, "
    "with angles in [0, 2*pi). If no rays are represented, return []. Do not "
    "modify the inputs."
)

BEACON_REFERENCE = dedent("""
    def ray_beacons(origin, beacons):
        from fractions import Fraction
        from math import gcd

        ox, oy = origin
        nearest = {}
        for x, y in beacons:
            dx, dy = x - ox, y - oy
            scale = gcd(dx, dy)
            if scale:
                ray = dx // scale, dy // scale
                if ray not in nearest or scale < nearest[ray][0]:
                    nearest[ray] = (scale, (x, y))

        def angle(ray):
            x, y = ray
            if y >= 0 and x > 0:
                return 0, Fraction(y, x)
            if y > 0:
                return 1, Fraction(-x, y)
            if x < 0:
                return 2, Fraction(y, x)
            return 3, Fraction(x, -y)

        return [nearest[ray][1] for ray in sorted(nearest, key=angle)]
""")


def beacon_check(args, out):
    if type(out) is not list or not all(
        type(point) is tuple
        and len(point) == 2
        and all(type(coord) is int for coord in point)
        for point in out
    ):
        return False
    origin, beacons = args
    ox, oy = origin
    available = {
        (x - ox, y - oy) for x, y in beacons if (x, y) != origin
    }
    selected = [(x - ox, y - oy) for x, y in out]
    if any(point not in available for point in selected):
        return False

    def half(x, y):
        return y < 0 or (y == 0 and x < 0)

    for (ax, ay), (bx, by) in zip(selected, selected[1:]):
        if not (half(ax, ay) < half(bx, by)
                or (half(ax, ay) == half(bx, by) and ax * by > ay * bx)):
            return False

    for x, y in available:
        if not any(
            a * y == b * x and 0 < a * x + b * y <= x * x + y * y
            for a, b in selected
        ):
            return False
    return True


def beacon_accepts(origin, beacons):
    if type(beacons) is not list or len(beacons) > 60:
        return False
    return all(
        type(point) is tuple
        and len(point) == 2
        and all(type(v) is int and abs(v) <= 2**60 for v in point)
        for point in [origin, *beacons]
    )


def beacon_gen(r):
    ox, oy = r.randint(-20, 20), r.randint(-20, 20)
    if r.randrange(5) == 0:
        ox += 2**56
        oy -= 2**55
    directions = [(r.randint(-8, 8), r.randint(-8, 8))
                  for _ in range(r.randint(1, 16))]
    beacons = []
    for _ in range(r.randint(0, 45)):
        dx, dy = r.choice(directions)
        scale = r.randint(-5, 5)
        beacons.append((ox + scale * dx, oy + scale * dy))
    return (ox, oy), beacons


BEACON_VISIBLE = [
    (((1, 1), [(3, 3), (2, 2), (0, 1), (1, 0), (1, 1)]),
     [(2, 2), (0, 1), (1, 0)]),
    (((0, 0), [(2, 0), (-1, 0), (1, 0), (1, 0)]), [(1, 0), (-1, 0)]),
]

BEACON_HIDDEN = [
    (((3, -2), []), []),
    (((3, -2), [(3, -2), (3, -2)]), []),
    (((0, 0), [(0, -2), (-4, 0), (0, 6), (2, 0)]),
     [(2, 0), (0, 6), (-4, 0), (0, -2)]),
    (((0, 0), [(1, -1), (-1, 1), (1, 3), (-2, -1), (3, 1), (-1, -2)]),
     [(3, 1), (1, 3), (-1, 1), (-2, -1), (-1, -2), (1, -1)]),
    (((-3, 4), [(3, 8), (-6, 2), (0, 6), (0, 6), (-3, 4)]),
     [(0, 6), (-6, 2)]),
    (((2**59, -2**59), [(2**59, -2**59 + 3), (2**59 - 1, -2**59),
                       (2**59, -2**59 + 1)]),
     [(2**59, -2**59 + 1), (2**59 - 1, -2**59)]),
    (((0, 0), [(2**50, 2**50 + 1), (2**50 + 1, 2**50 + 2)]),
     [(2**50 + 1, 2**50 + 2), (2**50, 2**50 + 1)]),
    (((0, 0), [(3, 9), (1, 3), (2, 6), (3, 4), (4, 3)]),
     [(4, 3), (3, 4), (1, 3)]),
]


RAY_BEACONS = Task(
    id="ray_beacons",
    entry="ray_beacons",
    spec=BEACON_SPEC,
    reference=BEACON_REFERENCE,
    visible=BEACON_VISIBLE,
    hidden=BEACON_HIDDEN,
    check=beacon_check,
    gen=beacon_gen,
    accepts=beacon_accepts,
    forbid_mutation=True,
    candidates=[
        Candidate("direction_table", "correct", dedent("""
            def ray_beacons(origin, beacons):
                from functools import cmp_to_key
                from math import gcd

                def compare(a, b):
                    ah = a[1] < 0 or (a[1] == 0 and a[0] < 0)
                    bh = b[1] < 0 or (b[1] == 0 and b[0] < 0)
                    if ah != bh:
                        return int(ah) - int(bh)
                    cross = a[0] * b[1] - a[1] * b[0]
                    return (cross < 0) - (cross > 0)

                ox, oy = origin
                closest = {}
                for px, py in beacons:
                    x, y = px - ox, py - oy
                    steps = gcd(x, y)
                    if steps:
                        ray = x // steps, y // steps
                        value = steps, (px, py)
                        closest[ray] = min(closest.get(ray, value), value)
                return [closest[ray][1] for ray in sorted(closest, key=cmp_to_key(compare))]
            """), "Keep the minimum integer multiplier per primitive ray and sort by cross product."),
        Candidate("angle_runs", "correct", dedent("""
            def ray_beacons(origin, beacons):
                from fractions import Fraction
                from itertools import groupby

                ox, oy = origin
                entries = []
                for px, py in beacons:
                    x, y = px - ox, py - oy
                    length = abs(x) + abs(y)
                    if length:
                        lower = y < 0 or (y == 0 and x < 0)
                        grade = Fraction(x if lower else -x, length)
                        entries.append(((lower, grade), length, (px, py)))
                entries.sort()
                return [next(points)[2] for _, points in groupby(entries, key=lambda p: p[0])]
            """), "Sort by a monotone rational angle key and length, then keep the first point of each angle."),
        Candidate("occlusion", "correct", dedent("""
            def ray_beacons(origin, beacons):
                from fractions import Fraction

                ox, oy = origin
                vectors = {(x - ox, y - oy) for x, y in beacons}
                vectors.discard((0, 0))

                def bearing(point):
                    x, y = point
                    if x > 0 and y >= 0:
                        return 0, Fraction(y, x)
                    if y > 0:
                        return 1, Fraction(-x, y)
                    if x < 0:
                        return 2, Fraction(y, x)
                    return 3, Fraction(x, -y)

                exposed = []
                for x, y in vectors:
                    distance = x*x + y*y
                    if not any(x*b == y*a and 0 < x*a + y*b < distance
                               for a, b in vectors):
                        exposed.append((x, y))
                return [(x + ox, y + oy) for x, y in sorted(exposed, key=bearing)]
            """), "Compare point pairs for occlusion without reducing their direction vectors."),
        Candidate("primary_coordinate", "buggy", dedent("""
            def ray_beacons(origin, beacons):
                from fractions import Fraction
                from math import gcd

                ox, oy = origin
                nearest = {}
                for px, py in beacons:
                    x, y = px - ox, py - oy
                    scale = gcd(x, y)
                    if scale:
                        ray = (x // scale, y // scale)
                        rank = x if x else abs(y)
                        if ray not in nearest or rank < nearest[ray][0]:
                            nearest[ray] = rank, (px, py)

                def angle(ray):
                    x, y = ray
                    lower = y < 0 or (y == 0 and x < 0)
                    return lower, Fraction(x if lower else -x, abs(x) + abs(y))

                return [nearest[ray][1] for ray in sorted(nearest, key=angle)]
            """), "Minimizing signed horizontal displacement favors farther westward beacons.",
            witness=((0, 0), [(-1, 1), (-4, 4)]), family="ordering"),
        Candidate("distance_key", "buggy", dedent("""
            def ray_beacons(origin, beacons):
                from fractions import Fraction
                from math import hypot

                ox, oy = origin
                nearest = {}
                for px, py in beacons:
                    x, y = px - ox, py - oy
                    if x == 0 and y == 0:
                        continue
                    lower = y < 0 or (y == 0 and x < 0)
                    angle = lower, Fraction(x if lower else -x, abs(x) + abs(y))
                    distance = hypot(x, y)
                    if angle not in nearest or distance < nearest[angle][0]:
                        nearest[angle] = distance, (px, py)
                return [nearest[angle][1] for angle in sorted(nearest)]
            """), "Rounded Euclidean distances can tie for two distinct beacons on one ray.",
            witness=((0, 0), [(2**56 + 1, 0), (2**56, 0)]), family="numeric"),
        Candidate("range_initialization", "buggy", dedent("""
            def ray_beacons(origin, beacons):
                from fractions import Fraction
                from math import gcd

                ox, oy = origin
                distances = {}
                retained = {}
                for px, py in beacons:
                    x, y = px - ox, py - oy
                    steps = gcd(x, y)
                    if steps:
                        ray = (x // steps, y // steps)
                        if steps < distances.get(ray, 2**60 + 1):
                            distances[ray] = steps
                            retained[ray] = (px, py)

                def angle(ray):
                    x, y = ray
                    lower = y < 0 or (y == 0 and x < 0)
                    return lower, Fraction(x if lower else -x, abs(x) + abs(y))

                return [retained[ray] for ray in sorted(retained, key=angle)]
            """), "The initial distance accounts for endpoint coordinates but can be smaller than their difference.",
            witness=((-2**60, 0), [(2**60, 0)]), family="boundary"),
        Candidate("polar_key", "buggy", dedent("""
            def ray_beacons(origin, beacons):
                from math import atan2, gcd

                ox, oy = origin
                nearest = {}
                for px, py in beacons:
                    x, y = px - ox, py - oy
                    scale = gcd(x, y)
                    if scale:
                        ray = x // scale, y // scale
                        if ray not in nearest or scale < nearest[ray][0]:
                            nearest[ray] = scale, (px, py)

                def angle(ray):
                    x, y = ray
                    return y < 0, atan2(y, x)

                return [nearest[ray][1] for ray in sorted(nearest, key=angle)]
            """), "Distinct rational directions may round to the same angle.",
            witness=((0, 0), [(2**55, 2**55 + 1), (2**55, 2**55)]), family="numeric"),
        Candidate("line_keys", "buggy", dedent("""
            def ray_beacons(origin, beacons):
                from fractions import Fraction

                ox, oy = origin
                closest = {}
                for px, py in beacons:
                    x, y = px - ox, py - oy
                    distance = abs(x) + abs(y)
                    if distance:
                        slope = Fraction(y, x) if x else None
                        if slope not in closest or distance < closest[slope][0]:
                            closest[slope] = (distance, (px, py))

                def angle(point):
                    x, y = point[0] - ox, point[1] - oy
                    lower = y < 0 or (y == 0 and x < 0)
                    return lower, Fraction(x if lower else -x, abs(x) + abs(y))

                return sorted((point for _, point in closest.values()), key=angle)
            """), "A slope key collapses the two opposite rays of a line.",
            witness=((0, 0), [(0, -2), (0, 1)]), family="algorithm"),
    ],
)


SLAB_SPEC = (
    "settle_slabs(board) takes a list of 0 to 32 strings of equal length, "
    "each with 0 to 32 characters. The only characters allowed are '.' for "
    "empty cells, '#' for fixed walls and uppercase 'X' for slab cells. "
    "Rows are ordered from top to bottom and columns from left to right. "
    "Each maximal horizontal run of consecutive 'X' cells in the original "
    "board is one rigid slab. Remove all slabs, leaving the walls in place. "
    "Then process the original slabs in order of decreasing original row "
    "index, breaking ties by increasing original leftmost column index. "
    "For each slab, place it at its original row and columns, then repeatedly "
    "move the entire slab down one row while every cell of its proposed "
    "position is within the board and empty of walls and earlier settled "
    "slabs. Leave it in its final position for the remaining placements. "
    "Slabs never move sideways or split. Adjacent settled slabs remain "
    "separate and do not move again. Return the final board as a list of "
    "strings in row order. Return [] for an empty board and preserve every "
    "zero-width row. Do not modify the input."
)

SLAB_REFERENCE = dedent("""
    def settle_slabs(board):
        from re import finditer

        result = [list(row.replace('X', '.')) for row in board]
        for row in reversed(range(len(board))):
            for slab in finditer('X+', board[row]):
                left, right = slab.span()
                landing = row
                while landing + 1 < len(board) and all(
                    result[landing + 1][col] == '.' for col in range(left, right)
                ):
                    landing += 1
                result[landing][left:right] = 'X' * (right - left)
        return [''.join(row) for row in result]
""")


def slab_check(args, out):
    if type(out) is not list or any(type(row) is not str for row in out):
        return False
    board, = args
    height = len(board)
    width = len(board[0]) if board else 0
    cells = {(y, x): "#" for y, row in enumerate(board)
             for x, char in enumerate(row) if char == "#"}
    ceilings = [height] * width
    for y in reversed(range(height)):
        cursor = 0
        while cursor < width:
            char = board[y][cursor]
            if char == "#":
                ceilings[cursor] = y
            if char != "X":
                cursor += 1
                continue
            end = cursor + 1
            while end < width and board[y][end] == "X":
                end += 1
            landing = min(ceilings[cursor:end]) - 1
            for x in range(cursor, end):
                cells[landing, x] = "X"
                ceilings[x] = landing
            cursor = end
    expected = ["".join(cells.get((y, x), ".") for x in range(width))
                for y in range(height)]
    return out == expected


def slab_accepts(board):
    if type(board) is not list or len(board) > 32:
        return False
    if any(type(row) is not str for row in board):
        return False
    width = len(board[0]) if board else 0
    return width <= 32 and all(
        len(row) == width and set(row) <= {".", "#", "X"} for row in board
    )


def slab_gen(r):
    height, width = r.randint(0, 16), r.randint(0, 16)
    palette = r.choice(("......#XX", "...###XX", "....#X"))
    board = []
    for _ in range(height):
        row = [r.choice(palette) for _ in range(width)]
        if width and r.randrange(4) == 0:
            left = r.randrange(width)
            right = r.randint(left + 1, width)
            row[left:right] = "X" * (right - left)
        board.append("".join(row))
    return (board,)


SLAB_VISIBLE = [
    (([".XX..", ".....", "..#..", "X....", "....."],),
     [".....", ".XX..", "..#..", ".....", "X...."]),
    (([".X.X.", "..XX.", "....."],), [".....", "...X.", ".XXX."]),
]

SLAB_HIDDEN = [
    (([],), []),
    ((["", ""],), ["", ""]),
    ((["#..", ".#.", "..#"],), ["#..", ".#.", "..#"]),
    ((["XX#.X"],), ["XX#.X"]),
    ((["X", ".", "#", "X", ".", "#", "X", "."],),
     [".", "X", "#", ".", "X", "#", ".", "X"]),
    ((["XXXXX", ".....", "..X..", "....."],),
     [".....", ".....", "XXXXX", "..X.."]),
    (([".X.X.", "....X", ".....", "...#.", "....."],),
     [".....", ".....", "...X.", "...#.", ".X..X"]),
    (([".X...", "X.X..", "....#", "....."],),
     [".....", ".....", "....#", "XXX.."]),
]


SETTLE_SLABS = Task(
    id="settle_slabs",
    entry="settle_slabs",
    spec=SLAB_SPEC,
    reference=SLAB_REFERENCE,
    visible=SLAB_VISIBLE,
    hidden=SLAB_HIDDEN,
    check=slab_check,
    gen=slab_gen,
    accepts=slab_accepts,
    forbid_mutation=True,
    candidates=[
        Candidate("obstacle_lists", "correct", dedent("""
            def settle_slabs(board):
                from bisect import bisect_right, insort
                from re import finditer

                height = len(board)
                width = len(board[0]) if board else 0
                obstacles = [[r for r, row in enumerate(board) if row[c] == '#'] + [height]
                             for c in range(width)]
                result = [list(row.replace('X', '.')) for row in board]
                for r in reversed(range(height)):
                    for run in finditer('X+', board[r]):
                        left, right = run.span()
                        landing = min(obstacles[c][bisect_right(obstacles[c], r)]
                                      for c in range(left, right)) - 1
                        for c in range(left, right):
                            result[landing][c] = 'X'
                            insort(obstacles[c], landing)
                return [''.join(row) for row in result]
            """), "Use ordered obstacle rows separately for each column."),
        Candidate("row_footprints", "correct", dedent("""
            def settle_slabs(board):
                from re import finditer

                width = len(board[0]) if board else 0
                walls = [sum(1 << i for i, ch in enumerate(row) if ch == '#')
                         for row in board]
                filled = [0] * len(board)
                for r in reversed(range(len(board))):
                    for run in finditer('X+', board[r]):
                        left, right = run.span()
                        footprint = (1 << right) - (1 << left)
                        for y in range(r + 1, len(board)):
                            if (walls[y] | filled[y]) & footprint:
                                break
                        else:
                            y = len(board)
                        filled[y - 1] |= footprint
                return [''.join('#' if wall & (1 << c) else 'X' if slab & (1 << c) else '.'
                                for c in range(width)) for wall, slab in zip(walls, filled)]
            """), "Scan candidate landing rows using whole-slab bit masks."),
        Candidate("drop_distances", "correct", dedent("""
            def settle_slabs(board):
                if not board:
                    return []
                from itertools import groupby

                width = len(board[0])
                clearance = [0] * width
                result = [list(row.replace('X', '.')) for row in board]
                for r in reversed(range(len(board))):
                    left = 0
                    for symbol, cells in groupby(board[r]):
                        right = left + sum(1 for _ in cells)
                        if symbol == 'X':
                            drop = min(clearance[left:right])
                            result[r + drop][left:right] = 'X' * (right - left)
                            clearance[left:right] = [drop] * (right - left)
                        elif symbol == '#':
                            clearance[left:right] = [0] * (right - left)
                        else:
                            clearance[left:right] = [n + 1 for n in clearance[left:right]]
                        left = right
                return [''.join(row) for row in result]
            """), "Track free vertical clearance from each row as the scan moves upward."),
        Candidate("relax_rows", "buggy", dedent("""
            def settle_slabs(board):
                from re import finditer

                cells = board[:]
                while True:
                    moved = False
                    for r in range(len(cells) - 2, -1, -1):
                        for run in finditer('X+', cells[r]):
                            left, right = run.span()
                            if cells[r+1][left:right] == '.' * (right - left):
                                cells[r] = cells[r][:left] + '.' * (right - left) + cells[r][right:]
                                cells[r+1] = cells[r+1][:left] + run[0] + cells[r+1][right:]
                                moved = True
                    if not moved:
                        return cells
            """), "Rescanning runs merges previously separate slabs when they touch sideways.",
            witness=([".X.", "X..", "#..", "..."],), family="algorithm"),
        Candidate("column_words", "buggy", dedent("""
            def settle_slabs(board):
                from re import finditer

                height = len(board)
                width = len(board[0]) if board else 0
                columns = [sum(1 << r for r, row in enumerate(board) if row[c] == '#')
                           for c in range(width)]
                result = [list(row.replace('X', '.')) for row in board]
                for r in reversed(range(height)):
                    for run in finditer('X+', board[r]):
                        left, right = run.span()
                        blockers = 0
                        for c in range(left, right):
                            blockers |= columns[c] & 0x7fffffff
                        below = (blockers >> (r + 1)) | (1 << (height - r - 1))
                        landing = r + (below & -below).bit_length() - 1
                        for c in range(left, right):
                            result[landing][c] = 'X'
                            columns[c] |= 1 << landing
                return [''.join(row) for row in result]
            """), "The obstacle mask drops the last row of a height-32 board.",
            witness=(["X"] + ["."] * 30 + ["X"],), family="boundary"),
        Candidate("linear_positions", "buggy", dedent("""
            def settle_slabs(board):
                from re import finditer

                height = len(board)
                runs = [(r, *m.span()) for r, row in enumerate(board) for m in finditer('X+', row)]
                runs.sort(key=lambda run: run[0] * height + run[1], reverse=True)
                cells = [list(row.replace('X', '.')) for row in board]
                for row, left, right in runs:
                    while row + 1 < height and all(
                        cells[row+1][c] == '.' for c in range(left, right)
                    ):
                        row += 1
                    cells[row][left:right] = 'X' * (right - left)
                return [''.join(row) for row in cells]
            """), "Uses height as the row stride, which can process a higher slab before a lower one.",
            witness=(["....X", "XXXXX", "....."],), family="ordering"),
        Candidate("column_gravity", "buggy", dedent("""
            def settle_slabs(board):
                if not board:
                    return []
                height, width = len(board), len(board[0])
                result = [list(line.replace('X', '.')) for line in board]
                for c in range(width):
                    slot = height - 1
                    for r in reversed(range(height)):
                        if board[r][c] == '#':
                            slot = r - 1
                        elif board[r][c] == 'X':
                            result[slot][c] = 'X'
                            slot -= 1
                return [''.join(line) for line in result]
            """), "Settles cells independently, splitting a slab over uneven support.",
            witness=(["XX", "#.", ".."],), family="partial"),
        Candidate("top_row_scan", "buggy", dedent("""
            def settle_slabs(board):
                from re import finditer

                result = [list(line.replace('X', '.')) for line in board]
                for row, line in enumerate(board):
                    for match in finditer('X+', line):
                        left, right = match.span()
                        landing = row
                        for y in range(row + 1, len(board)):
                            if any(result[y][c] != '.' for c in range(left, right)):
                                break
                            landing = y
                        result[landing][left:right] = 'X' * (right - left)
                return [''.join(line) for line in result]
            """), "Drops original upper slabs first and lets them occupy lower slabs' landing space.",
            witness=(["XX", "X.", ".."],), family="ordering"),
    ],
)


TASKS = [ODD_PATCH_AREA, STENCIL_ANCHORS, RAY_BEACONS, SETTLE_SLABS]
