from textwrap import dedent

from taskforge.core import Candidate, Task


INK_SPEC = """Implement ink_escrow(initial, events), a ledger for shared ink.
initial is an int from 0 through 2**60. events is a list of at most 240
three-element tuples (operation, name, amount). The operation is one of
"adjust", "hold", "use", and "release". For "adjust", name is None and amount
is an int in [-2**60, 2**60]. For the other operations, name is a str of
length 0 through 24 and amount is an int in [1, 2**60]. These are exact
Python types, so bool is not an int here. Operation and hold names are
case-sensitive and whitespace is significant. The empty hold name is valid.

Start with initial units of free ink and no holds. Apply every event in
list order, including repeated events. "adjust" adds the signed amount to
the free ink, stopping at zero if the result would be negative. It does
not affect held ink. A zero adjustment has no effect. "hold" creates a
hold of exactly amount units and deducts them from free ink if the name
has no active hold and enough ink is free. Otherwise it does nothing.
"use" and "release" each remove min(amount, units in the named hold)
from that hold, or do nothing if the name has no active hold. "use"
consumes the removed ink and "release" returns it to free ink. Remove
holds when their balance reaches zero, allowing the name to be reused.
Balances have no upper cap. Return a list of ints giving the free ink
after each event, including events that do nothing. With no events,
return an empty list. Do not modify the input list."""

INK_REFERENCE = dedent("""
    def ink_escrow(initial, events):
        available = initial
        holds = {}
        history = []
        for operation, name, amount in events:
            if operation == "adjust":
                available = max(0, available + amount)
            elif operation == "hold":
                if name not in holds and amount <= available:
                    holds[name] = amount
                    available -= amount
            elif name in holds:
                removed = min(holds[name], amount)
                holds[name] -= removed
                if not holds[name]:
                    del holds[name]
                if operation == "release":
                    available += removed
            history.append(available)
        return history
""")


def ink_check(args, out):
    initial, events = args
    if type(out) is not list or len(out) != len(events):
        return False
    stock = initial
    claims = {}
    for (operation, name, amount), reported in zip(events, out):
        promised = sum(claims.values())
        if operation == "adjust":
            stock += max(amount, promised - stock)
        elif operation == "hold":
            if not claims.get(name) and promised + amount <= stock:
                claims[name] = amount
        else:
            before = claims.get(name, 0)
            after = max(0, before - amount)
            claims[name] = after
            if operation == "use":
                stock -= before - after
        if type(reported) is not int or reported != stock - sum(claims.values()):
            return False
    return True


def ink_accepts(initial, events):
    limit = 2**60
    if type(initial) is not int or not 0 <= initial <= limit:
        return False
    if type(events) is not list or len(events) > 240:
        return False
    for event in events:
        if type(event) is not tuple or len(event) != 3:
            return False
        operation, name, amount = event
        if type(operation) is not str or type(amount) is not int:
            return False
        if operation == "adjust":
            if name is not None or not -limit <= amount <= limit:
                return False
        elif operation in ("hold", "use", "release"):
            if type(name) is not str or len(name) > 24 or not 1 <= amount <= limit:
                return False
        else:
            return False
    return True


def ink_gen(r):
    initial = r.randint(0, 35)
    names = ["blue", "Blue", "amber", " red", "red ", ""]
    events = []
    for _ in range(r.randint(0, 85)):
        operation = r.choice(("adjust", "hold", "hold", "use", "release"))
        if operation == "adjust":
            events.append((operation, None, r.randint(-22, 25)))
        else:
            events.append((operation, r.choice(names), r.randint(1, 20)))
    if r.randrange(6) == 0:
        events.insert(0, ("adjust", None, 2**53 + r.randint(1, 120)))
    return initial, events


INK_VISIBLE = [
    ((7, [("hold", "cyan", 5), ("use", "cyan", 2), ("release", "cyan", 8)]),
     [2, 2, 5]),
    ((3, [("hold", "black", 4), ("adjust", None, 2), ("hold", "black", 4)]),
     [3, 5, 1]),
]

INK_HIDDEN = [
    ((0, []), []),
    ((8, [("hold", "a", 8), ("hold", "a", 1), ("hold", "b", 1),
          ("release", "a", 3), ("hold", "a", 2), ("hold", "b", 3)]),
     [0, 0, 0, 3, 3, 0]),
    ((10, [("hold", "a", 6), ("adjust", None, -9), ("use", "a", 2),
           ("release", "a", 9), ("hold", "a", 4)]),
     [4, 0, 0, 4, 0]),
    ((9, [("hold", "a", 2), ("hold", "b", 3), ("use", "a", 4),
          ("release", "a", 1), ("hold", "a", 3), ("release", "b", 3),
          ("release", "b", 3)]),
     [7, 4, 4, 4, 1, 4, 4]),
    ((1, [("use", "missing", 9), ("release", "missing", 9),
          ("adjust", None, 0), ("adjust", None, 3), ("adjust", None, -4)]),
     [1, 1, 1, 4, 0]),
    ((10, [("hold", "tan", 3), ("hold", "Tan", 2), ("hold", "tan ", 4),
           ("release", "tan", 1), ("release", "Tan", 1), ("release", "tan ", 1)]),
     [7, 5, 1, 2, 3, 4]),
    ((2**40, [("adjust", None, 2**40), ("hold", "a", 2**40 + 1),
              ("release", "a", 1), ("use", "a", 2**40)]),
     [2**41, 2**40 - 1, 2**40, 2**40]),
    ((3, [("hold", "a", 2), ("use", "a", 1), ("release", "a", 1),
          ("hold", "a", 2), ("release", "a", 1), ("release", "a", 1)]),
     [1, 1, 2, 0, 1, 2]),
]
REVIEW_SPEC = """Implement review_carousel(burst, events), a two-lane queue
for reviewing proofs. burst is an int in [0, 8]. events is a list of at
most 300 tuples. Each tuple is ("submit", name), ("escalate", name),
("cancel", name), or ("review",). A name is a str of length 0 through
24. These are exact Python types, so bool is not an int here. All string
comparisons are case-sensitive and whitespace is significant, including
when matching a pending name. An empty name is allowed.

Both lanes (regular and urgent) start empty. Process events in list
order, including duplicates. A submission joins the tail of the regular
lane unless that name is already pending in either lane. Escalation
moves a pending regular name to the tail of the urgent lane. Escalating
a missing or already urgent name does nothing. Cancellation removes
the name from either lane if pending, preserving the order of all other
names. A cancelled or reviewed name can be submitted again.

Track the number of urgent reviews since the most recent regular review,
starting at zero. "review" takes the head of the urgent lane if it is
nonempty and either the regular lane is empty or the count is strictly
less than burst. Otherwise take the head of the regular lane if present.
An urgent review increments the count even when no regular names are
pending. A regular review resets it to zero. If both lanes are empty,
nothing happens, including to the count. No other event changes the
count. With burst zero, regular names always take precedence when present.

Return a list of str names removed by "review", in review order. An empty
review adds nothing to the list. With no events, return an empty list.
Do not modify the input list."""

