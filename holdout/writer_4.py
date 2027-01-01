"""Four exact-arithmetic tasks for the private holdout."""
from calendar import monthrange
from fractions import Fraction
from functools import lru_cache
from math import gcd
from textwrap import dedent

from taskforge.core import Candidate, Task



REBATE_SPEC = (
    "allocate_rebate(total, weights) takes a total of absolute value at most "
    "10**24 and a list of at most 200 weights, each from 0 through 10**24. "
    "The total and each weight must have exact type int. "
    "A nonempty list must have a positive sum. An empty list is allowed only "
    "when total is zero and returns an empty list. Use exact arithmetic. "
    "Divide abs(total) in proportion to the weights: for each index, its quota "
    "is abs(total) times its weight divided by the sum of the weights. First "
    "assign the floor of each quota. Give one additional cent each to as many "
    "indices as needed to reach abs(total), in descending order of fractional "
    "part of quota, with lower original index first in a tie. Duplicate "
    "weights are separate entries. If total is negative, negate every "
    "allocation after distributing the extra cents. Return a list of ints in "
    "the original input order. Do not modify weights."
)

REBATE_REFERENCE = dedent("""
    def allocate_rebate(total, weights):
        if not weights:
            return []
        amount = abs(total)
        denominator = sum(weights)
        shares = []
        priority = []
        for index, weight in enumerate(weights):
            whole, residue = divmod(amount * weight, denominator)
            shares.append(whole)
            priority.append((-residue, index))
        priority.sort()
        for _, index in priority[:amount - sum(shares)]:
            shares[index] += 1
        if total < 0:
            shares = [-share for share in shares]
        return shares
""")


def check_rebate(args, out):
    total, weights = args
    if type(out) is not list or len(out) != len(weights):
        return False
    if any(type(share) is not int for share in out) or sum(out) != total:
        return False
    denominator = sum(weights)
    lowest_awarded = None
    highest_unawarded = None
    for index, (weight, share) in enumerate(zip(weights, out)):
        magnitude = -share if total < 0 else share
        quota = abs(total) * weight
        difference = magnitude * denominator - quota
        if not -denominator < difference < denominator:
            return False
        priority = (quota % denominator, -index)
        if difference > 0:
            if lowest_awarded is None or priority < lowest_awarded:
                lowest_awarded = priority
        elif highest_unawarded is None or priority > highest_unawarded:
            highest_unawarded = priority
    return (
        lowest_awarded is None
        or highest_unawarded is None
        or lowest_awarded > highest_unawarded
    )


def accepts_rebate(total, weights):
    return (
        type(total) is int
        and abs(total) <= 10**24
        and type(weights) is list
        and len(weights) <= 200
        and all(type(weight) is int and 0 <= weight <= 10**24 for weight in weights)
        and (any(weights) if weights else total == 0)
    )


def gen_rebate(r):
    size = r.randint(0, 35)
    if size == 0:
        return (0, [])
    scale = r.choice((4, 30, 1000, 10**22))
    weights = [0 if r.randrange(6) == 0 else r.randint(0, scale) for _ in range(size)]
    if not any(weights):
        weights[r.randrange(size)] = r.randint(1, scale)
    limit = r.choice((10, 200, scale))
    return (r.randint(-limit, limit), weights)


REBATE_VISIBLE = [((8, [2, 2, 1]), [3, 3, 2]), ((-5, [0, 1, 2]), [0, -2, -3])]
REBATE_HIDDEN = [
    ((0, []), []),
    ((0, [1, 0, 7]), [0, 0, 0]),
    ((3, [1, 1, 1, 1]), [1, 1, 1, 0]),
    ((11, [5, 0, 3, 2]), [6, 0, 3, 2]),
    ((-9, [3, 1, 2]), [-5, -1, -3]),
    ((12, [1, 2, 0, 3]), [2, 4, 0, 6]),
    ((2, [2, 5, 3]), [0, 1, 1]),
    ((10**21 + 1, [10**22 + 17, 10**22 + 17]), [5 * 10**20 + 1, 5 * 10**20]),
    ((7, [0, 5, 0]), [0, 7, 0]),
]
REBATE_FORBID_MUTATION = True



INK_SPEC = (
    "label_ink(lo, hi, width) takes three values of exact type int with "
    "-10**20 <= lo <= hi <= 10**20 and 1 <= width <= 24. Compute digit totals "
    "for one decimal label per integer from lo through hi, including both "
    "endpoints. Form each label's digits from the ordinary decimal "
    "representation of its absolute value (zero has one digit), adding "
    "leading zero digits until it has at least width digits. "
    "Do not truncate longer representations. A negative label's minus sign "
    "does not count. Return a tuple of ten ints, with element d giving the "
    "total number of occurrences of digit d over all labels, in order from "
    "digit 0 through digit 9. Repeated digits and digits in different labels "
    "count separately."
)

INK_REFERENCE = dedent("""
    def label_ink(lo, hi, width):
        def through(end):
            counts = [0] * 10
            if end < 0:
                return counts
            place = 1
            for column in range(max(width, len(str(end)))):
                cycles, tail = divmod(end + 1, 10 * place)
                for digit in range(10):
                    counts[digit] += cycles * place
                    counts[digit] += min(place, max(0, tail - digit * place))
                if column >= width:
                    counts[0] -= min(place, end + 1)
                place *= 10
            return counts

        if hi < 0:
            upper, lower = through(-lo), through(-hi - 1)
        elif lo >= 0:
            upper, lower = through(hi), through(lo - 1)
        else:
            upper, lower = through(-lo), through(0)
            upper = [a + b for a, b in zip(upper, through(hi))]
        return tuple(a - b for a, b in zip(upper, lower))
""")


