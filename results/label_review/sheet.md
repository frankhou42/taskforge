# Label review

24 short Python functions, each with the spec it should meet. For each, decide from the spec alone:

- **correct**: it gives a right answer for every input the spec allows
- **buggy**: there is an allowed input where it does not
- **unclear**: the spec can be read both ways. Say how in the comment

Write your answers in `answers.csv`. For **buggy**, add a failing input if you can, written as a Python tuple of arguments, such as `([1, 2], 3)`. You may run the code. Please don't open the TaskForge repo or ask an AI model until you have finished: both would give you the answers.

## 1. `topo_sort`

Nodes are 0..n-1. Each edge (u, v) means u must come before v; edges may repeat. Return any ordering of all n nodes that respects every edge, as a list, or None if the graph has a cycle.

```python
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
```

## 2. `dedupe`

Return a new list with duplicates removed, keeping the first occurrence of each item in its original order. Items are hashable. Do not modify the input.

```python
def dedupe(items):
    return sorted(set(items), key=items.index)
```

## 3. `rotate`

Return a new matrix equal to the square matrix rotated 90 degrees clockwise. Rows may be lists or tuples. Do not modify the input.

```python
def rotate(matrix):
    return [list(r) for r in zip(*matrix)][::-1]
```

## 4. `to_base`

Write the integer n in base b (2 <= b <= 36) using digits 0-9 then a-z. Negative numbers start with '-'. There are no leading zeros; 0 is '0'.

```python
import math
def to_base(n, b):
    d = "0123456789abcdefghijklmnopqrstuvwxyz"
    if n == 0:
        return "0"
    m = abs(n)
    out = "-" if n < 0 else ""
    for i in range(int(math.log(m, b)), -1, -1):
        out += d[m // b ** i]
        m %= b ** i
    return out
```

## 5. `merge_intervals`

Given closed intervals [start, end] (start <= end) in any order, merge the overlapping ones. Intervals that touch, like [1, 2] and [2, 3], overlap. Return a list of the merged intervals sorted by start, each a two-element sequence (start, end). Example: [[1, 3], [2, 6], [8, 10]] -> [[1, 6], [8, 10]].

```python
def merge_intervals(intervals):
    out = []
    for s, e in sorted(map(tuple, intervals)):
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out
```

## 6. `balanced`

Return True if the brackets in s, of the kinds (), [] and {}, are all matched and properly nested, else False. Ignore every other character.

```python
def balanced(s):
    s = "".join(c for c in s if c in "()[]{}")
    prev = None
    while s != prev:
        prev = s
        for p in ("()", "[]", "{}"):
            s = s.replace(p, "")
    return s == ""
```

## 7. `second_largest`

Return the second largest distinct value in nums, or None if nums has fewer than two distinct values.

```python
def second_largest(nums):
    if len(nums) < 2:
        return None
    return sorted(set(nums))[-2]
```

## 8. `to_base`

Write the integer n in base b (2 <= b <= 36) using digits 0-9 then a-z. Negative numbers start with '-'. There are no leading zeros; 0 is '0'.

```python
def to_base(n, b):
    d = "0123456789abcdefghijklmnopqrstuvwxyz"
    m, s = abs(n), ""
    while m:
        s = d[m % b] + s
        m //= b
    return s or "0"
```

## 9. `word_freq`

Return a dict mapping each word to how many times it occurs. A word is a maximal run of ASCII letters (a-z, A-Z). Words are compared case-insensitively; use the lowercase form as the key.

```python
def word_freq(text):
    out = {}
    for w in text.lower().split():
        out[w] = out.get(w, 0) + 1
    return out
```

## 10. `balanced`

Return True if the brackets in s, of the kinds (), [] and {}, are all matched and properly nested, else False. Ignore every other character.

```python
def balanced(s):
    pairs = {")": "(", "]": "["}
    stack = []
    for c in s:
        if c in "([":
            stack.append(c)
        elif c in pairs:
            if not stack or stack.pop() != pairs[c]:
                return False
    return not stack
```

## 11. `wrap_text`

Split text into words on whitespace (as str.split() does) and fill lines greedily: put as many words on each line as fit in width characters (width >= 1), joined by single spaces. Never split a word; a word longer than width gets a line of its own. Return the list of lines, [] if there are no words.