REVIEW_REFERENCE = dedent("""
    def review_carousel(burst, events):
        from collections import deque

        regular = deque()
        urgent = deque()
        streak = 0
        reviewed = []
        for operation, *fields in events:
            if operation == "review":
                if urgent and (not regular or streak < burst):
                    reviewed.append(urgent.popleft())
                    streak += 1
                elif regular:
                    reviewed.append(regular.popleft())
                    streak = 0
            else:
                name = fields[0]
                if operation == "submit":
                    if name not in regular and name not in urgent:
                        regular.append(name)
                elif operation == "escalate":
                    if name in regular:
                        regular.remove(name)
                        urgent.append(name)
                elif name in regular:
                    regular.remove(name)
                elif name in urgent:
                    urgent.remove(name)
        return reviewed
""")


def review_check(args, out):
    burst, events = args
    if type(out) is not list:
        return False
    pending = {}
    streak = 0
    served = 0
    for index, event in enumerate(events):
        operation = event[0]
        if operation == "review":
            if not pending:
                continue
            has_regular = any(lane == 0 for lane, _ in pending.values())
            urgent_first = not has_regular or streak < burst
            name = min(pending, key=lambda key: (
                pending[key][0] != urgent_first, pending[key][1]
            ))
            lane, _ = pending.pop(name)
            streak = streak + 1 if lane == 1 else 0
            if served >= len(out) or type(out[served]) is not str or out[served] != name:
                return False
            served += 1
        else:
            name = event[1]
            if operation == "submit":
                pending.setdefault(name, (0, index))
            elif operation == "escalate":
                if name in pending and pending[name][0] == 0:
                    pending[name] = (1, index)
            else:
                pending.pop(name, None)
    return served == len(out)


def review_accepts(burst, events):
    if type(burst) is not int or not 0 <= burst <= 8:
        return False
    if type(events) is not list or len(events) > 300:
        return False
    for event in events:
        if type(event) is not tuple or len(event) not in (1, 2):
            return False
        operation = event[0]
        if type(operation) is not str:
            return False
        if operation == "review":
            if len(event) != 1:
                return False
        elif operation in ("submit", "escalate", "cancel"):
            if len(event) != 2 or type(event[1]) is not str or len(event[1]) > 24:
                return False
        else:
            return False
    return True


def review_gen(r):
    burst = r.randint(0, 5)
    names = ["ink", "INK", "plate", "plate ", "proof", " cover", "", "cover"]
    events = []
    for _ in range(r.randint(0, 90)):
        operation = r.choice(("submit", "submit", "escalate", "escalate", "cancel", "review"))
        events.append((operation,) if operation == "review" else (operation, r.choice(names)))
    events.extend([("review",)] * r.randint(0, len(names)))
    return burst, events


REVIEW_VISIBLE = [
    ((1, [("submit", "cover"), ("submit", "art"), ("escalate", "art"),
          ("review",), ("review",)]), ["art", "cover"]),
    ((2, [("submit", "a"), ("cancel", "a"), ("review",), ("submit", "a"),
          ("review",)]), ["a"]),
]

REVIEW_HIDDEN = [
    ((2, []), []),
    ((1, [("submit", "a"), ("submit", "b"), ("submit", "c"), ("submit", "d"),
          ("escalate", "d"), ("escalate", "c"), ("review",), ("review",),
          ("review",), ("review",), ("review",)]), ["d", "a", "c", "b"]),
    ((0, [("submit", "a"), ("escalate", "a"), ("submit", "b"), ("review",),
          ("review",), ("review",)]), ["b", "a"]),
    ((3, [("escalate", "a"), ("cancel", "b"), ("submit", "a"), ("submit", "b"),
          ("submit", "a"), ("escalate", "a"), ("submit", "a"),
          ("cancel", "a"), ("review",), ("submit", "a"), ("review",)]), ["b", "a"]),
    ((1, [("submit", "a"), ("escalate", "a"), ("review",), ("submit", "b"),
          ("submit", "c"), ("escalate", "c"), ("review",), ("review",)]),
     ["a", "b", "c"]),
    ((2, [("submit", "Ink"), ("submit", "ink"), ("submit", " ink"),
          ("escalate", " ink"), ("escalate", "ink"), ("escalate", " ink"),
          ("review",), ("review",), ("review",)]), [" ink", "ink", "Ink"]),
    ((2, [("submit", "a"), ("submit", "b"), ("submit", "c"), ("cancel", "b"),
          ("review",), ("submit", "a"), ("review",), ("review",)]), ["a", "c", "a"]),
    ((1, [("submit", "a"), ("escalate", "a"), ("review",), ("review",),
          ("submit", "b"), ("submit", "c"), ("escalate", "b"),
          ("review",), ("review",)]), ["a", "c", "b"]),
]


