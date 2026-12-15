"""Graph, grid and conversion tasks."""
from textwrap import dedent as d

from ..core import Candidate as C
from ..core import Task, load

# ------------------------------------------------------------------- topo_sort

_REF = d("""
from collections import deque
def topo_sort(n, edges):
    indeg = [0] * n
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        indeg[v] += 1
    q = deque(i for i in range(n) if indeg[i] == 0)
    order = []
    while q:
        u = q.popleft()
        order.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    return order if len(order) == n else None
""")
_ref_topo = load(_REF, "topo_sort")


def _check_topo(args, out):
    n, edges = args
    if _ref_topo(n, edges) is None:  # Kahn's algorithm decides acyclicity
        return out is None
    if not isinstance(out, list) or sorted(out) != list(range(n)):
        return False
    pos = {v: i for i, v in enumerate(out)}
    return all(pos[u] < pos[v] for u, v in edges)


def _gen_topo(r):
    n = r.randint(1, 6)
    edges = []
    for _ in range(r.randint(0, 8)):
        u, v = r.randrange(n), r.randrange(n)
        if u != v:
            edges.append((u, v))
    return (n, edges)


TOPO_SORT = Task(
    id="topo_sort",
    entry="topo_sort",
    spec="Nodes are 0..n-1. Each edge (u, v) means u must come before v; edges "
         "may repeat. Return any ordering of all n nodes that respects every "
         "edge, as a list, or None if the graph has a cycle.",
    reference=_REF,
    visible=[((3, [(0, 1), (1, 2)]), [0, 1, 2]), ((2, [(0, 1), (1, 0)]), None)],
    hidden=[((4, [(0, 1), (0, 2), (1, 3), (2, 3)]), [0, 1, 2, 3]), ((1, []), [0]),
            ((3, [(2, 1), (1, 0)]), [2, 1, 0]),
            ((3, [(0, 1), (1, 2), (2, 1)]), None),
            ((5, [(3, 4), (0, 4)]), [0, 1, 2, 3, 4])],
    check=_check_topo,
    gen=_gen_topo,
    candidates=[
        C("kahn", "correct", d("""
            def topo_sort(n, edges):
                indeg = [0] * n
                adj = [[] for _ in range(n)]
                for u, v in edges:
                    adj[u].append(v)
                    indeg[v] += 1
                stack = [i for i in range(n) if indeg[i] == 0]
                order = []
                while stack:
                    u = stack.pop()
                    order.append(u)
                    for v in adj[u]:
                        indeg[v] -= 1
                        if indeg[v] == 0:
                            stack.append(v)
                return order if len(order) == n else None
            """), "Kahn's algorithm with a stack: valid, but emits a different "
                  "order than the reference's queue."),
        C("dfs", "correct", d("""
            def topo_sort(n, edges):
                adj = [[] for _ in range(n)]
                for u, v in edges:
                    adj[u].append(v)
                state = [0] * n  # 0 new, 1 on stack, 2 done
                out = []
                def visit(u):
                    state[u] = 1
                    for v in adj[u]:
                        if state[v] == 1:
                            return False
                        if state[v] == 0 and not visit(v):
                            return False
                    state[u] = 2
                    out.append(u)
                    return True
                for u in range(n):
                    if state[u] == 0 and not visit(u):
                        return None
                return out[::-1]
            """), "DFS reverse postorder with on-stack cycle detection."),
        C("dfs_no_cycle_check", "buggy", d("""
            def topo_sort(n, edges):
                adj = [[] for _ in range(n)]
                for u, v in edges:
                    adj[u].append(v)
                seen, out = set(), []
                def visit(u):
                    seen.add(u)
                    for v in adj[u]:
                        if v not in seen:
                            visit(v)
                    out.append(u)
                for u in range(n):
                    if u not in seen:
                        visit(u)
                return out[::-1]
            """), "Never detects cycles.", witness=(2, [(0, 1), (1, 0)])),
        C("partial_order", "buggy", d("""
            from collections import deque
            def topo_sort(n, edges):
                indeg = [0] * n
                adj = [[] for _ in range(n)]
                for u, v in edges:
                    adj[u].append(v)
                    indeg[v] += 1
                q = deque(i for i in range(n) if indeg[i] == 0)
                order = []
                while q:
                    u = q.popleft()
                    order.append(u)
                    for v in adj[u]:
                        indeg[v] -= 1
                        if indeg[v] == 0:
                            q.append(v)
                return order or None
            """), "Reports a cycle only when no node is free; a cycle behind an "
                  "acyclic prefix returns a partial order.",
            witness=(3, [(0, 1), (1, 2), (2, 1)])),
        C("dedup_adjacency", "buggy", d("""
            from collections import deque
            def topo_sort(n, edges):
                indeg = [0] * n
                adj = [set() for _ in range(n)]
                for u, v in edges:
                    adj[u].add(v)
                    indeg[v] += 1
                q = deque(i for i in range(n) if indeg[i] == 0)
                order = []
                while q:
                    u = q.popleft()
                    order.append(u)
                    for v in sorted(adj[u]):
                        indeg[v] -= 1
                        if indeg[v] == 0:
                            q.append(v)
                return order if len(order) == n else None
            """), "Adjacency is a set but in-degree counts duplicates, so a repeated "
                  "edge leaves its target stuck and the DAG is reported as cyclic.",
            witness=(2, [(0, 1), (0, 1)])),
    ],
)