def check_ink(args, out):
    if type(out) is not tuple or len(out) != 10 or any(type(value) is not int for value in out):
        return False
    lo, hi, width = args
    totals = [0] * 10
    ranges = []
    if lo < 0:
        ranges.append((max(1, -hi), -lo))
    if hi >= 0:
        ranges.append((max(0, lo), hi))
    for start, end in ranges:
        length = max(width, len(str(end)))
        lower = tuple(map(int, str(start).zfill(length)))
        upper = tuple(map(int, str(end).zfill(length)))

        @lru_cache(None)
        def visit(index, at_lower, at_upper, started):
            if index == length:
                return 1, (0,) * 10
            counts = [0] * 10
            labels = 0
            first = lower[index] if at_lower else 0
            last = upper[index] if at_upper else 9
            for digit in range(first, last + 1):
                printed = started or digit != 0 or length - index <= width
                suffixes, digits = visit(
                    index + 1,
                    at_lower and digit == first,
                    at_upper and digit == last,
                    printed,
                )
                labels += suffixes
                for value, count in enumerate(digits):
                    counts[value] += count
                if printed:
                    counts[digit] += suffixes
            return labels, tuple(counts)

        _, counts = visit(0, True, True, False)
        for digit, count in enumerate(counts):
            totals[digit] += count
    return out == tuple(totals)


def accepts_ink(lo, hi, width):
    return (
        type(lo) is int
        and type(hi) is int
        and type(width) is int
        and -10**20 <= lo <= hi <= 10**20
        and 1 <= width <= 24
    )


def gen_ink(r):
    scale = r.choice((9, 120, 2500, 10**8, 10**20))
    start = r.randint(-scale, scale)
    span = r.choice((0, r.randint(1, 50), r.randint(1, scale)))
    end = min(10**20, start + span)
    width = r.randint(1, r.choice((3, 6, 24)))
    return (start, end, width)


INK_VISIBLE = [
    ((-3, 1, 2), (6, 2, 1, 1, 0, 0, 0, 0, 0, 0)),
    ((13, 15, 1), (0, 3, 0, 1, 1, 1, 0, 0, 0, 0)),
]
INK_HIDDEN = [
    ((0, 0, 5), (5, 0, 0, 0, 0, 0, 0, 0, 0, 0)),
    ((-2, 2, 1), (1, 2, 2, 0, 0, 0, 0, 0, 0, 0)),
    ((-13, -9, 3), (7, 5, 1, 1, 0, 0, 0, 0, 0, 1)),
    ((8, 12, 1), (1, 4, 1, 0, 0, 0, 0, 0, 1, 1)),
    ((98, 102, 2), (4, 4, 1, 0, 0, 0, 0, 0, 1, 3)),
    ((3, 6, 4), (12, 0, 0, 1, 1, 1, 1, 0, 0, 0)),
    ((10**20 - 2, 10**20, 1), (20, 1, 0, 0, 0, 0, 0, 0, 1, 39)),
    ((-120, 8, 2), (41, 54, 24, 23, 23, 23, 23, 23, 23, 22)),
    ((1, 99, 2), (18, 20, 20, 20, 20, 20, 20, 20, 20, 20)),
]