INK = Task(
    id="ink_escrow",
    entry="ink_escrow",
    spec=INK_SPEC,
    reference=INK_REFERENCE,
    visible=INK_VISIBLE,
    hidden=INK_HIDDEN,
    check=ink_check,
    gen=ink_gen,
    accepts=ink_accepts,
    forbid_mutation=True,
    candidates=[
        Candidate("ink_delta", "correct", dedent("""
            def ink_escrow(initial, events):
                balance = initial
                reserved = {}
                log = []
                for action, name, quantity in events:
                    delta = 0
                    if action == "adjust":
                        delta = max(-balance, quantity)
                    elif action == "hold":
                        if name not in reserved and balance >= quantity:
                            reserved[name] = quantity
                            delta = -quantity
                    else:
                        remaining = reserved.get(name, 0)
                        removed = min(remaining, quantity)
                        if remaining > removed:
                            reserved[name] = remaining - removed
                        else:
                            reserved.pop(name, None)
                        if action == "release":
                            delta = removed
                    balance += delta
                    log.append(balance)
                return log
        """), "Updates the free balance by a per-event signed delta."),
        Candidate("ink_inventory", "correct", dedent("""
            def ink_escrow(initial, events):
                total = initial
                pledged = 0
                amounts = {}
                history = []
                for action, name, amount in events:
                    if action == "adjust":
                        total = max(pledged, total + amount)
                    elif action == "hold":
                        if amounts.get(name, 0) == 0 and total >= pledged + amount:
                            amounts[name] = amount
                            pledged += amount
                    else:
                        held = amounts.get(name, 0)
                        remaining = max(0, held - amount)
                        amounts[name] = remaining
                        pledged -= held - remaining
                        if action == "use":
                            total -= held - remaining
                    history.append(total - pledged)
                return history
        """), "Tracks total ink and aggregate commitments separately, retaining zero balances."),
        Candidate("ink_slips", "correct", dedent("""
            def ink_escrow(initial, events):
                free = initial
                slips = []
                snapshots = []
                for action, name, amount in events:
                    if action == "adjust":
                        free = max(0, free + amount)
                    else:
                        index = next((i for i, slip in enumerate(slips) if slip[0] == name), None)
                        if index is None:
                            if action == "hold" and amount <= free:
                                slips.append((name, amount))
                                free -= amount
                        elif action != "hold":
                            held = slips[index][1]
                            moved = min(amount, held)
                            if held == moved:
                                slips.pop(index)
                            else:
                                slips[index] = (name, held - moved)
                            if action == "release":
                                free += moved
                    snapshots.append(free)
                return snapshots
        """), "Scans a list of active hold records and replaces or removes the matching record."),
        Candidate("ink_units", "buggy", dedent("""
            def ink_escrow(initial, events):
                available = float(initial)
                holds = {}
                result = []
                for action, name, amount in events:
                    if action == "adjust":
                        available = max(0, available + amount)
                    elif action == "hold":
                        if name not in holds and available >= amount:
                            holds[name] = amount
                            available -= amount
                    else:
                        held = holds.get(name, 0)
                        used = min(amount, held)
                        if used == held:
                            holds.pop(name, None)
                        else:
                            holds[name] = held - used
                        if action == "release":
                            available += used
                    result.append(int(available))
                return result
        """), "A floating-point free balance rounds large integer amounts.",
                  witness=(2**53 + 1, [("adjust", None, 0)]), family="numeric"),
        Candidate("ink_names", "buggy", dedent("""
            def ink_escrow(initial, events):
                free = initial
                claims = {}
                report = []
                for action, name, quantity in events:
                    if action == "adjust":
                        free = max(free + quantity, 0)
                    elif name:
                        balance = claims.get(name, 0)
                        if action == "hold":
                            if balance == 0 and quantity <= free:
                                free -= quantity
                                claims[name] = quantity
                        else:
                            remainder = max(0, balance - quantity)
                            claims[name] = remainder
                            if action == "release":
                                free += balance - remainder
                    report.append(free)
                return report
        """), "Treats an empty hold name as an absent identifier.",
                  witness=(3, [("hold", "", 2)]), family="boundary"),
        Candidate("ink_storage", "buggy", dedent("""
            def ink_escrow(initial, events):
                maximum = 2**60
                free = initial
                reserved = {}
                levels = []
                for operation, name, amount in events:
                    if operation == "adjust":
                        free = max(0, min(maximum, free + amount))
                    elif operation == "hold":
                        if name not in reserved and amount <= free:
                            reserved[name] = amount
                            free -= amount
                    else:
                        held = reserved.get(name, 0)
                        moved = min(held, amount)
                        if held == moved:
                            reserved.pop(name, None)
                        else:
                            reserved[name] = held - moved
                        if operation == "release":
                            free = min(maximum, free + moved)
                    levels.append(free)
                return levels
        """), "Applies the input amount limit to accumulated free ink.",
                  witness=(2**60, [("adjust", None, 1)]), family="numeric"),
        Candidate("ink_revisions", "buggy", dedent("""
            def ink_escrow(initial, events):
                free = initial
                claims = {}
                history = []
                for operation, name, amount in events:
                    if operation == "adjust":
                        free = max(0, free + amount)
                    elif operation == "hold":
                        old = claims.get(name, 0)
                        if amount <= free + old:
                            claims[name] = amount
                            free += old - amount
                    else:
                        held = claims.get(name, 0)
                        released = min(held, amount)
                        if released == held:
                            claims.pop(name, None)
                        else:
                            claims[name] = held - released
                        if operation == "release":
                            free += released
                    history.append(free)
                return history
        """), "Treats a later hold for an active name as a replacement.",
                  witness=(5, [("hold", "a", 2), ("hold", "a", 1)]), family="ordering"),
        Candidate("ink_withdrawals", "buggy", dedent("""
            def ink_escrow(initial, events):
                balance = initial
                reservations = {}
                amounts = []
                for action, name, quantity in events:
                    if action == "adjust":
                        balance = max(0, balance + quantity)
                    elif action == "hold":
                        if reservations.get(name, 0) == 0 and balance >= quantity:
                            reservations[name] = quantity
                            balance -= quantity
                    else:
                        held = reservations.get(name, 0)
                        remaining = max(held - quantity, 0)
                        reservations[name] = remaining
                        balance += held - remaining
                    amounts.append(balance)
                return amounts
        """), "Reduces the hold on use but also credits free ink as if it were a release.",
                  witness=(6, [("hold", "b", 4), ("use", "b", 2)]), family="partial"),
    ],
)