# ---------------------------------------------------------------------- rotate

_REF = d("""
def rotate(matrix):
    return [list(r) for r in zip(*matrix[::-1])]
""")
_ref_rot = load(_REF, "rotate")

ROTATE = Task(
    id="rotate",
    entry="rotate",
    spec="Return a new matrix equal to the square matrix rotated 90 degrees "
         "clockwise. Rows may be lists or tuples. Do not modify the input.",
    reference=_REF,
    visible=[(([[1, 2], [3, 4]],), [[3, 1], [4, 2]]), (([[1]],), [[1]])],
    hidden=[(([],), []),
            (([[1, 2, 3], [4, 5, 6], [7, 8, 9]],), [[7, 4, 1], [8, 5, 2], [9, 6, 3]])],
    check=lambda args, out: [list(r) for r in out] == _ref_rot(*args),
    gen=lambda r: ((lambda n: [[r.randint(0, 9) for _ in range(n)]
                               for _ in range(n)])(r.randint(0, 4)),),
    forbid_mutation=True,
    candidates=[
        C("index_math", "correct", d("""
            def rotate(matrix):
                n = len(matrix)
                return [[matrix[n - 1 - r][c] for r in range(n)] for c in range(n)]
            """), "out[c][r] = in[n-1-r][c]."),
        C("zip_tuples", "correct", d("""
            def rotate(matrix):
                return list(zip(*matrix[::-1]))
            """), "Rows come back as tuples, which the spec allows."),
        C("counterclockwise", "buggy", d("""
            def rotate(matrix):
                return [list(r) for r in zip(*matrix)][::-1]
            """), "Rotates the wrong way.", witness=([[1, 2], [3, 4]],)),
        C("in_place", "buggy", d("""
            def rotate(matrix):
                n = len(matrix)
                for i in range(n):
                    for j in range(i + 1, n):
                        matrix[i][j], matrix[j][i] = matrix[j][i], matrix[i][j]
                for row in matrix:
                    row.reverse()
                return matrix
            """), "Right answer, but rotates the caller's matrix in place.",
            witness=([[1, 2], [3, 4]],)),
    ],
)

# ---------------------------------------------------------------- roman_to_int

_ROMAN = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
          (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]


def _to_roman(n):
    out = []
    for v, s in _ROMAN:
        while n >= v:
            out.append(s)
            n -= v
    return "".join(out)


_REF = d("""
def roman_to_int(s):
    v = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    total = 0
    for i, c in enumerate(s):
        if i + 1 < len(s) and v[c] < v[s[i + 1]]:
            total -= v[c]
        else:
            total += v[c]
    return total
""")

ROMAN_TO_INT = Task(
    id="roman_to_int",
    entry="roman_to_int",
    spec="Convert a valid Roman numeral between 1 and 3999, written in standard "
         "subtractive notation (IV, IX, XL, XC, CD, CM), to an integer.",
    reference=_REF,
    visible=[(("III",), 3), (("IV",), 4)],
    hidden=[(("IX",), 9), (("LVIII",), 58), (("MCMXCIV",), 1994),
            (("MMMCMXCIX",), 3999)],
    # Ground truth comes from the independent int -> numeral direction.
    check=lambda args, out: type(out) is int and 1 <= out <= 3999
    and _to_roman(out) == args[0],
    gen=lambda r: (_to_roman(r.randint(1, 3999)),),
    candidates=[
        C("right_to_left", "correct", d("""
            def roman_to_int(s):
                v = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
                total, prev = 0, 0
                for c in reversed(s):
                    total += -v[c] if v[c] < prev else v[c]
                    prev = max(prev, v[c])
                return total
            """), "Right-to-left scan: subtract a symbol smaller than the largest "
                  "seen so far."),
        C("additive_only", "buggy", d("""
            def roman_to_int(s):
                v = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
                return sum(v[c] for c in s)
            """), "Ignores subtractive pairs.", witness=("IV",)),
        C("only_I_subtracts", "buggy", d("""
            def roman_to_int(s):
                v = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
                total, i = 0, 0
                while i < len(s):
                    if s[i] == "I" and i + 1 < len(s) and s[i + 1] in "VX":
                        total += v[s[i + 1]] - 1
                        i += 2
                    else:
                        total += v[s[i]]
                        i += 1
                return total
            """), "Handles IV/IX but not XL, XC, CD, CM.", witness=("XC",)),
        C("missing_CD", "buggy", d("""
            def roman_to_int(s):
                for a, b in (("CM", "DCCCC"), ("XC", "LXXXX"), ("XL", "XXXX"),
                             ("IX", "VIIII"), ("IV", "IIII")):
                    s = s.replace(a, b)
                v = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
                return sum(v[c] for c in s)
            """), "Expansion table forgets CD (400).", witness=("CD",)),
    ],
)