ALLOCATE_REBATE = Task(
    id="allocate_rebate",
    entry="allocate_rebate",
    spec=REBATE_SPEC,
    reference=REBATE_REFERENCE,
    visible=REBATE_VISIBLE,
    hidden=REBATE_HIDDEN,
    check=check_rebate,
    gen=gen_rebate,
    accepts=accepts_rebate,
    forbid_mutation=REBATE_FORBID_MUTATION,
    candidates=[
        Candidate("quota_rank", "correct", dedent("""
            from fractions import Fraction
            from math import floor

            def allocate_rebate(total, weights):
                if not weights:
                    return []
                denominator = sum(weights)
                quotas = [Fraction(abs(total) * weight, denominator) for weight in weights]
                shares = [floor(quota) for quota in quotas]
                order = sorted(range(len(weights)), key=lambda i: shares[i] - quotas[i])
                for index in order[:abs(total) - sum(shares)]:
                    shares[index] += 1
                sign = -1 if total < 0 else 1
                return [sign * share for share in shares]
            """), "Orders exact fractional parts with a stable sort."),
        Candidate("residue_groups", "correct", dedent("""
            def allocate_rebate(total, weights):
                if not weights:
                    return []
                amount = abs(total)
                denominator = sum(weights)
                shares = []
                groups = {}
                for index, weight in enumerate(weights):
                    share, residue = divmod(amount * weight, denominator)
                    shares.append(share)
                    groups.setdefault(residue, []).append(index)
                spare = amount - sum(shares)
                for residue in sorted(groups, reverse=True):
                    if spare == 0:
                        break
                    group = groups[residue]
                    for index in group[:spare]:
                        shares[index] += 1
                    spare -= min(spare, len(group))
                return [-share for share in shares] if total < 0 else shares
            """), "Groups indices by residue and distributes cents one group at a time."),
        Candidate("priority_counts", "correct", dedent("""
            def allocate_rebate(total, weights):
                if not weights:
                    return []
                amount = abs(total)
                denominator = sum(weights)
                quotas = [divmod(amount * weight, denominator) for weight in weights]
                spare = amount - sum(share for share, _ in quotas)
                residues = [residue for _, residue in quotas]
                sign = -1 if total < 0 else 1
                result = []
                for index, (share, residue) in enumerate(quotas):
                    rank = sum(
                        value > residue or (value == residue and other < index)
                        for other, value in enumerate(residues)
                    )
                    result.append(sign * (share + (rank < spare)))
                return result
            """), "Counts higher-priority entries directly for each index."),
        Candidate("fractional_priority", "buggy", dedent("""
            def allocate_rebate(total, weights):
                if not weights:
                    return []
                amount = abs(total)
                denominator = sum(weights)
                numerators = [amount * weight for weight in weights]
                shares = [numerator // denominator for numerator in numerators]
                order = sorted(
                    range(len(weights)),
                    key=lambda i: numerators[i] / denominator - shares[i],
                    reverse=True,
                )
                for index in order[:amount - sum(shares)]:
                    shares[index] += 1
                return [-share for share in shares] if total < 0 else shares
            """), "Float quota calculation can turn distinct remainders into a tie.",
            witness=(1, [2**60, 2**60 + 1]), family="numeric"),
        Candidate("direct_recipient", "buggy", dedent("""
            def allocate_rebate(total, weights):
                if not weights:
                    return []
                if len(weights) == 1:
                    return total
                amount = abs(total)
                denominator = sum(weights)
                divisions = [divmod(amount * weight, denominator) for weight in weights]
                shares = [whole for whole, _ in divisions]
                order = sorted(range(len(shares)), key=lambda i: -divisions[i][1])
                for index in order[:amount - sum(shares)]:
                    shares[index] += 1
                sign = -1 if total < 0 else 1
                return [sign * share for share in shares]
            """), "The one-recipient fast path returns a scalar.",
            witness=(9, [4]), family="boundary"),
        Candidate("weight_priority", "buggy", dedent("""
            def allocate_rebate(total, weights):
                if not weights:
                    return []
                amount = abs(total)
                denominator = sum(weights)
                divisions = [divmod(amount * weight, denominator) for weight in weights]
                shares = [whole for whole, _ in divisions]
                order = sorted(
                    range(len(shares)), key=lambda i: (-divisions[i][1], -weights[i])
                )
                for index in order[:amount - sum(shares)]:
                    shares[index] += 1
                return [-share for share in shares] if total < 0 else shares
            """), "Breaks ties in fractional parts by weight before considering index.",
            witness=(2, [1, 3]), family="ordering"),
        Candidate("sorted_recipients", "buggy", dedent("""
            def allocate_rebate(total, weights):
                if not weights:
                    return []
                amount = abs(total)
                denominator = sum(weights)
                ordered = weights
                ordered.sort(reverse=True)
                quotients = [divmod(amount * weight, denominator) for weight in ordered]
                shares = [whole for whole, _ in quotients]
                order = sorted(range(len(shares)), key=lambda i: -quotients[i][1])
                for index in order[:amount - sum(shares)]:
                    shares[index] += 1
                return [-share for share in shares] if total < 0 else shares
            """), "Sorting the aliased list changes the input and loses the original positions.",
            witness=(2, [2, 5, 3]), family="mutation"),
        Candidate("rank_recipients", "buggy", dedent("""
            def allocate_rebate(total, weights):
                if not weights:
                    return []
                amount = abs(total)
                denominator = sum(weights)
                shares = [amount * weight // denominator for weight in weights]
                remaining = amount - sum(shares)
                order = sorted(range(len(weights)), key=weights.__getitem__, reverse=True)
                for index in order[:remaining]:
                    shares[index] += 1
                sign = -1 if total < 0 else 1
                return [sign * share for share in shares]
            """), "Uses each recipient's weight to rank extra cents, ignoring its fractional quota.",
            witness=(2, [2, 5, 3]), family="algorithm"),
    ],
)