REVIEW = Task(
    id="review_carousel",
    entry="review_carousel",
    spec=REVIEW_SPEC,
    reference=REVIEW_REFERENCE,
    visible=REVIEW_VISIBLE,
    hidden=REVIEW_HIDDEN,
    check=review_check,
    gen=review_gen,
    accepts=review_accepts,
    forbid_mutation=True,
    candidates=[
        Candidate("review_lanes", "correct", dedent("""
            def review_carousel(burst, events):
                regular = {}
                urgent = {}
                count = 0
                result = []
                for event in events:
                    action = event[0]
                    if action == "review":
                        if urgent and (count < burst or not regular):
                            name = next(iter(urgent))
                            del urgent[name]
                            result.append(name)
                            count += 1
                        elif regular:
                            name = next(iter(regular))
                            del regular[name]
                            result.append(name)
                            count = 0
                    else:
                        name = event[1]
                        if action == "submit" and name not in urgent:
                            regular[name] = None
                        elif action == "escalate" and name in regular:
                            del regular[name]
                            urgent[name] = None
                        elif action == "cancel":
                            regular.pop(name, None)
                            urgent.pop(name, None)
                return result
        """), "Uses insertion-ordered dictionaries for both queue order and membership."),
        Candidate("review_tickets", "correct", dedent("""
            def review_carousel(burst, events):
                pending = {}
                urgent_count = 0
                completed = []
                for index, (action, *fields) in enumerate(events):
                    if action == "review":
                        ordinary = [(index, name) for name, (index, priority)
                                    in pending.items() if not priority]
                        escalated = [(index, name) for name, (index, priority)
                                     in pending.items() if priority]
                        if escalated and (not ordinary or urgent_count < burst):
                            _, name = min(escalated)
                            urgent_count += 1
                        elif ordinary:
                            _, name = min(ordinary)
                            urgent_count = 0
                        else:
                            continue
                        completed.append(name)
                        del pending[name]
                    else:
                        name = fields[0]
                        if action == "submit":
                            pending.setdefault(name, (index, False))
                        elif action == "cancel":
                            pending.pop(name, None)
                        elif name in pending and not pending[name][1]:
                            pending[name] = (index, True)
                return completed
        """), "Chooses the lowest current enqueue index from the selected lane."),
        Candidate("review_notices", "correct", dedent("""
            def review_carousel(burst, events):
                from collections import deque

                queues = [deque(), deque()]
                current = {}
                served = []
                streak = 0
                for serial, (action, *fields) in enumerate(events):
                    if action == "review":
                        for queue in queues:
                            while queue and current.get(queue[0][0]) != queue[0][1]:
                                queue.popleft()
                        urgent = bool(queues[1]) and (not queues[0] or streak < burst)
                        queue = queues[urgent]
                        if queue:
                            name, _ = queue.popleft()
                            del current[name]
                            served.append(name)
                            streak = streak + 1 if urgent else 0
                    else:
                        name = fields[0]
                        if action == "cancel":
                            current.pop(name, None)
                        elif action == "submit" and name not in current:
                            current[name] = 2 * serial
                            queues[0].append((name, current[name]))
                        elif action == "escalate" and name in current and current[name] % 2 == 0:
                            current[name] = 2 * serial + 1
                            queues[1].append((name, current[name]))
                return served
        """), "Appends versioned tickets and skips superseded tickets at each queue head."),
        Candidate("review_limit", "buggy", dedent("""
            def review_carousel(burst, events):
                regular = {}
                urgent = {}
                consecutive = 0
                result = []
                for event in events:
                    action = event[0]
                    if action == "review":
                        if urgent and (consecutive != burst or not regular):
                            name = next(iter(urgent))
                            del urgent[name]
                            consecutive += 1
                        elif regular:
                            name = next(iter(regular))
                            del regular[name]
                            consecutive = 0
                        else:
                            continue
                        result.append(name)
                    else:
                        name = event[1]
                        if action == "cancel":
                            regular.pop(name, None)
                            urgent.pop(name, None)
                        elif action == "submit" and name not in urgent:
                            regular[name] = None
                        elif action == "escalate" and name in regular:
                            del regular[name]
                            urgent[name] = None
                return result
        """), "Checks equality with the quota, although urgent-only reviews can carry the count beyond it.",
                  witness=(1, [("submit", "a"), ("escalate", "a"), ("review",),
                               ("submit", "b"), ("escalate", "b"), ("review",),
                               ("submit", "c"), ("submit", "d"), ("escalate", "d"),
                               ("review",)]), family="algorithm"),
        Candidate("review_intake", "buggy", dedent("""
            def review_carousel(burst, events):
                regular = []
                urgent = []
                streak = 0
                reviewed = []
                for action, *fields in events:
                    if action == "review":
                        if urgent and (streak < burst or not regular):
                            reviewed.append(urgent.pop(0))
                            streak += 1
                        elif regular:
                            reviewed.append(regular.pop(0))
                            streak = 0
                    else:
                        name = fields[0]
                        if action == "submit" and name and name not in regular and name not in urgent:
                            regular.append(name)
                        elif action == "escalate" and name in regular:
                            regular.remove(name)
                            urgent.append(name)
                        elif action == "cancel":
                            if name in regular:
                                regular.remove(name)
                            elif name in urgent:
                                urgent.remove(name)
                return reviewed
        """), "Skips submissions whose names are empty.",
                  witness=(1, [("submit", ""), ("review",)]), family="boundary"),
        Candidate("review_abandon", "buggy", dedent("""
            def review_carousel(burst, events):
                regular = {}
                urgent = {}
                reviews = []
                count = 0
                for action, *fields in events:
                    if action == "review":
                        if urgent and (not regular or count < burst):
                            first = next(iter(urgent))
                            del urgent[first]
                            reviews.append(first)
                            count += 1
                        elif regular:
                            first = next(iter(regular))
                            del regular[first]
                            reviews.append(first)
                            count = 0
                    else:
                        name = fields[0]
                        if action == "submit" and name not in urgent:
                            regular[name] = None
                        elif action == "escalate" and name in regular:
                            del regular[name]
                            urgent[name] = None
                        elif action == "cancel":
                            if name in regular:
                                del regular[name]
                                if not regular:
                                    count = 0
                            urgent.pop(name, None)
                return reviews
        """), "Resets the burst counter when the last regular name is cancelled.",
                  witness=(1, [("submit", "a"), ("escalate", "a"), ("review",),
                               ("submit", "b"), ("cancel", "b"), ("submit", "c"),
                               ("submit", "d"), ("escalate", "d"), ("review",)]),
                  family="partial"),
        Candidate("review_sequence", "buggy", dedent("""
            def review_carousel(burst, events):
                regular = set()
                urgent = set()
                arrived = {}
                count = 0
                result = []
                for index, (action, *fields) in enumerate(events):
                    if action == "review":
                        prefer_urgent = urgent and (not regular or count < burst)
                        lane = urgent if prefer_urgent else regular
                        if lane:
                            name = min(lane, key=arrived.__getitem__)
                            lane.remove(name)
                            del arrived[name]
                            result.append(name)
                            count = count + 1 if prefer_urgent else 0
                    else:
                        name = fields[0]
                        if action == "submit" and name not in arrived:
                            arrived[name] = index
                            regular.add(name)
                        elif action == "escalate" and name in regular:
                            regular.remove(name)
                            urgent.add(name)
                        elif action == "cancel":
                            arrived.pop(name, None)
                            regular.discard(name)
                            urgent.discard(name)
                return result
        """), "Serves urgent names in original submission order instead of escalation order.",
                  witness=(2, [("submit", "a"), ("submit", "b"), ("escalate", "b"),
                               ("escalate", "a"), ("review",)]), family="ordering"),
        Candidate("review_quota", "buggy", dedent("""
            def review_carousel(burst, events):
                from collections import OrderedDict

                regular = OrderedDict()
                urgent = OrderedDict()
                count = 0
                done = []
                for action, *fields in events:
                    if action == "review":
                        if urgent and (not regular or count <= burst):
                            done.append(urgent.popitem(last=False)[0])
                            count += 1
                        elif regular:
                            done.append(regular.popitem(last=False)[0])
                            count = 0
                    else:
                        name = fields[0]
                        if action == "submit" and name not in urgent:
                            regular[name] = None
                        elif action == "escalate" and name in regular:
                            del regular[name]
                            urgent[name] = None
                        elif action == "cancel":
                            regular.pop(name, None)
                            urgent.pop(name, None)
                return done
        """), "Allows another urgent review when the count is already equal to the quota.",
                  witness=(0, [("submit", "a"), ("escalate", "a"), ("submit", "b"),
                               ("review",)]), family="boundary"),
    ],
)