# --------------------------------------------------------------- shortest_path

_REF = d("""
from collections import deque
def shortest_path(grid):
    R, C = len(grid), len(grid[0])
    if grid[0][0] or grid[R - 1][C - 1]:
        return -1
    dist = {(0, 0): 1}
    q = deque([(0, 0)])
    while q:
        r, c = q.popleft()
        if (r, c) == (R - 1, C - 1):
            return dist[(r, c)]
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < R and 0 <= nc < C and not grid[nr][nc] and (nr, nc) not in dist:
                dist[(nr, nc)] = dist[(r, c)] + 1
                q.append((nr, nc))
    return -1
""")
_ref_sp = load(_REF, "shortest_path")


def _gen_grid(r):
    rows, cols = r.randint(1, 5), r.randint(1, 5)
    return ([[int(r.random() < 0.3) for _ in range(cols)] for _ in range(rows)],)


_MAZE = [[0, 0, 0, 0], [1, 1, 1, 0], [0, 0, 0, 0], [0, 1, 1, 1], [0, 0, 0, 0]]

SHORTEST_PATH = Task(
    id="shortest_path",
    entry="shortest_path",
    spec="grid is a non-empty list of equal-length rows of 0 (open) and 1 (wall). "
         "Return the number of cells on a shortest path from the top-left to the "
         "bottom-right cell, moving up/down/left/right through open cells and "
         "counting both ends. Return -1 if there is no path or either end is a "
         "wall.",
    reference=_REF,
    visible=[(([[0, 0], [0, 0]],), 3), (([[0, 1], [1, 0]],), -1)],
    hidden=[(([[0]],), 1), (([[0, 0, 0], [1, 1, 0], [0, 0, 0]],), 5),
            (([[0, 0, 0], [0, 1, 0], [0, 0, 0]],), 5), ((_MAZE,), 14)],
    check=lambda args, out: out == _ref_sp(*args),
    gen=_gen_grid,
    candidates=[
        C("bfs", "correct", d("""
            def shortest_path(grid):
                R, C = len(grid), len(grid[0])
                if grid[0][0] or grid[-1][-1]:
                    return -1
                frontier, seen, steps = [(0, 0)], {(0, 0)}, 1
                while frontier:
                    nxt = []
                    for r, c in frontier:
                        if (r, c) == (R - 1, C - 1):
                            return steps
                        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                            if 0 <= nr < R and 0 <= nc < C and not grid[nr][nc] \\
                                    and (nr, nc) not in seen:
                                seen.add((nr, nc))
                                nxt.append((nr, nc))
                    frontier, steps = nxt, steps + 1
                return -1
            """), "Level-by-level BFS."),
        C("start_wall_unchecked", "buggy", d("""
            from collections import deque
            def shortest_path(grid):
                R, C = len(grid), len(grid[0])
                dist = {(0, 0): 1}
                q = deque([(0, 0)])
                while q:
                    r, c = q.popleft()
                    if (r, c) == (R - 1, C - 1):
                        return dist[(r, c)]
                    for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                        if 0 <= nr < R and 0 <= nc < C and not grid[nr][nc] \\
                                and (nr, nc) not in dist:
                            dist[(nr, nc)] = dist[(r, c)] + 1
                            q.append((nr, nc))
                return -1
            """), "Never checks whether the start cell is a wall.",
            witness=([[1, 0], [0, 0]],)),
        C("dfs_first_path", "buggy", d("""
            def shortest_path(grid):
                R, C = len(grid), len(grid[0])
                if grid[0][0] or grid[R - 1][C - 1]:
                    return -1
                seen = set()
                def dfs(r, c, d):
                    if (r, c) == (R - 1, C - 1):
                        return d
                    seen.add((r, c))
                    for nr, nc in ((r, c + 1), (r + 1, c), (r, c - 1), (r - 1, c)):
                        if 0 <= nr < R and 0 <= nc < C and not grid[nr][nc] \\
                                and (nr, nc) not in seen:
                            res = dfs(nr, nc, d + 1)
                            if res != -1:
                                return res
                    return -1
                return dfs(0, 0, 1)
            """), "DFS returns the length of the first path it finds, not the "
                  "shortest.", witness=([[0, 0, 0], [0, 0, 0], [0, 0, 1], [0, 0, 0]],)),
    ],
)

TASKS = [TOPO_SORT, ROTATE, ROMAN_TO_INT, SHORTEST_PATH]