LABEL_INK = Task(
    id="label_ink",
    entry="label_ink",
    spec=INK_SPEC,
    reference=INK_REFERENCE,
    visible=INK_VISIBLE,
    hidden=INK_HIDDEN,
    check=check_ink,
    gen=gen_ink,
    accepts=accepts_ink,
    candidates=[
        Candidate("column_cycles", "correct", dedent("""
            def label_ink(lo, hi, width):
                def prefix(n):
                    counts = [0] * 10
                    if n < 0:
                        return counts
                    minimum = 10 ** (width - 1)
                    place = 1
                    while place <= max(n, minimum):
                        blocks, digit = divmod(n // place, 10)
                        tail = n % place + 1
                        for value in range(10):
                            counts[value] += blocks * place
                            if value < digit:
                                counts[value] += place
                            elif value == digit:
                                counts[value] += tail
                        if place > minimum:
                            counts[0] -= place
                        place *= 10
                    return counts

                result = [0] * 10
                magnitudes = ((max(1, -hi), -lo), (max(0, lo), hi))
                for first, last in magnitudes:
                    if first <= last:
                        result = [a + b - c for a, b, c in zip(result, prefix(last), prefix(first - 1))]
                return tuple(result)
            """), "Counts complete column cycles and their final partial cycles."),
        Candidate("aligned_blocks", "correct", dedent("""
            def label_ink(lo, hi, width):
                totals = [0] * 10
                for start, end in ((max(1, -hi), -lo), (max(0, lo), hi)):
                    while start <= end:
                        columns = max(width, len(str(start)))
                        stop = min(end, 10**columns - 1)
                        size, free = 1, 0
                        while start % (size * 10) == 0 and start + size * 10 - 1 <= stop:
                            size *= 10
                            free += 1
                        fixed = columns - free
                        if fixed:
                            for digit in str(start // size).zfill(fixed):
                                totals[int(digit)] += size
                        for digit in range(10):
                            totals[digit] += free * (size // 10)
                        start += size
                return tuple(totals)
            """), "Partitions magnitudes into aligned blocks with a fixed printed prefix."),
        Candidate("prefix_states", "correct", dedent("""
            def label_ink(lo, hi, width):
                def prefix(n):
                    if n < 0:
                        return [0] * 10
                    digits = str(n).zfill(width)
                    states = {(True, False): (1, [0] * 10)}
                    for index, char in enumerate(digits):
                        limit = int(char)
                        next_states = {}
                        for (tight, started), (paths, counts) in states.items():
                            for digit in range((limit if tight else 9) + 1):
                                printed = started or digit != 0 or len(digits) - index <= width
                                key = (tight and digit == limit, printed)
                                prior, tally = next_states.get(key, (0, [0] * 10))
                                for value, count in enumerate(counts):
                                    tally[value] += count
                                if printed:
                                    tally[digit] += paths
                                next_states[key] = (prior + paths, tally)
                        states = next_states
                    return [sum(counts[d] for _, counts in states.values()) for d in range(10)]

                result = [0] * 10
                for first, last in ((max(1, -hi), -lo), (max(0, lo), hi)):
                    if first <= last:
                        for digit, (right, left) in enumerate(zip(prefix(last), prefix(first - 1))):
                            result[digit] += right - left
                return tuple(result)
            """), "Extends bounded prefixes while keeping path counts and digit tallies."),
        Candidate("signed_sections", "buggy", dedent("""
            def label_ink(lo, hi, width):
                def prefix(n):
                    counts = [0] * 10
                    if n < 0:
                        return counts
                    for column in range(max(width, len(str(n)))):
                        step = 10**column
                        full, tail = divmod(n + 1, step * 10)
                        for digit in range(10):
                            counts[digit] += full * step + min(step, max(0, tail - digit * step))
                        if column >= width:
                            counts[0] -= step
                    return counts

                result = [0] * 10
                ranges = []
                if lo < 0:
                    ranges.append((max(1, -hi), -lo))
                if hi > 0 or lo >= 0:
                    ranges.append((max(0, lo), hi))
                for start, end in ranges:
                    result = [a + b - c for a, b, c in zip(result, prefix(end), prefix(start - 1))]
                return tuple(result)
            """), "Omits the zero label when a negative-start range ends at zero.",
            witness=(-1, 0, 2), family="boundary"),
        Candidate("print_columns", "buggy", dedent("""
            def label_ink(lo, hi, width):
                def prefix(n):
                    counts = [0] * 10
                    if n < 0:
                        return counts
                    place = 1
                    for column in range(21):
                        if column >= width and place > n:
                            break
                        cycles, remainder = divmod(n + 1, 10 * place)
                        for digit in range(10):
                            counts[digit] += cycles * place
                            counts[digit] += min(place, max(0, remainder - digit * place))
                        if column >= width:
                            counts[0] -= place
                        place *= 10
                    return counts

                result = [0] * 10
                for start, stop in ((max(1, -hi), -lo), (max(0, lo), hi)):
                    if start <= stop:
                        for digit, (a, b) in enumerate(zip(prefix(stop), prefix(start - 1))):
                            result[digit] += a - b
                return tuple(result)
            """), "Processes at most 21 columns, even for a larger minimum width.",
            witness=(5, 5, 24), family="partial"),
        Candidate("paired_ranges", "buggy", dedent("""
            def label_ink(lo, hi, width):
                def prefix(n):
                    counts = [0] * 10
                    if n < 0:
                        return counts
                    for column in range(max(width, len(str(n)))):
                        place = 10**column
                        full, last = divmod(n + 1, place * 10)
                        for digit in range(10):
                            counts[digit] += full * place + min(place, max(0, last - digit * place))
                        if column >= width:
                            counts[0] -= place
                    return counts

                if hi < 0:
                    return tuple(x - y for x, y in zip(prefix(-lo), prefix(-hi - 1)))
                if lo >= 0:
                    return tuple(x - y for x, y in zip(prefix(hi), prefix(lo - 1)))
                shared = prefix(hi)
                result = [2 * count for count in shared]
                result[0] -= width
                if -lo > hi:
                    result = [a + b - c for a, b, c in zip(result, prefix(-lo), shared)]
                return tuple(result)
            """), "Assumes the negative magnitude range contains the entire positive range across zero.",
            witness=(-1, 3, 1), family="algorithm"),
        Candidate("label_columns", "buggy", dedent("""
            def label_ink(lo, hi, width):
                columns = max(width, len(str(max(abs(lo), abs(hi)))))
                result = [0] * 10
                for start, stop in ((max(1, -hi), -lo), (max(0, lo), hi)):
                    if start > stop:
                        continue
                    for column in range(columns):
                        place = 10**column
                        end_blocks, end_tail = divmod(stop + 1, 10 * place)
                        start_blocks, start_tail = divmod(start, 10 * place)
                        for digit in range(10):
                            offset = digit * place
                            result[digit] += (end_blocks - start_blocks) * place
                            result[digit] += min(place, max(0, end_tail - offset))
                            result[digit] -= min(place, max(0, start_tail - offset))
                return tuple(result)
            """), "Pads every label to the widest label in the interval.",
            witness=(8, 12, 1), family="partial"),
        Candidate("column_quotients", "buggy", dedent("""
            def label_ink(lo, hi, width):
                def prefix(n):
                    counts = [0] * 10
                    if n < 0:
                        return counts
                    for column in range(max(width, len(str(n)))):
                        place = 10**column
                        cycle = 10 * place
                        full = int((n + 1) / cycle)
                        tail = (n + 1) % cycle
                        for digit in range(10):
                            counts[digit] += full * place + min(place, max(0, tail - digit * place))
                        if column >= width:
                            counts[0] -= place
                    return counts

                result = [0] * 10
                for start, end in ((max(1, -hi), -lo), (max(0, lo), hi)):
                    if start <= end:
                        result = [a + b - c for a, b, c in zip(result, prefix(end), prefix(start - 1))]
                return tuple(result)
            """), "Float division can round to a different complete-cycle count.",
            witness=(10**20 - 2, 10**20, 1), family="numeric"),
    ],
)