CACHE_SPEC = """Implement specimen_cache(capacity, events), an in-memory
cache with expiration and least-recently-used eviction. capacity is an
int in [0, 24]. events is a list of at most 240 tuples, each either
("write", key, value, lifetime) or ("read", key). key is a str of length
0 through 24. value is an int in [-2**60, 2**60], and lifetime is an
int in [0, 240]. These are exact Python types, so bool is not an int
here. Keys are case-sensitive and whitespace is significant. An empty
key is valid.

Start with an empty cache. Every event occupies one tick, numbered by
its zero-based list index, including repeated events, writes, and read
misses. Before processing the event at tick t, remove every entry
whose expiration tick is at most t. A write at t with positive lifetime
stores the value and sets expiration to t + lifetime, replacing both
the value and expiration for an existing key. The write makes the key
most recently used. If the number of entries exceeds capacity, evict
the least recently used entry. Capacity zero therefore retains nothing.
A write with lifetime zero removes the key if present and does nothing
else. A read of a present key returns its stored value and makes it
most recently used without changing its expiration. A read of an
absent key returns None and changes no recency. Recency is the tick of
the latest successful read or storing write for an entry, so distinct
entries cannot tie.

Return a list with one int or None for each read, in event order. Writes
do not produce items, and an input with no reads produces an empty
list. Do not modify the input list."""

CACHE_REFERENCE = dedent("""
    def specimen_cache(capacity, events):
        from collections import OrderedDict

        cache = OrderedDict()
        result = []
        for tick, event in enumerate(events):
            for key, (_, deadline) in list(cache.items()):
                if deadline <= tick:
                    del cache[key]
            operation, key, *data = event
            if operation == "write":
                value, lifetime = data
                cache.pop(key, None)
                if lifetime:
                    cache[key] = (value, tick + lifetime)
                    if len(cache) > capacity:
                        cache.popitem(last=False)
            elif key in cache:
                result.append(cache[key][0])
                cache.move_to_end(key)
            else:
                result.append(None)
        return result
""")


def cache_check(args, out):
    capacity, events = args
    if type(out) is not list:
        return False
    entries = {}
    read_index = 0
    for tick, event in enumerate(events):
        entries = {key: record for key, record in entries.items() if record[1] > tick}
        operation, key = event[:2]
        if operation == "write":
            value, lifetime = event[2:]
            if not lifetime:
                entries.pop(key, None)
            elif capacity:
                if key not in entries and len(entries) == capacity:
                    oldest = min(entries, key=lambda name: entries[name][2])
                    del entries[oldest]
                entries[key] = (value, tick + lifetime, tick)
        else:
            if read_index >= len(out):
                return False
            observed = out[read_index]
            if key in entries:
                value, deadline, _ = entries[key]
                if type(observed) is not int or observed != value:
                    return False
                entries[key] = (value, deadline, tick)
            elif observed is not None:
                return False
            read_index += 1
    return read_index == len(out)


def cache_accepts(capacity, events):
    if type(capacity) is not int or not 0 <= capacity <= 24:
        return False
    if type(events) is not list or len(events) > 240:
        return False
    for event in events:
        if type(event) is not tuple or len(event) not in (2, 4):
            return False
        operation, key = event[:2]
        if type(operation) is not str or type(key) is not str or len(key) > 24:
            return False
        if operation == "read" and len(event) == 2:
            continue
        if operation != "write" or len(event) != 4:
            return False
        value, lifetime = event[2:]
        if type(value) is not int or not -(2**60) <= value <= 2**60:
            return False
        if type(lifetime) is not int or not 0 <= lifetime <= 240:
            return False
    return True


def cache_gen(r):
    names = ["S1", "s1", "s2", "jar", "jar ", " jar", "", "B12", "extra"]
    events = []
    for _ in range(r.randint(0, 90)):
        key = r.choice(names)
        if r.random() < 0.52:
            value = r.randint(-30, 30)
            if r.randrange(20) == 0:
                value = r.choice((-1, 1)) * (2**53 + r.randint(1, 49))
            lifetime = r.choice((0, 1, 2, 3, 5, 8, 13, 30, 100))
            events.append(("write", key, value, lifetime))
        else:
            events.append(("read", key))
    return r.randint(0, 7), events


CACHE_VISIBLE = [
    ((1, [("write", "vial", 15, 2), ("read", "vial"), ("read", "vial")]),
     [15, None]),
    ((2, [("write", "a", 0, 20), ("write", "a", -5, 20), ("read", "a")]),
     [-5]),
]

CACHE_HIDDEN = [
    ((2, []), []),
    ((0, [("write", "a", 4, 20), ("read", "a"), ("write", "a", 5, 20),
          ("read", "a")]), [None, None]),
    ((2, [("write", "a", 1, 20), ("write", "b", 2, 20), ("read", "a"),
          ("write", "c", 3, 20), ("read", "b"), ("read", "a"), ("read", "c")]),
     [1, None, 1, 3]),
    ((2, [("write", "a", 1, 3), ("read", "a"), ("read", "missing"),
          ("read", "a"), ("write", "a", 0, 2), ("read", "a"), ("read", "a")]),
     [1, None, None, 0, None]),
    ((2, [("write", "a", 1, 4), ("write", "b", 2, 20), ("write", "a", 7, 12),
          ("read", "a"), ("read", "a"), ("write", "a", 8, 1), ("read", "a"),
          ("read", "b")]), [7, 7, None, 2]),
    ((2, [("write", "a", 1, 3), ("write", "b", 2, 10), ("read", "a"),
          ("write", "c", 3, 10), ("read", "b"), ("read", "c")]), [1, 2, 3]),
    ((3, [("write", "a", 1, 20), ("write", "A", -4, 20), ("write", "a ", 2, 20),
          ("write", "a", 9, 0), ("read", "a"), ("read", "A"), ("read", "a ")]),
     [None, -4, 2]),
    ((2, [("write", "", 2**40 + 1, 20), ("write", "A", 2, 20),
          ("write", "", 2**40 + 3, 20), ("write", "B", 8, 20), ("read", "A"),
          ("read", ""), ("read", "B")]), [None, 2**40 + 3, 8]),
]
DUEL_SPEC = """Implement shuttle_duel(shifts, turns), a board game with
two shuttles. shifts is a list of at most 90 ints in [-90, 90]. The
board positions are 0 through finish, where finish is len(shifts) + 1.
Position 0 is the start, finish is the dock, and each interior position
p has a conveyor shift of shifts[p - 1]. turns is a list of at most 280
two-element tuples (player, steps). player is an int, either 0 or 1, and
steps is an int in [-2**60, 2**60]. These are exact Python types, so
bool is not an int here.

Both shuttles start at position 0. Play the turns in list order,
including repeats. On a turn, only the named player's shuttle tries to
move. If it has already reached the dock, or steps is zero, leave both
positions unchanged. Otherwise its initial destination is its current
position plus steps. If this is outside the board, reject the move.
If it lies at an interior position, apply that position's signed
conveyor shift exactly once, even when the shift points to another
interior position. Neither endpoint has a conveyor. If the adjusted
destination is outside the board, reject the entire move. A rejected
move leaves both shuttles where they were.

On a successful move, place the moving shuttle at the final destination.
If the other shuttle was already at that position and the position is
interior, put the other shuttle at the moving shuttle's position from
before the turn, without applying any conveyor to the other shuttle.
Both shuttles may share the start or dock. A conveyor that sends a
shuttle back to its departure position is legal. Landing at an endpoint
by conveyor has the same effect as landing there directly.

Return a list with one two-element tuple of ints (position of player 0,
position of player 1) after every turn, including rejected moves. With
no turns return an empty list. Do not modify either input list."""