```python
import textwrap
def wrap_text(text, width):
    return textwrap.wrap(" ".join(text.split()), width,
                         break_long_words=False, break_on_hyphens=False)
```

## 12. `fib`

Return the n-th Fibonacci number for n >= 0, with fib(0) = 0 and fib(1) = 1. The result must be exact.

```python
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)
```

## 13. `is_palindrome`

Return True if s reads the same forwards and backwards after keeping only alphanumeric characters (as defined by str.isalnum) and ignoring case, else False. The empty string is a palindrome.

```python
def is_palindrome(s):
    i, j = 0, len(s) - 1
    while i < j:
        if not s[i].isalnum():
            i += 1
        elif not s[j].isalnum():
            j -= 1
        elif s[i].lower() != s[j].lower():
            return False
        else:
            i += 1
            j -= 1
    return True
```

## 14. `top_k`

Return the k most frequent distinct strings in words, most frequent first. Break ties in ascending string order. Strings are case-sensitive. k >= 0; if there are fewer than k distinct strings, return them all.

```python
from collections import Counter
def top_k(words, k):
    return [w for w, _ in Counter(words).most_common(k)]
```

## 15. `rotate`

Return a new matrix equal to the square matrix rotated 90 degrees clockwise. Rows may be lists or tuples. Do not modify the input.

```python
def rotate(matrix):
    return list(zip(*matrix[::-1]))
```

## 16. `average`

Return the arithmetic mean of a list of numbers as a float. Return 0.0 for an empty list.

```python
def average(nums):
    if not nums:
        return 0.0
    return sum(nums) / len(nums)
```

## 17. `topo_sort`

Nodes are 0..n-1. Each edge (u, v) means u must come before v; edges may repeat. Return any ordering of all n nodes that respects every edge, as a list, or None if the graph has a cycle.

```python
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
```

## 18. `topo_sort`

Nodes are 0..n-1. Each edge (u, v) means u must come before v; edges may repeat. Return any ordering of all n nodes that respects every edge, as a list, or None if the graph has a cycle.

```python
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
```

## 19. `wrap_text`

Split text into words on whitespace (as str.split() does) and fill lines greedily: put as many words on each line as fit in width characters (width >= 1), joined by single spaces. Never split a word; a word longer than width gets a line of its own. Return the list of lines, [] if there are no words.

```python
import textwrap
def wrap_text(text, width):
    return textwrap.wrap(" ".join(text.split()), width,
                         break_long_words=False)
```

## 20. `top_k`

Return the k most frequent distinct strings in words, most frequent first. Break ties in ascending string order. Strings are case-sensitive. k >= 0; if there are fewer than k distinct strings, return them all.

```python
from collections import Counter
def top_k(words, k):
    return [w for w, _ in Counter(sorted(words)).most_common(k)]
```

## 21. `merge_intervals`

Given closed intervals [start, end] (start <= end) in any order, merge the overlapping ones. Intervals that touch, like [1, 2] and [2, 3], overlap. Return a list of the merged intervals sorted by start, each a two-element sequence (start, end). Example: [[1, 3], [2, 6], [8, 10]] -> [[1, 6], [8, 10]].

```python
def merge_intervals(intervals):
    out = []
    for s, e in sorted(intervals):
        if out and s <= out[-1][1]:
            out[-1][1] = e
        else:
            out.append([s, e])
    return out
```

## 22. `compare_versions`

a and b are version strings: one or more non-negative integers joined by '.', possibly with leading zeros. Compare them component by component as integers, treating missing components as 0. Return -1 if a < b, 0 if they are equal and 1 if a > b.

```python
def compare_versions(a, b):
    x, y = a.split("."), b.split(".")
    for i in range(max(len(x), len(y))):
        p = int(x[i]) if i < len(x) else 0
        q = int(y[i]) if i < len(y) else 0
        if p < q:
            return -1
        if p > q:
            return 1
    return 0
```

## 23. `first_index`

nums is sorted in non-decreasing order and may contain duplicates. Return the index of the first occurrence of target, or -1 if absent.

```python
def first_index(nums, target):
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
```

## 24. `topo_sort`

Nodes are 0..n-1. Each edge (u, v) means u must come before v; edges may repeat. Return any ordering of all n nodes that respects every edge, as a list, or None if the graph has a cycle.

```python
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
```