MARKER_SPEC = (
    "marker_weekdays(start_year, start_month, end_year, end_month, stride, day) "
    "takes six values of exact type int. Both years are from -10**12 through "
    "10**12, both months are from 1 (January) through 12 (December), and the "
    "end year and month must be the same as or later than the start year and "
    "month. The stride "
    "is from 1 through 12000 months and day is from 1 through 31. Visit the "
    "start month and every stride-th month after it, stopping before the "
    "first visit that would be later than the end month. Visit the end month "
    "only if it is on that schedule. In each visited month, mark day of that "
    "month, or its last day if it has fewer than day days. Use the Gregorian "
    "calendar for all years including year 0 and negative years. A year is "
    "leap if divisible by 4 and either not divisible by 100 or divisible by "
    "400. January 1 of year 1 is Monday and weekdays run continuously in both "
    "directions from that date. Return a tuple of seven ints giving the counts "
    "of marked dates on Monday through Sunday, in that order."
)

MARKER_REFERENCE = dedent("""
    from math import gcd

    def marker_weekdays(start_year, start_month, end_year, end_month, stride, day):
        month_lengths = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
        start = start_year * 12 + start_month - 1
        end = end_year * 12 + end_month - 1
        visits = (end - start) // stride + 1
        period = 4800 // gcd(4800, stride)
        repetitions, tail = divmod(visits, period)
        counts = [0] * 7
        for offset in range(min(visits, period)):
            year, month = divmod(start + offset * stride, 12)
            prior_year = year - 1
            leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
            elapsed = 365 * prior_year + prior_year // 4 - prior_year // 100 + prior_year // 400
            elapsed += sum(month_lengths[:month]) + (leap and month > 1)
            clipped = min(day, month_lengths[month] + (leap and month == 1))
            counts[(elapsed + clipped - 1) % 7] += repetitions + (offset < tail)
        return tuple(counts)
""")