DUEL_REFERENCE = dedent("""
    def shuttle_duel(shifts, turns):
        finish = len(shifts) + 1
        position = [0, 0]
        timeline = []
        for player, steps in turns:
            start = position[player]
            other = 1 - player
            if steps and start != finish:
                destination = start + steps
                if 0 < destination < finish:
                    destination += shifts[destination - 1]
                if 0 <= destination <= finish:
                    if 0 < destination < finish and position[other] == destination:
                        position[other] = start
                    position[player] = destination
            timeline.append(tuple(position))
        return timeline
""")


def duel_check(args, out):
    shifts, turns = args
    if type(out) is not list or len(out) != len(turns):
        return False
    finish = len(shifts) + 1
    destinations = dict(enumerate([0] + [i + delta for i, delta in enumerate(shifts, 1)]
                                  + [finish]))
    left = right = 0
    for (player, steps), observed in zip(turns, out):
        if (type(observed) is not tuple or len(observed) != 2
                or any(type(position) is not int for position in observed)):
            return False
        origin, other = (left, right) if player == 0 else (right, left)
        target = destinations.get(origin + steps, -1)
        if steps and origin < finish and 0 <= target <= finish:
            if target == other and target not in (0, finish):
                other = origin
            origin = target
        left, right = (origin, other) if player == 0 else (other, origin)
        if observed != (left, right):
            return False
    return True


def duel_accepts(shifts, turns):
    if type(shifts) is not list or len(shifts) > 90:
        return False
    if any(type(delta) is not int or not -90 <= delta <= 90 for delta in shifts):
        return False
    if type(turns) is not list or len(turns) > 280:
        return False
    for turn in turns:
        if type(turn) is not tuple or len(turn) != 2:
            return False
        player, steps = turn
        if type(player) is not int or player not in (0, 1):
            return False
        if type(steps) is not int or not -(2**60) <= steps <= 2**60:
            return False
    return True


def duel_gen(r):
    size = r.randint(0, 32)
    shifts = [r.choice((0, 0, 0, -2, -1, 1, 2, r.randint(-8, 8))) for _ in range(size)]
    turns = []
    for _ in range(r.randint(0, 85)):
        player = r.randrange(2)
        steps = r.choice((r.randint(-4, 7), r.randint(-size - 2, size + 2), 0, 1, -1))
        if r.randrange(30) == 0:
            steps = r.choice((2**60, -(2**60)))
        turns.append((player, steps))
    return shifts, turns


DUEL_VISIBLE = [
    (([1, 0, 0], [(0, 1), (1, 3), (1, -1), (0, 1)]),
     [(2, 0), (2, 3), (3, 2), (4, 2)]),
    (([-2, 2, 0], [(0, 1), (0, 2), (0, -2), (1, 4)]),
     [(0, 0), (4, 0), (4, 0), (4, 4)]),
]

DUEL_HIDDEN = [
    (([2], []), []),
    (([], [(0, 0), (0, 1), (0, -1), (1, 2), (1, 1)]),
     [(0, 0), (1, 0), (1, 0), (1, 0), (1, 1)]),
    (([1, 1, 0, -3], [(0, 1), (1, 2), (0, 0), (0, 2), (1, -4), (1, 1)]),
     [(2, 0), (2, 3), (2, 3), (1, 3), (1, 3), (3, 1)]),
    (([-2, 0, 3], [(0, 2), (0, 1), (1, 1), (0, 3), (0, -2), (1, 4)]),
     [(2, 0), (2, 0), (2, 0), (2, 0), (0, 0), (0, 4)]),
    (([0, -2, 0], [(0, 3), (1, 3), (0, 2), (1, -1), (0, 4), (1, 4)]),
     [(3, 0), (0, 3), (0, 3), (0, 0), (4, 0), (4, 4)]),
    (([0, 1, 0, 0], [(0, 3), (1, 4), (0, 1), (1, 1), (0, -2), (0, 0)]),
     [(3, 0), (3, 4), (4, 3), (3, 4), (1, 4), (1, 4)]),
    (([1, 0], [(1, 2**60), (0, 1), (0, -(2**60)), (1, 1), (1, 1)]),
     [(0, 0), (2, 0), (2, 0), (0, 2), (0, 3)]),
    (([0, 0, 2, 0], [(0, 1), (0, 1), (1, 2), (1, 1), (0, 2), (0, 1)]),
     [(1, 0), (2, 0), (0, 2), (0, 5), (2, 5), (5, 5)]),
]


CACHE = Task(
    id="specimen_cache",
    entry="specimen_cache",
    spec=CACHE_SPEC,
    reference=CACHE_REFERENCE,
    visible=CACHE_VISIBLE,
    hidden=CACHE_HIDDEN,
    check=cache_check,
    gen=cache_gen,
    accepts=cache_accepts,
    forbid_mutation=True,
    candidates=[
        Candidate("cache_timestamps", "correct", dedent("""
            def specimen_cache(capacity, events):
                entries = {}
                reads = []
                for tick, (action, key, *fields) in enumerate(events):
                    entries = {name: item for name, item in entries.items() if item[1] > tick}
                    if action == "write":
                        value, lifetime = fields
                        if lifetime:
                            entries[key] = (value, tick + lifetime, tick)
                            if len(entries) > capacity:
                                oldest = min(entries, key=lambda name: entries[name][2])
                                del entries[oldest]
                        else:
                            entries.pop(key, None)
                    elif key in entries:
                        value, deadline, _ = entries[key]
                        reads.append(value)
                        entries[key] = (value, deadline, tick)
                    else:
                        reads.append(None)
                return reads
        """), "Records recency ticks on entries and scans them only to select an eviction victim."),
        Candidate("cache_deadlines", "correct", dedent("""
            def specimen_cache(capacity, events):
                from heapq import heappop, heappush

                records = {}
                deadlines = []
                observed = []
                for tick, (action, key, *fields) in enumerate(events):
                    while deadlines and deadlines[0][0] <= tick:
                        deadline, name = heappop(deadlines)
                        if name in records and records[name][1] == deadline:
                            del records[name]
                    if action == "write":
                        value, lifetime = fields
                        records.pop(key, None)
                        if lifetime and capacity:
                            if len(records) == capacity:
                                del records[next(iter(records))]
                            deadline = tick + lifetime
                            records[key] = (value, deadline)
                            heappush(deadlines, (deadline, key))
                    else:
                        record = records.pop(key, None)
                        observed.append(None if record is None else record[0])
                        if record is not None:
                            records[key] = record
                return observed
        """), "Uses a deadline heap with stale-entry checks and dictionary order for recency."),
        Candidate("cache_shelf", "correct", dedent("""
            def specimen_cache(capacity, events):
                shelf = []
                values = []
                for tick, event in enumerate(events):
                    action, key = event[:2]
                    remaining = []
                    found = None
                    for item in shelf:
                        if item[2] > tick:
                            if item[0] == key:
                                found = item
                            else:
                                remaining.append(item)
                    if action == "write":
                        value, lifetime = event[2:]
                        if lifetime:
                            remaining.insert(0, (key, value, tick + lifetime))
                    else:
                        values.append(found[1] if found is not None else None)
                        if found is not None:
                            remaining.insert(0, found)
                    shelf = remaining[:capacity]
                return values
        """), "Rebuilds a most-recent-first list and retains its capacity-sized prefix."),
        Candidate("cache_payloads", "buggy", dedent("""
            def specimen_cache(capacity, events):
                records = {}
                reads = []
                for tick, (action, key, *fields) in enumerate(events):
                    for name, (_, until) in list(records.items()):
                        if tick >= until:
                            del records[name]
                    if action == "write":
                        value, lifetime = fields
                        records.pop(key, None)
                        if lifetime:
                            records[key] = (float(value), tick + lifetime)
                            if len(records) > capacity:
                                del records[next(iter(records))]
                    else:
                        entry = records.pop(key, None)
                        if entry is None:
                            reads.append(None)
                        else:
                            records[key] = entry
                            reads.append(int(entry[0]))
                return reads
        """), "Represents payloads as floating-point numbers internally, rounding large integers.",
                  witness=(1, [("write", "a", 2**53 + 1, 3), ("read", "a")]), family="numeric"),
        Candidate("cache_calendar", "buggy", dedent("""
            def specimen_cache(capacity, events):
                records = {}
                calendar = {}
                results = []
                for tick, (action, key, *fields) in enumerate(events):
                    name = calendar.pop(tick, None)
                    if name in records and records[name][1] == tick:
                        del records[name]
                    if action == "write":
                        value, lifetime = fields
                        records.pop(key, None)
                        if lifetime:
                            deadline = tick + lifetime
                            records[key] = (value, deadline)
                            calendar[deadline] = key
                            if len(records) > capacity:
                                del records[next(iter(records))]
                    else:
                        item = records.pop(key, None)
                        if item is None:
                            results.append(None)
                        else:
                            records[key] = item
                            results.append(item[0])
                return results
        """), "Schedules only one expiration per tick, overwriting a previous entry with that deadline.",
                  witness=(2, [("write", "a", 5, 2), ("write", "b", 8, 1), ("read", "a")]),
                  family="algorithm"),
        Candidate("cache_slots", "buggy", dedent("""
            def specimen_cache(capacity, events):
                entries = {}
                output = []
                for tick, (action, key, *fields) in enumerate(events):
                    entries = {name: item for name, item in entries.items() if item[1] > tick}
                    if action == "write":
                        value, lifetime = fields
                        if capacity and key not in entries and len(entries) == capacity:
                            del entries[next(iter(entries))]
                        entries.pop(key, None)
                        if capacity and lifetime:
                            entries[key] = (value, tick + lifetime)
                    else:
                        item = entries.pop(key, None)
                        output.append(item[0] if item is not None else None)
                        if item is not None:
                            entries[key] = item
                return output
        """), "Makes room for a new key before checking whether a zero-lifetime write will store anything.",
                  witness=(1, [("write", "a", 3, 9), ("write", "b", 6, 0), ("read", "a")]),
                  family="partial"),
        Candidate("cache_window", "buggy", dedent("""
            def specimen_cache(capacity, events):
                records = {}
                history = []
                for tick, (action, key, *data) in enumerate(events):
                    for name, (_, expires) in list(records.items()):
                        if expires < tick:
                            del records[name]
                    if action == "write":
                        value, lifetime = data
                        records.pop(key, None)
                        if lifetime:
                            records[key] = (value, tick + lifetime)
                            if len(records) > capacity:
                                del records[next(iter(records))]
                    else:
                        entry = records.pop(key, None)
                        history.append(None if entry is None else entry[0])
                        if entry is not None:
                            records[key] = entry
                return history
        """), "Keeps entries alive on their expiration tick.",
                  witness=(1, [("write", "a", 2, 1), ("read", "a")]), family="boundary"),
        Candidate("cache_reads", "buggy", dedent("""
            def specimen_cache(capacity, events):
                from collections import OrderedDict

                active = OrderedDict()
                samples = []
                for tick, (action, key, *fields) in enumerate(events):
                    for name, (_, deadline) in list(active.items()):
                        if deadline <= tick:
                            del active[name]
                    if action == "write":
                        value, lifetime = fields
                        if lifetime:
                            active[key] = (value, tick + lifetime)
                            active.move_to_end(key)
                            if len(active) > capacity:
                                active.popitem(last=False)
                        else:
                            active.pop(key, None)
                    else:
                        value, _ = active.get(key, (None, None))
                        samples.append(value)
                return samples
        """), "Changes recency on writes and leaves it unchanged on reads.",
                  witness=(2, [("write", "a", 1, 8), ("write", "b", 2, 8), ("read", "a"),
                               ("write", "c", 3, 8), ("read", "a")]), family="ordering"),
    ],
)