def check_marker(args, out):
    if type(out) is not tuple or len(out) != 7 or any(type(count) is not int for count in out):
        return False
    start_year, start_month, end_year, end_month, stride, day = args
    start = 12 * start_year + start_month - 1
    end = 12 * end_year + end_month - 1
    visits = (end - start) // stride + 1
    counts = [0] * 7
    if visits <= 64:
        for index in range(start, end + 1, stride):
            year, month = divmod(index, 12)
            weekday, length = monthrange(400 + year % 400, month + 1)
            counts[(weekday + min(day, length) - 1) % 7] += 1
    else:
        divisor = gcd(stride, 4800)
        period = 4800 // divisor
        inverse = pow(stride // divisor, -1, period)
        for index in range(start % divisor, 4800, divisor):
            offset = ((index - start) // divisor * inverse) % period
            multiplicity = (visits + period - 1 - offset) // period
            year, month = divmod(index, 12)
            weekday, length = monthrange(year + 400, month + 1)
            counts[(weekday + min(day, length) - 1) % 7] += multiplicity
    return out == tuple(counts)


def accepts_marker(start_year, start_month, end_year, end_month, stride, day):
    return (
        all(type(value) is int for value in (start_year, start_month, end_year, end_month, stride, day))
        and -10**12 <= start_year <= 10**12
        and -10**12 <= end_year <= 10**12
        and 1 <= start_month <= 12
        and 1 <= end_month <= 12
        and (start_year, start_month) <= (end_year, end_month)
        and 1 <= stride <= 12000
        and 1 <= day <= 31
    )


def gen_marker(r):
    year = r.choice((0, 1500, 1900, 2000, 2025, r.randint(-10**8, 10**8)))
    year += r.randint(-5, 5)
    month = r.randint(1, 12)
    stride = r.choice((1, 2, 3, 12, r.randint(1, 53), r.randint(4000, 12000)))
    span = r.choice((0, r.randint(1, 36), r.randint(36, 360), r.randint(4800, 25000)))
    end_year, end_month = divmod(12 * year + month - 1 + span, 12)
    day = r.choice((r.randint(1, 31), 28, 29, 30, 31))
    return (year, month, end_year, end_month + 1, stride, day)


MARKER_VISIBLE = [
    ((2025, 2, 2025, 6, 2, 31), (1, 0, 1, 0, 1, 0, 0)),
    ((2023, 12, 2024, 1, 3, 15), (0, 0, 0, 0, 1, 0, 0)),
]
MARKER_HIDDEN = [
    ((1, 1, 1, 1, 1, 1), (1, 0, 0, 0, 0, 0, 0)),
    ((2023, 2, 2024, 2, 1, 31), (1, 2, 2, 3, 2, 1, 2)),
    ((1900, 2, 1900, 3, 1, 30), (0, 0, 1, 0, 1, 0, 0)),
    ((2000, 2, 2000, 8, 2, 31), (0, 1, 0, 1, 1, 0, 1)),
    ((-2, 11, 1, 2, 3, 29), (2, 2, 2, 0, 0, 1, 3)),
    ((1, 1, 400, 12, 1, 15), (684, 687, 685, 685, 687, 684, 688)),
    (
        (-10**12, 11, 10**12, 3, 7, 28),
        (490714285711, 489285714285, 489285714286, 490714285717,
         488571428570, 491428571434, 488571428568),
    ),
    ((2026, 7, 2027, 1, 4, 1), (0, 0, 1, 0, 0, 0, 1)),
    ((100, 4, 2200, 5, 7200, 30), (2, 0, 0, 0, 2, 0, 0)),
]



TICK_SPEC = (
    "nearest_tick(numerator, divisor, grids) takes a numerator of absolute "
    "value at most 10**24, a divisor from 1 through 10**24, and a list of "
    "at most 200 grid denominators, each from 1 through 10**12. The numerator, "
    "divisor, and each grid denominator must have exact type int. The target "
    "is the exact fraction numerator / divisor. A denominator g offers every "
    "mark k / g for integer k, including negative marks and zero. Choose the "
    "mark closest to the target by absolute distance. In a distance tie, "
    "choose the smaller rational value. If that value is offered by more "
    "than one list entry, use the first such entry, including when "
    "denominators repeat. Return a pair (k, g) as a tuple of two ints using "
    "the chosen entry's original denominator. Do not reduce the pair. If "
    "grids is empty, return None. Do not modify grids."
)

TICK_REFERENCE = dedent("""
    from fractions import Fraction

    def nearest_tick(numerator, divisor, grids):
        if not grids:
            return None
        target = Fraction(numerator, divisor)
        best_key = None
        best_pair = None
        for grid in grids:
            count, remainder = divmod(numerator * grid, divisor)
            if 2 * remainder > divisor:
                count += 1
            value = Fraction(count, grid)
            key = (abs(value - target), value)
            if best_key is None or key < best_key:
                best_key = key
                best_pair = (count, grid)
        return best_pair
""")


def check_tick(args, out):
    numerator, divisor, grids = args
    if not grids:
        return out is None
    if type(out) is not tuple or len(out) != 2 or any(type(value) is not int for value in out):
        return False
    ticks, grid = out
    if grid not in grids:
        return False
    target = Fraction(numerator, divisor)
    mark = Fraction(ticks, grid)
    key = (abs(mark - target), mark, grids.index(grid))
    for index, denominator in enumerate(grids):
        floor = numerator * denominator // divisor
        for rival_ticks in (floor, floor + 1):
            rival = Fraction(rival_ticks, denominator)
            if (abs(rival - target), rival, index) < key:
                return False
    return True


def accepts_tick(numerator, divisor, grids):
    return (
        type(numerator) is int
        and abs(numerator) <= 10**24
        and type(divisor) is int
        and 1 <= divisor <= 10**24
        and type(grids) is list
        and len(grids) <= 200
        and all(type(grid) is int and 1 <= grid <= 10**12 for grid in grids)
    )


def gen_tick(r):
    scale = r.choice((8, 100, 10**6, 10**24))
    numerator = r.randint(-scale, scale)
    divisor = r.choice((1, 2, r.randint(1, 30), r.randint(1, scale)))
    limit = r.choice((7, 36, 1000, 10**12))
    grids = [r.randint(1, limit) for _ in range(r.randint(0, 27))]
    return (numerator, divisor, grids)


TICK_VISIBLE = [
    ((4, 5, [2, 3]), (2, 3)),
    ((-7, 4, [8, 4]), (-14, 8)),
]
TICK_HIDDEN = [
    ((0, 17, [9, 2, 9]), (0, 9)),
    ((9, 4, []), None),
    ((7, 6, [2, 3, 6]), (7, 6)),
    ((1, 2, [1]), (0, 1)),
    ((-1, 2, [1, 3]), (-2, 3)),
    ((5, 12, [2, 3]), (1, 3)),
    ((11, 6, [3, 6, 12]), (11, 6)),
    ((10**24 - 1, 10**24, [10**12 - 1, 10**12]), (10**12 - 1, 10**12 - 1)),
    ((2**60 + 3, 4, [5, 3, 4]), (2**60 + 3, 4)),
]
TICK_FORBID_MUTATION = True


MARKER_WEEKDAYS = Task(
    id="marker_weekdays",
    entry="marker_weekdays",
    spec=MARKER_SPEC,
    reference=MARKER_REFERENCE,
    visible=MARKER_VISIBLE,
    hidden=MARKER_HIDDEN,
    check=check_marker,
    gen=gen_marker,
    accepts=accepts_marker,
    candidates=[
        Candidate("orbit_counts", "correct", dedent("""
            from datetime import date, timedelta

            def marker_weekdays(start_year, start_month, end_year, end_month, stride, day):
                start = 12 * start_year + start_month - 1
                stop = 12 * end_year + end_month - 1
                visits = (stop - start) // stride + 1
                counts = [0] * 7
                sequence = []
                first = start % 4800
                slot = first
                while len(sequence) < visits:
                    year, month = divmod(slot, 12)
                    begin = date(2000 + year, month + 1, 1)
                    following = date(2000 + (slot + 1) // 12, (slot + 1) % 12 + 1, 1)
                    marked = begin + timedelta(days=min(day, (following - begin).days) - 1)
                    sequence.append(marked.weekday())
                    slot = (slot + stride) % 4800
                    if slot == first:
                        break
                turns, tail = divmod(visits, len(sequence))
                for offset, weekday in enumerate(sequence):
                    counts[weekday] += turns + (offset < tail)
                return tuple(counts)
            """), "Follows canonical months until the visits end or their state repeats."),
        Candidate("phase_weights", "correct", dedent("""
            from math import gcd

            def marker_weekdays(start_year, start_month, end_year, end_month, stride, day):
                first = 12 * start_year + start_month - 1
                last = 12 * end_year + end_month - 1
                visits = (last - first) // stride + 1
                factor = gcd(stride, 4800)
                period = 4800 // factor
                multiplier = pow(stride // factor, -1, period)
                weekday = 5
                counts = [0] * 7
                for year in range(400):
                    leap = year % 4 == 0 and (year % 100 != 0 or year == 0)
                    lengths = (31, 28 + leap, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
                    for month, length in enumerate(lengths):
                        gap = 12 * year + month - first
                        if gap % factor == 0:
                            offset = (gap // factor * multiplier) % period
                            hits = (visits - 1 - offset) // period + 1
                            counts[(weekday + min(day, length) - 1) % 7] += hits
                        weekday = (weekday + length) % 7
                return tuple(counts)
            """), "Walks the Gregorian cycle and solves for visit multiplicity at each month."),
        Candidate("month_streams", "correct", dedent("""
            from calendar import monthrange
            from math import gcd

            def marker_weekdays(start_year, start_month, end_year, end_month, stride, day):
                start = 12 * start_year + start_month - 1
                end = 12 * end_year + end_month - 1
                visit_count = (end - start) // stride + 1
                streams = 12 // gcd(stride, 12)
                year_step = streams * stride // 12
                period = 400 // gcd(year_step, 400)
                totals = [0] * 7
                for offset in range(min(visit_count, streams)):
                    year, month = divmod(start + offset * stride, 12)
                    size = (visit_count - 1 - offset) // streams + 1
                    cycles, tail = divmod(size, period)
                    for index in range(min(size, period)):
                        phase = (year + index * year_step) % 400
                        weekday, length = monthrange(2000 + phase, month + 1)
                        totals[(weekday + min(day, length) - 1) % 7] += cycles + (index < tail)
                return tuple(totals)
            """), "Splits the schedule into single-month-of-year streams with their own year periods."),
        Candidate("phase_advance", "buggy", dedent("""
            from calendar import monthrange
            from math import gcd

            def marker_weekdays(start_year, start_month, end_year, end_month, stride, day):
                start = 12 * start_year + start_month - 1
                end = 12 * end_year + end_month - 1
                count = (end - start) // stride + 1
                jump = stride % 4800
                period = 4800 // gcd(4800, jump)
                cycles, tail = divmod(count, period)
                counts = [0] * 7
                for offset in range(min(count, period)):
                    year, month = divmod((start + offset * jump) % 4800, 12)
                    weekday, length = monthrange(400 + year, month + 1)
                    weight = cycles + (offset < tail) if jump else 1
                    counts[(weekday + min(day, length) - 1) % 7] += weight
                return tuple(counts)
            """), "Counts a stationary phase once even when the schedule revisits it.",
            witness=(1, 1, 801, 1, 4800, 1), family="algorithm"),
        Candidate("calendar_recurrence", "buggy", dedent("""
            from calendar import monthrange
            from math import gcd

            def marker_weekdays(start_year, start_month, end_year, end_month, stride, day):
                start = 12 * start_year + start_month - 1
                end = 12 * end_year + end_month - 1
                visits = (end - start) // stride + 1
                if stride % 12 == 0:
                    period = 28 // gcd(28, stride // 12)
                else:
                    period = 4800 // gcd(4800, stride)
                cycles, tail = divmod(visits, period)
                counts = [0] * 7
                for offset in range(min(visits, period)):
                    year, month = divmod(start + offset * stride, 12)
                    weekday, length = monthrange(2000 + year % 400, month + 1)
                    counts[(weekday + min(day, length) - 1) % 7] += cycles + (offset < tail)
                return tuple(counts)
            """), "Uses a 28-year calendar repetition for whole-year strides across Gregorian century exceptions.",
            witness=(2080, 1, 2110, 1, 12, 1), family="numeric"),
        Candidate("single_marker", "buggy", dedent("""
            from calendar import monthrange
            from math import gcd

            def marker_weekdays(start_year, start_month, end_year, end_month, stride, day):
                start = 12 * start_year + start_month - 1
                end = 12 * end_year + end_month - 1
                visits = (end - start) // stride + 1
                counts = [0] * 7
                if visits == 1:
                    weekday, _ = monthrange(2000 + start_year % 400, start_month)
                    counts[(weekday + day - 1) % 7] = 1
                    return tuple(counts)
                period = 4800 // gcd(4800, stride)
                cycles, tail = divmod(visits, period)
                for offset in range(min(visits, period)):
                    year, month = divmod(start + offset * stride, 12)
                    weekday, length = monthrange(2000 + year % 400, month + 1)
                    counts[(weekday + min(day, length) - 1) % 7] += cycles + (offset < tail)
                return tuple(counts)
            """), "The single-visit path lets a day beyond the end of the month spill into the next month.",
            witness=(2023, 2, 2023, 2, 1, 31), family="boundary"),
        Candidate("iso_buckets", "buggy", dedent("""
            from calendar import monthrange
            from datetime import date
            from math import gcd

            def marker_weekdays(start_year, start_month, end_year, end_month, stride, day):
                start = 12 * start_year + start_month - 1
                end = 12 * end_year + end_month - 1
                visits = (end - start) // stride + 1
                period = 4800 // gcd(4800, stride)
                cycles, tail = divmod(visits, period)
                counts = [0] * 7
                for offset in range(min(visits, period)):
                    year, month = divmod(start + offset * stride, 12)
                    year = 2000 + year % 400
                    _, length = monthrange(year, month + 1)
                    weekday = date(year, month + 1, min(day, length)).isoweekday()
                    counts[weekday % 7] += cycles + (offset < tail)
                return tuple(counts)
            """), "Uses Sunday as bucket zero because ISO weekdays number Sunday as seven.",
            witness=(1, 1, 1, 1, 1, 1), family="ordering"),
        Candidate("rolling_marker", "buggy", dedent("""
            from calendar import monthrange
            from math import gcd

            def marker_weekdays(start_year, start_month, end_year, end_month, stride, day):
                start = 12 * start_year + start_month - 1
                end = 12 * end_year + end_month - 1
                visits = (end - start) // stride + 1
                period = 4800 // gcd(4800, stride)
                cycles, tail = divmod(visits, period)
                counts = [0] * 7
                for offset in range(min(visits, period)):
                    year, month = divmod(start + offset * stride, 12)
                    weekday, length = monthrange(400 + year % 400, month + 1)
                    day = min(day, length)
                    counts[(weekday + day - 1) % 7] += cycles + (offset < tail)
                return tuple(counts)
            """), "A clipped day carries into later months instead of recalculating from the requested day.",
            witness=(1900, 2, 1900, 3, 1, 30), family="algorithm"),
    ],
)


NEAREST_TICK = Task(
    id="nearest_tick",
    entry="nearest_tick",
    spec=TICK_SPEC,
    reference=TICK_REFERENCE,
    visible=TICK_VISIBLE,
    hidden=TICK_HIDDEN,
    check=check_tick,
    gen=gen_tick,
    accepts=accepts_tick,
    forbid_mutation=TICK_FORBID_MUTATION,
    candidates=[
        Candidate("adjacent_marks", "correct", dedent("""
            from fractions import Fraction

            def nearest_tick(numerator, divisor, grids):
                target = Fraction(numerator, divisor)

                def key(pair):
                    ticks, grid = pair
                    point = Fraction(ticks, grid)
                    return abs(point - target), point

                neighbors = (
                    (floor + offset, grid)
                    for grid in grids
                    for floor in (numerator * grid // divisor,)
                    for offset in (0, 1)
                )
                return min(neighbors, key=key, default=None)
            """), "Compares both neighboring marks for each denominator using exact fractions."),
        Candidate("cross_products", "correct", dedent("""
            def nearest_tick(numerator, divisor, grids):
                best = None
                for grid in grids:
                    ticks, residue = divmod(numerator * grid, divisor)
                    if residue * 2 > divisor:
                        ticks += 1
                    error = abs(ticks * divisor - numerator * grid)
                    if best is None:
                        best = (ticks, grid, error)
                        continue
                    best_ticks, best_grid, best_error = best
                    rank = (error * best_grid, ticks * best_grid)
                    best_rank = (best_error * grid, best_ticks * grid)
                    if rank < best_rank:
                        best = (ticks, grid, error)
                return best[:2] if best is not None else None
            """), "Ranks per-grid nearest marks by exact cross products."),
        Candidate("common_lattice", "correct", dedent("""
            from math import lcm

            def nearest_tick(numerator, divisor, grids):
                if not grids:
                    return None
                scale = lcm(*grids)
                target = numerator * scale
                best_pair = None
                best_key = None
                for grid in grids:
                    step = scale // grid * divisor
                    count = (2 * target + step - 1) // (2 * step)
                    point = count * step
                    key = (abs(point - target), point)
                    if best_key is None or key < best_key:
                        best_pair = (count, grid)
                        best_key = key
                return best_pair
            """), "Scales all marks and the target to a common integer lattice."),
        Candidate("tick_tiebreak", "buggy", dedent("""
            from fractions import Fraction

            def nearest_tick(numerator, divisor, grids):
                target = Fraction(numerator, divisor)
                best_key = None
                best = None
                for grid in grids:
                    lower = numerator * grid // divisor
                    for ticks in (lower, lower + 1):
                        point = Fraction(ticks, grid)
                        key = (abs(point - target), point, ticks)
                        if best_key is None or key < best_key:
                            best_key = key
                            best = (ticks, grid)
                return best
            """), "Uses the tick count in a tie between representations of the same mark.",
            witness=(1, 2, [4, 2]), family="ordering"),
        Candidate("point_tiebreak", "buggy", dedent("""
            def nearest_tick(numerator, divisor, grids):
                best = None
                for grid in grids:
                    ticks, remainder = divmod(numerator * grid, divisor)
                    if 2 * remainder > divisor:
                        ticks += 1
                    error = abs(ticks * divisor - numerator * grid)
                    if best is None:
                        best = (ticks, grid, error)
                        continue
                    prior_ticks, prior_grid, prior_error = best
                    distance = error * prior_grid
                    prior_distance = prior_error * grid
                    if distance < prior_distance or (
                        distance == prior_distance and ticks / grid < prior_ticks / prior_grid
                    ):
                        best = (ticks, grid, error)
                return None if best is None else best[:2]
            """), "Compares equally distant marks as floats, which can collapse distinct marks.",
            witness=(12 * 2**60 + 5, 12, [2, 3]), family="numeric"),
        Candidate("rounded_marks", "buggy", dedent("""
            from fractions import Fraction

            def nearest_tick(numerator, divisor, grids):
                target = Fraction(numerator, divisor)
                best_key = None
                best = None
                for grid in grids:
                    ticks = round(target * grid)
                    mark = Fraction(ticks, grid)
                    key = (abs(mark - target), mark)
                    if best_key is None or key < best_key:
                        best_key = key
                        best = (ticks, grid)
                return best
            """), "At an exact half tick, rounds to an even tick instead of the smaller mark.",
            witness=(3, 2, [1]), family="boundary"),
        Candidate("tick_residuals", "buggy", dedent("""
            from fractions import Fraction

            def nearest_tick(numerator, divisor, grids):
                best_key = None
                best = None
                for grid in grids:
                    ticks, remainder = divmod(numerator * grid, divisor)
                    if 2 * remainder > divisor:
                        ticks += 1
                    error = abs(numerator * grid - ticks * divisor)
                    key = (error, Fraction(ticks, grid))
                    if best_key is None or key < best_key:
                        best_key = key
                        best = (ticks, grid)
                return best
            """), "Compares unscaled tick residuals across grids with different spacing.",
            witness=(5, 12, [2, 3]), family="algorithm"),
        Candidate("grid_iteration", "buggy", dedent("""
            from fractions import Fraction

            def nearest_tick(numerator, divisor, grids):
                target = Fraction(numerator, divisor)
                grids.sort()
                best_key = None
                best_pair = None
                for grid in grids:
                    ticks, residue = divmod(numerator * grid, divisor)
                    if 2 * residue > divisor:
                        ticks += 1
                    mark = Fraction(ticks, grid)
                    key = (abs(target - mark), mark)
                    if best_key is None or key < best_key:
                        best_key = key
                        best_pair = (ticks, grid)
                return best_pair
            """), "Sorts the input grid list and changes which grid takes precedence.",
            witness=(1, 2, [4, 2]), family="mutation"),
    ],
)


TASKS = [ALLOCATE_REBATE, LABEL_INK, MARKER_WEEKDAYS, NEAREST_TICK]