DUEL = Task(
    id="shuttle_duel",
    entry="shuttle_duel",
    spec=DUEL_SPEC,
    reference=DUEL_REFERENCE,
    visible=DUEL_VISIBLE,
    hidden=DUEL_HIDDEN,
    check=duel_check,
    gen=duel_gen,
    accepts=duel_accepts,
    forbid_mutation=True,
    candidates=[
        Candidate("duel_routes", "correct", dedent("""
            def shuttle_duel(shifts, turns):
                dock = len(shifts) + 1
                routes = {0: 0, dock: dock}
                for station, change in enumerate(shifts, start=1):
                    landing = station + change
                    if 0 <= landing <= dock:
                        routes[station] = landing
                positions = (0, 0)
                history = []
                for player, steps in turns:
                    origin = positions[player]
                    standing = positions[1 - player]
                    if origin != dock and steps and origin + steps in routes:
                        landing = routes[origin + steps]
                        if landing == standing and 0 < landing < dock:
                            standing = origin
                        positions = (landing, standing) if player == 0 else (standing, landing)
                    history.append(positions)
                return history
        """), "Precomputes permitted landings and advances an immutable pair of positions."),
        Candidate("duel_shuttles", "correct", dedent("""
            def shuttle_duel(shifts, turns):
                dock = len(shifts) + 1
                occupied = {}
                location = {0: 0, 1: 0}
                trace = []
                for player, distance in turns:
                    departure = location[player]
                    first = departure + distance
                    if departure != dock and distance and 0 <= first <= dock:
                        end = first if first in (0, dock) else first + shifts[first - 1]
                        if 0 <= end <= dock:
                            if departure not in (0, dock):
                                del occupied[departure]
                            displaced = occupied.get(end)
                            if displaced is not None:
                                location[displaced] = departure
                                if departure != 0:
                                    occupied[departure] = displaced
                            if end not in (0, dock):
                                occupied[end] = player
                            location[player] = end
                    trace.append((location[0], location[1]))
                return trace
        """), "Tracks which shuttle occupies each interior station and updates that index on moves."),
        Candidate("duel_steps", "correct", dedent("""
            def shuttle_duel(shifts, turns):
                belt = [0, *shifts, 0]
                finish = len(belt) - 1
                result = []
                first = second = 0
                for player, steps in turns:
                    if player == 1:
                        first, second = second, first
                    if steps != 0 and first < finish:
                        tentative = first + steps
                        if 0 <= tentative <= finish:
                            tentative += belt[tentative]
                            if 0 <= tentative <= finish:
                                if tentative == second and tentative not in (0, finish):
                                    second = first
                                first = tentative
                    if player == 1:
                        first, second = second, first
                    result.append((first, second))
                return result
        """), "Pads the conveyor table with neutral endpoints and puts the active shuttle first for each turn."),
        Candidate("duel_frames", "buggy", dedent("""
            def shuttle_duel(shifts, turns):
                finish = len(shifts) + 1
                positions = [0, 0]
                frames = []
                for player, steps in turns:
                    origin = positions[player]
                    target = origin + steps
                    if steps and origin < finish and 0 <= target <= finish:
                        if 0 < target < finish:
                            target += shifts[target - 1]
                        if 0 <= target <= finish:
                            other = 1 - player
                            if 0 < target < finish and positions[other] == target:
                                positions[other] = origin
                            positions[player] = target
                    frames.append(positions)
                return [tuple(frame) for frame in frames]
        """), "Saves the same mutable position list for every turn and converts it to tuples after play.",
                  witness=([0], [(0, 1), (0, 1)]), family="mutation"),
        Candidate("duel_departures", "buggy", dedent("""
            def shuttle_duel(shifts, turns):
                dock = len(shifts) + 1
                belts = [0, *shifts, 0]
                places = [0, 0]
                history = []
                for player, steps in turns:
                    start = places[player]
                    other = 1 - player
                    target = start + steps
                    if steps and 0 <= target <= dock:
                        target += belts[target]
                        if 0 <= target <= dock:
                            if target == places[other] and target not in (0, dock):
                                places[other] = start
                            places[player] = target
                    history.append(tuple(places))
                return history
        """), "Applies a valid backward move to a shuttle that is already docked.",
                  witness=([], [(0, 1), (0, -1)]), family="partial"),
        Candidate("duel_arrivals", "buggy", dedent("""
            def shuttle_duel(shifts, turns):
                finish = len(shifts) + 1
                offsets = [0, *shifts, 0]
                position = [0, 0]
                docked = set()
                trace = []
                for player, steps in turns:
                    start = position[player]
                    first = start + steps
                    if steps and player not in docked and 0 <= first <= finish:
                        landing = first + offsets[first]
                        if 0 <= landing <= finish:
                            other = 1 - player
                            if 0 < landing < finish and landing == position[other]:
                                position[other] = start
                            position[player] = landing
                            if first == finish:
                                docked.add(player)
                    trace.append(tuple(position))
                return trace
        """), "Marks a shuttle docked only when it reaches the dock directly.",
                  witness=([1, 1], [(0, 2), (0, -2)]), family="boundary"),
        Candidate("duel_transfers", "buggy", dedent("""
            def shuttle_duel(shifts, turns):
                finish = len(shifts) + 1
                belt = [0, *shifts, 0]
                position = [0, 0]
                report = []
                for player, distance in turns:
                    origin = position[player]
                    first = origin + distance
                    if distance and origin != finish and 0 <= first <= finish:
                        landing = first + belt[first]
                        if 0 <= landing <= finish:
                            other = 1 - player
                            if 0 < landing < finish and landing == position[other]:
                                transferred = origin + belt[origin]
                                position[other] = transferred if 0 <= transferred <= finish else origin
                            position[player] = landing
                    report.append(tuple(position))
                return report
        """), "Runs a conveyor on the displaced shuttle at its return position.",
                  witness=([1, -1, 0, 0], [(0, 1), (1, 3), (0, 1)]), family="algorithm"),
        Candidate("duel_endgame", "buggy", dedent("""
            def shuttle_duel(shifts, turns):
                finish = len(shifts) + 1
                offsets = [0, *shifts, 0]
                positions = [0, 0]
                history = []
                for player, steps in turns:
                    origin = positions[player]
                    target = origin + steps
                    if steps and origin != finish and 0 <= target <= finish:
                        target += offsets[target]
                        if 0 <= target <= finish:
                            other = 1 - player
                            if 0 < target < finish and positions[other] == target:
                                positions[other] = origin
                            positions[player] = target
                    history.append(tuple(positions))
                    if positions[0] == positions[1] == finish:
                        break
                return history
        """), "Stops recording turns once both shuttles have docked.",
                  witness=([], [(0, 1), (1, 1), (0, 0)]), family="boundary"),
    ],
)


TASKS = [INK, REVIEW, CACHE, DUEL]
