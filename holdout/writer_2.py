import re
from textwrap import dedent

from taskforge.core import Candidate, Task


MASK_REFERENCE = dedent(r"""
    def mask_switches(text):
        masked = False
        output = []
        index = 0
        while index < len(text):
            if text.startswith("^hide;", index):
                masked = True
                index += 6
                continue
            if text.startswith("^show;", index):
                masked = False
                index += 6
                continue
            char = text[index]
            index += 2 if char == "^" and text.startswith("^", index + 1) else 1
            output.append("*" if masked and char not in " \t\n" else char)
        return "".join(output)
""")


def check_mask(args, out):
    if type(out) is not str:
        return False
    hidden = False
    pieces = []
    for token in re.split(r"(\^hide;|\^show;|\^\^)", args[0]):
        if token == "^hide;":
            hidden = True
        elif token == "^show;":
            hidden = False
        else:
            token = "^" if token == "^^" else token
            pieces.append(re.sub(r"[^ \t\n]", "*", token) if hidden else token)
    return out == "".join(pieces)


def gen_mask(r):
    pieces = [
        "^hide;", "^show;", "^^", "^", "^hi", "^HIDE;", "pay", "0",
        "\r\n", "\t", " ", "ñ", "🍋", "\u00a0", ";", "*",
    ]
    return ("".join(r.choice(pieces) for _ in range(r.randint(0, 30))),)


def accepts_mask(*args):
    return len(args) == 1 and type(args[0]) is str and len(args[0]) <= 1024


MASK_SWITCHES = dict(
    id="mask_switches",
    entry="mask_switches",
    spec=(
        "Given a Python string text of at most 1024 characters, return a string "
        "by reading text left to right with masking initially off. At each position, "
        "consume the full sequence '^hide;' to turn masking on or '^show;' to turn "
        "it off, emitting nothing for either. These directives are case sensitive "
        "and set the state even if it was already set that way. Consume '^^' as one "
        "literal caret. If none of those three sequences matches at the current "
        "position, consume just the current character as a literal, including any "
        "unmatched caret. Emit literals in the order consumed without interpreting "
        "them again. With masking off, emit each literal as itself. With masking "
        "on, emit one '*' per literal character except that ASCII space, tab and "
        "line feed are emitted as themselves. Masking persists across line breaks "
        "and can still be on at the end. Empty text returns the empty string."
    ),
    reference=MASK_REFERENCE,
    visible=[
        (("user ^hide;A B^show; approved",), "user * * approved"),
        (("^^hide; ^hide;ñ",), "^hide; *"),
    ],
    hidden=[
        (("",), ""),
        (("^hide;α\t🍋\nZ ^show;x",), "*\t*\n* x"),
        (("^show;a^hide;b^hide;c^show;d^show;e",), "a**de"),
        (("^^hide;^^^hide;Q^^R^show;^^",), "^hide;^***^"),
        (("go ^hide now; ^show? ^",), "go ^hide now; ^show? ^"),
        (("^hide;a\r\u00a0^show;b",), "***b"),
        (("^hide;one^show;^hide;two",), "******"),
        (("^hide;X^show;^^^",), "*^^"),
    ],
    check=check_mask,
    gen=gen_mask,
    accepts=accepts_mask,
)


MASK_SWITCHES_TASK = Task(
    **MASK_SWITCHES,
    candidates=[
        Candidate("event_split", "correct", dedent(r"""
            import re

            def mask_switches(text):
                result = []
                masking = False
                parts = re.split(r"(\^hide;|\^show;|\^\^)", text)
                result.extend(parts[:1])
                for token, following in zip(parts[1::2], parts[2::2]):
                    if token == "^^":
                        result.append("*" if masking else "^")
                    else:
                        masking = token == "^hide;"
                    if masking:
                        following = re.sub(r"[^ \t\n]", "*", following)
                    result.append(following)
                return "".join(result)
        """), "Alternates literal fragments with the controls captured by the split."),
        Candidate("caret_jump", "correct", dedent(r"""
            def mask_switches(text):
                output = []
                cursor = 0
                masked = False
                while cursor < len(text):
                    caret = text.find("^", cursor)
                    end = len(text) if caret < 0 else caret
                    span = text[cursor:end]
                    if masked:
                        span = "".join(ch if ch in " \t\n" else "*" for ch in span)
                    output.append(span)
                    if caret < 0:
                        break
                    cursor = caret + 1
                    if text.startswith("hide;", cursor):
                        masked = True
                        cursor += 5
                    elif text.startswith("show;", cursor):
                        masked = False
                        cursor += 5
                    else:
                        output.append("*" if masked else "^")
                        cursor += text.startswith("^", cursor)
                return "".join(output)
        """), "Jumps to caret positions and renders the intervening text in one step."),
        Candidate("position_walk", "correct", dedent(r"""
            def mask_switches(text):
                output = []
                masked = False
                resume = 0
                for position, char in enumerate(text):
                    if position < resume:
                        continue
                    if char == "^":
                        suffix = text[position + 1:position + 6]
                        if suffix in ("hide;", "show;"):
                            masked = suffix == "hide;"
                            resume = position + 6
                            continue
                        if suffix.startswith("^"):
                            resume = position + 2
                    output.append(char if not masked or char in " \t\n" else "*")
                return "".join(output)
        """), "Walks every input position and suppresses characters already consumed."),
        Candidate("horizontal_tab", "buggy", dedent(r"""
            import re

            def mask_switches(text):
                output = []
                active = False
                for token in re.findall(r"\^hide;|\^show;|\^\^|.", text, re.DOTALL):
                    if token == "^hide;" or token == "^show;":
                        active = token == "^hide;"
                    else:
                        literal = token[0]
                        output.append("*" if active and literal not in " \n" else literal)
                return "".join(output)
        """), "Masks horizontal tabs along with other non-space characters.",
                  family="boundary", witness=("^hide;\t",)),
        Candidate("toggle_controls", "buggy", dedent(r"""
            import re

            def mask_switches(text):
                output = []
                active = False
                for chunk in re.split(r"(\^hide;|\^show;|\^\^)", text):
                    if chunk == "^hide;" or chunk == "^show;":
                        active = not active
                        continue
                    literal = "^" if chunk == "^^" else chunk
                    if active:
                        literal = re.sub(r"[^ \t\n]", "*", literal)
                    output.append(literal)
                return "".join(output)
        """), "Treats both directives as toggles instead of setting their named states.",
                  family="algorithm", witness=("^show;A",)),
        Candidate("bom_prefix", "buggy", dedent(r"""
            import re

            def mask_switches(text):
                source = text.removeprefix("\ufeff")
                output = []
                active = False
                for token in re.findall(r"\^hide;|\^show;|\^\^|.", source, re.DOTALL):
                    if token in ("^hide;", "^show;"):
                        active = token == "^hide;"
                        continue
                    char = token[0]
                    output.append("*" if active and char not in " \t\n" else char)
                return "".join(output)
        """), "Strips a leading byte-order mark even though it is a literal character.",
                  family="boundary", witness=("\ufeffstart",)),
        Candidate("end_terminator", "buggy", dedent(r"""
            import re

            def mask_switches(text):
                output = []
                masking = False
                pattern = r"\^(?:hide|show)(?:;|\Z)|\^\^|."
                for token in re.findall(pattern, text, re.DOTALL):
                    if len(token) > 2:
                        masking = token.startswith("^hide")
                    else:
                        literal = token[0]
                        output.append("*" if masking and literal not in " \t\n" else literal)
                return "".join(output)
        """), "Accepts the end of the string in place of a directive's final semicolon.",
                  family="partial", witness=("done ^hide",)),
        Candidate("unicode_breaks", "buggy", dedent(r"""
            def mask_switches(text):
                switches = {"^hide;": True, "^show;": False}
                output = []
                masking = False
                remaining = text
                while remaining:
                    directive = remaining[:6]
                    if directive in switches:
                        masking = switches[directive]
                        remaining = remaining[6:]
                        continue
                    char = remaining[0]
                    width = 2 if remaining.startswith("^^") else 1
                    remaining = remaining[width:]
                    output.append(char if not masking or char in " \t\n\u2028\u2029" else "*")
                return "".join(output)
        """), "Also preserves Unicode line and paragraph separators when masking.",
                  family="boundary", witness=("^hide;\u2028",)),
    ],
)


FRAME_REFERENCE = dedent("""
    def unpack_fields(text):
        fields = []
        start = 0
        while start < len(text):
            separator = text.find("|", start)
            if separator == -1 or separator == start:
                return None
            header = text[start:separator]
            if any(char < "0" or char > "9" for char in header):
                return None
            start = separator + 1
            stop = start + int(header)
            if stop > len(text):
                return None
            fields.append(text[start:stop])
            start = stop
        return fields
""")


def check_frames(args, out):
    text, = args
    expected = []
    offset = 0
    while offset < len(text):
        length, bar, suffix = text[offset:].partition("|")
        if not bar or not length or not length.isascii() or not length.isdecimal():
            return out is None
        size = int(length)
        if size > len(suffix):
            return out is None
        expected.append(suffix[:size])
        offset += len(length) + 1 + size
    return (
        type(out) is list
        and all(type(field) is str for field in out)
        and out == expected
    )


def gen_frames(r):
    payload_chars = "aQz019|\t\né雪🍋"
    fields = []
    for _ in range(r.randrange(12)):
        value = "".join(r.choices(payload_chars, k=r.randrange(18)))
        header = "0" * r.randrange(4) + str(len(value))
        fields.append(header + "|" + value)
    text = "".join(fields)
    mode = r.randrange(8)
    if mode == 0:
        text += r.choice(["|", "-1|a", "5|", "３|abc", " 0|", "5"])
    elif mode == 1 and text:
        text = text[:r.randrange(len(text))]
    return (text,)


def accepts_frames(*args):
    return len(args) == 1 and type(args[0]) is str and len(args[0]) <= 1024


UNPACK_FIELDS = dict(
    id="unpack_fields",
    entry="unpack_fields",
    spec=(
        "Given a Python string text of at most 1024 characters, decode it as "
        "a concatenation of fields. Each field starts with one or more ASCII "
        "digits 0 through 9, immediately followed by a vertical bar '|'. The "
        "digits express a nonnegative length in decimal, with leading zeros "
        "allowed. Exactly that many Python string characters after the bar form "
        "the payload, including any whitespace, digits or bars in that span. "
        "A zero length yields an empty payload. The next field, if any, starts "
        "immediately after the payload. If at any point the header or bar is "
        "missing or malformed, or too few characters remain for the payload, "
        "return None for the whole string. No whitespace is skipped. Otherwise "
        "return a list of payload strings in their original order, keeping "
        "duplicates and exact case. Empty text returns an empty list."
    ),
    reference=FRAME_REFERENCE,
    visible=[
        (("3|A|B0|1|z",), ["A|B", "", "z"]),
        (("1|a4|xy",), None),
    ],
    hidden=[
        (("",), []),
        (("0|00|01|A1|A",), ["", "", "A", "A"]),
        (("4|é🍋|90|3|x\ny",), ["é🍋|9", "", "x\ny"]),
        (("12|abcdefghijkl1|Z",), ["abcdefghijkl", "Z"]),
        (("1|x2|y",), None),
        (("1|x3",), None),
        (("|abc",), None),
        (("1|x 1|y",), None),
        (("1|x２|yz",), None),
    ],
    check=check_frames,
    gen=gen_frames,
    accepts=accepts_frames,
)


UNPACK_FIELDS_TASK = Task(
    **UNPACK_FIELDS,
    candidates=[
        Candidate("length_regex", "correct", dedent(r"""
            import re

            def unpack_fields(text):
                header = re.compile(r"([0-9]+)\|")
                position = 0
                result = []
                while position < len(text):
                    match = header.match(text, position)
                    if match is None:
                        return None
                    start = match.end()
                    position = start + int(match[1])
                    if position > len(text):
                        return None
                    result.append(text[start:position])
                return result
        """), "Matches each header at the cursor and slices by the decoded length."),
        Candidate("header_state", "correct", dedent(r"""
            def unpack_fields(text):
                fields = []
                digits = False
                length = 0
                end = 0
                for index, char in enumerate(text):
                    if index < end:
                        continue
                    if "0" <= char <= "9":
                        length = length * 10 + ord(char) - ord("0")
                        digits = True
                    elif char == "|" and digits:
                        end = index + 1 + length
                        if end > len(text):
                            return None
                        fields.append(text[index + 1:end])
                        digits = False
                        length = 0
                    else:
                        return None
                return None if digits else fields
        """), "Accumulates header digits by hand and skips characters inside the payload."),
        Candidate("iterator_frames", "correct", dedent(r"""
            from itertools import islice

            def unpack_fields(text):
                stream = iter(text)
                fields = []
                for first in stream:
                    header = [first]
                    for char in stream:
                        if char == "|":
                            break
                        header.append(char)
                    else:
                        return None
                    digits = "".join(header)
                    if not digits.isascii() or not digits.isdecimal():
                        return None
                    length = int(digits)
                    if length > len(text):
                        return None
                    payload = "".join(islice(stream, length))
                    if len(payload) != length:
                        return None
                    fields.append(payload)
                return fields
        """), "Consumes one header and its payload from a shared iterator."),
        Candidate("integer_header", "buggy", dedent(r"""
            def unpack_fields(text):
                fields = []
                suffix = text
                while suffix:
                    header, separator, rest = suffix.partition("|")
                    if not separator:
                        return None
                    try:
                        length = int(header)
                    except ValueError:
                        return None
                    if not 0 <= length <= len(rest):
                        return None
                    fields.append(rest[:length])
                    suffix = rest[length:]
                return fields
        """), "Accepts extra integer spellings such as signs, whitespace and Unicode digits.",
                  family="partial", witness=("+1|A",)),
        Candidate("encoded_payload", "buggy", dedent(r"""
            def unpack_fields(text):
                fields = []
                data = text.encode("utf-8", "surrogatepass")
                while data:
                    header, bar, rest = data.partition(b"|")
                    if not bar or not header.isdigit():
                        return None
                    length = int(header)
                    if length > len(rest):
                        return None
                    try:
                        fields.append(rest[:length].decode("utf-8", "surrogatepass"))
                    except UnicodeDecodeError:
                        return None
                    data = rest[length:]
                return fields
        """), "Interprets lengths as UTF-8 bytes rather than Python characters.",
                  family="algorithm", witness=("1|é",)),
        Candidate("bounded_counter", "buggy", dedent(r"""
            import re

            def unpack_fields(text):
                pattern = re.compile(r"([0-9]+)\|")
                fields = []
                start = 0
                while start < len(text):
                    match = pattern.match(text, start)
                    if not match:
                        return None
                    length = int(match[1]) & 0xffff
                    start = match.end()
                    stop = start + length
                    if stop > len(text):
                        return None
                    fields.append(text[start:stop])
                    start = stop
                return fields
        """), "Stores the decimal length in a wrapping 16-bit counter.",
                  family="numeric", witness=("65536|",)),
        Candidate("strip_terminator", "buggy", dedent(r"""
            def unpack_fields(text):
                remaining = text.rstrip("\r\n")
                fields = []
                while remaining:
                    number, separator, payload = remaining.partition("|")
                    if not separator or not number.isascii() or not number.isdecimal():
                        return None
                    length = int(number)
                    if length > len(payload):
                        return None
                    fields.append(payload[:length])
                    remaining = payload[length:]
                return fields
        """), "Treats final line endings as transport framing and discards them.",
                  family="boundary", witness=("1|\n",)),
        Candidate("terminal_empties", "buggy", dedent(r"""
            import re

            def unpack_fields(text):
                header = re.compile(r"([0-9]+)\|")
                cursor = 0
                fields = []
                while cursor < len(text):
                    match = header.match(text, cursor)
                    if match is None:
                        return None
                    cursor = match.end()
                    end = cursor + int(match[1])
                    if end > len(text):
                        return None
                    fields.append(text[cursor:end])
                    cursor = end
                while fields and not fields[-1]:
                    fields.pop()
                return fields
        """), "Drops trailing empty fields as if they were padding.",
                  family="partial", witness=("1|a0|",)),
    ],
)


EDIT_REFERENCE = dedent(r"""
    import re

    def fold_edits(rows):
        live = {}
        for row in rows:
            name, op, value = re.fullmatch(r"([A-Za-z][A-Za-z0-9_]*)(\+=|=|!)(.*)", row, re.DOTALL).groups()
            key = name.lower()
            if op == "!":
                live.pop(key, None)
                continue
            spelling, previous = live.get(key, (name, ""))
            live[key] = (spelling, previous + value if op == "+=" else value)
        return list(live.values())
""")


def check_edits(args, out):
    if type(out) is not list or any(
        type(pair) is not tuple or len(pair) != 2
        or any(type(part) is not str for part in pair)
        for pair in out
    ):
        return False
    fields = []
    for row in args[0]:
        head, equals, value = row.partition("=")
        name = head.removesuffix("+") if equals else head[:-1]
        key = name.lower()
        position = next(
            (i for i, (spelling, _) in enumerate(fields) if spelling.lower() == key),
            len(fields),
        )
        if not equals:
            if position < len(fields):
                del fields[position]
        elif position == len(fields):
            fields.append((name, value))
        else:
            spelling, previous = fields[position]
            fields[position] = (spelling, previous + value if head.endswith("+") else value)
    return out == fields


def gen_edits(r):
    rows = []
    values = ["", "tea", "0", "  ", "+=!", "é", "🍋", "a\tb", "\n", "x=y", "ON"]
    for _ in range(r.randrange(29)):
        key = r.choice(["Label", "a", "A1_b", "a1b", "proof", "Zone2", "Note"])
        name = "".join(ch.upper() if r.randrange(2) else ch.lower() for ch in key)
        operator = r.choice(["=", "=", "+=", "+=", "!"])
        value = "" if operator == "!" else r.choice(values)
        rows.append(name + operator + value)
    return (rows,)


def accepts_edits(*args):
    return (
        len(args) == 1 and type(args[0]) is list and len(args[0]) <= 64
        and all(
            type(row) is str and len(row) <= 160
            and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(?:(?:\+=|=)[\s\S]*|!)", row)
            is not None
            for row in args[0]
        )
    )


FOLD_EDITS = dict(
    id="fold_edits",
    entry="fold_edits",
    spec=(
        "Given a Python list rows of at most 64 strings, replay its field edits "
        "from first to last on an initially empty record. Each row has at most "
        "160 characters and is of the form name=value, name+=value, or name! "
        "with no characters after the ! in the deletion form. A name starts "
        "with an ASCII letter and continues with zero or more ASCII letters, "
        "digits 0 through 9, or underscores. In the first two forms, value "
        "is the entire string after the operator. It can be empty and is "
        "used exactly as written, including whitespace and any punctuation. "
        "Names are compared without regard to ASCII letter case. '=' sets "
        "the value and '+=' concatenates value to the end of the current "
        "value. Either operation creates an absent field, with an empty "
        "previous value for '+='. '!' deletes the field if present and "
        "does nothing otherwise. Return a list of two-element tuples "
        "(name, value), both elements strings, for the surviving fields. "
        "Use the name spelling and order from their creation. Updating a "
        "live field keeps its spelling and position. Creating a field "
        "after deletion uses the new spelling and places it at the end. "
        "An empty input gives an empty list. Do not modify rows."
    ),
    reference=EDIT_REFERENCE,
    visible=[
        ((["Tag=ab", "TAG+= c", "cost=2"],), [("Tag", "ab c"), ("cost", "2")]),
        ((["a=1", "B=2", "a!", "A+=3"],), [("B", "2"), ("A", "3")]),
    ],
    hidden=[
        (([],), []),
        ((["Z=top", "a=low", "B=mid"],), [("Z", "top"), ("a", "low"), ("B", "mid")]),
        ((["Side=one", "sIDE+=:two", "Ceil=up", "SIDE=reset", "side+=!"],),
         [("Side", "reset!"), ("Ceil", "up")]),
        ((["x!", "Blue+=new", "bLue+=er", "Gone!"],), [("Blue", "newer")]),
        ((["A=old", "B=stay", "a!", "a+=new", "A+=!"],), [("B", "stay"), ("a", "new!")]),
        ((["A=", "B+=", "a+="],), [("A", ""), ("B", "")]),
        ((["Name=  =x+=!\n\t", "NAME+=🍋 ", "Other=one=two"],),
         [("Name", "  =x+=!\n\t🍋 "), ("Other", "one=two")]),
        ((["q1_x=0", "Q1_X!", "Next=Y", "q1_x=2"],),
         [("Next", "Y"), ("q1_x", "2")]),
    ],
    check=check_edits,
    gen=gen_edits,
    accepts=accepts_edits,
    forbid_mutation=True,
)


FOLD_EDITS_TASK = Task(
    **FOLD_EDITS,
    candidates=[
        Candidate("ordered_record", "correct", dedent("""
            def fold_edits(rows):
                record = {}
                for row in rows:
                    head, equals, value = row.partition("=")
                    if not equals:
                        record.pop(head[:-1].lower(), None)
                        continue
                    append = head.endswith("+")
                    name = head[:-1] if append else head
                    key = name.lower()
                    spelling, old = record.get(key, (name, ""))
                    record[key] = (spelling, old + value if append else value)
                return list(record.values())
        """), "Updates a dict in insertion order with the spelling from the current creation."),
        Candidate("field_histories", "correct", dedent(r"""
            import re
            from collections import defaultdict

            def fold_edits(rows):
                edits = defaultdict(list)
                for index, row in enumerate(rows):
                    name, op, value = re.fullmatch(r"(\w+)(\+=|=|!)(.*)", row, re.DOTALL).groups()
                    edits[name.lower()].append((index, name, op, value))
                live = []
                for history in edits.values():
                    start = max((i + 1 for i, entry in enumerate(history) if entry[2] == "!"), default=0)
                    current = history[start:]
                    if not current:
                        continue
                    index, spelling, _, _ = current[0]
                    fragments = []
                    for _, _, op, value in current:
                        if op == "=":
                            fragments.clear()
                        fragments.append(value)
                    live.append((index, spelling, "".join(fragments)))
                live.sort()
                return [(spelling, value) for _, spelling, value in live]
        """), "Resolves each field's history after its last deletion and sorts surviving creations by index."),
        Candidate("active_positions", "correct", dedent("""
            def fold_edits(rows):
                names = []
                values = []
                keys = []
                for row in rows:
                    left, equals, value = row.partition("=")
                    append = left.endswith("+")
                    name = left[:-1] if append or not equals else left
                    key = name.lower()
                    if key not in keys:
                        if equals:
                            keys.append(key)
                            names.append(name)
                            values.append(value)
                        continue
                    index = keys.index(key)
                    if equals:
                        values[index] = values[index] + value if append else value
                    else:
                        keys.pop(index)
                        names.pop(index)
                        values.pop(index)
                return list(zip(names, values))
        """), "Tracks positions explicitly in parallel lists and removes fields in place from those lists."),
        Candidate("name_sort", "buggy", dedent("""
            def fold_edits(rows):
                fields = {}
                for row in rows:
                    head, equals, tail = row.partition("=")
                    if not equals:
                        fields.pop(head[:-1].lower(), None)
                        continue
                    add = head.endswith("+")
                    name = head[:-1] if add else head
                    key = name.lower()
                    label, current = fields.get(key, (name, ""))
                    fields[key] = (label, current + tail if add else tail)
                return [fields[key] for key in sorted(fields)]
        """), "Returns fields in alphabetical order instead of creation order.",
                  family="ordering", witness=(["z=1", "a=2"],)),
        Candidate("edit_stack", "buggy", dedent(r"""
            import re

            def fold_edits(rows):
                pending = rows
                pending.reverse()
                fields = {}
                while pending:
                    name, op, value = re.fullmatch(r"(\w+)(\+=|=|!)(.*)", pending.pop(), re.DOTALL).groups()
                    key = name.lower()
                    if op == "!":
                        fields.pop(key, None)
                    else:
                        spelling, old = fields.get(key, (name, ""))
                        fields[key] = (spelling, old + value if op == "+=" else value)
                return list(fields.values())
        """), "Uses the caller's list as a stack and drains it while replaying the edits.",
                  family="mutation", witness=(["a=1"],)),
        Candidate("escaped_payloads", "buggy", dedent(r"""
            def fold_edits(rows):
                fields = {}
                for row in rows:
                    head, bar, value = row.partition("=")
                    if not bar:
                        fields.pop(head[:-1].lower(), None)
                        continue
                    append = head.endswith("+")
                    name = head[:-1] if append else head
                    key = name.lower()
                    spelling, previous = fields.get(key, (name, ""))
                    value = value.replace("\\n", "\n").replace("\\t", "\t")
                    fields[key] = (spelling, previous + value if append else value)
                return list(fields.values())
        """), "Expands escape-like text in values that must be copied literally.",
                  family="partial", witness=([r"m=\n"],)),
        Candidate("identifier_key", "buggy", dedent(r"""
            import re

            def fold_edits(rows):
                pattern = re.compile(r"(\w+)(\+=|=|!)(.*)", re.DOTALL)
                fields = {}
                for row in rows:
                    name, op, value = pattern.fullmatch(row).groups()
                    key = name.lower().replace("_", "")
                    if op == "!":
                        fields.pop(key, None)
                    else:
                        label, old = fields.get(key, (name, ""))
                        fields[key] = (label, old + value if op == "+=" else value)
                return list(fields.values())
        """), "Treats underscores as stylistic and conflates otherwise distinct names.",
                  family="algorithm", witness=(["a_b=X", "ab=Y"],)),
        Candidate("append_buffers", "buggy", dedent("""
            def fold_edits(rows):
                fields = {}
                additions = {}
                for row in rows:
                    head, equal, value = row.partition("=")
                    if not equal:
                        fields.pop(head[:-1].lower(), None)
                        continue
                    append = head.endswith("+")
                    name = head[:-1] if append else head
                    key = name.lower()
                    label, base = fields.get(key, (name, ""))
                    if append:
                        fields[key] = (label, base)
                        additions.setdefault(key, []).append(value)
                    else:
                        fields[key] = (label, value)
                        additions.pop(key, None)
                return [(label, base + "".join(additions.get(key, ())))
                        for key, (label, base) in fields.items()]
        """), "Deletes the base field while leaving buffered appends for the same name.",
                  family="algorithm", witness=(["x=A", "x+=B", "x!", "x+=C"],)),
    ],
)


CELL_REFERENCE = dedent("""
    def fit_cells(pattern, cells):
        if len(pattern) != len(cells):
            return None
        bindings = {}
        exclusions = []
        for rule, cell in zip(pattern, cells):
            kind, operand = rule[0], rule[1:]
            if kind == "=" and cell != operand:
                return None
            if kind == "+" and bindings.setdefault(operand, cell) != cell:
                return None
            if kind == "-":
                exclusions.append((operand, cell))
        for name, value in exclusions:
            if name not in bindings or bindings[name] == value:
                return None
        return bindings
""")


def check_cells(args, out):
    pattern, cells = args
    if len(pattern) != len(cells):
        return out is None
    bindings = {}
    for rule, cell in zip(pattern, cells):
        if rule.startswith("+"):
            bindings[rule[1:]] = cell
    for rule, cell in zip(pattern, cells):
        if rule.startswith("=") and cell != rule[1:]:
            return out is None
        if rule.startswith("+") and cell != bindings[rule[1:]]:
            return out is None
        if rule.startswith("-") and bindings.get(rule[1:], cell) == cell:
            return out is None
    return (
        type(out) is dict
        and all(type(k) is str and type(v) is str for k, v in out.items())
        and out == bindings
    )


def gen_cells(r):
    names = ["x", "y", "id12", "mark"]
    values = ["", "A", "a", "x+y", " mark ", "0", "❄", "two\nlines", "Blue", "_"]
    pattern = []
    cells = []
    bindings = {}
    kinds = ["_", "=", "+", "+", "-"]
    for _ in range(r.randrange(22)):
        kind = r.choice(kinds)
        value = r.choice(values)
        if kind == "_":
            rule = "_"
        elif kind == "=":
            rule = "=" + value
        else:
            name = r.choice(names)
            rule = kind + name
            if kind == "+":
                if name not in bindings:
                    bindings[name] = value
                value = bindings[name]
        pattern.append(rule)
        cells.append(value)
    if not r.randrange(5) and cells:
        index = r.randrange(len(cells))
        cells[index] = r.choice(values)
    if not r.randrange(10):
        cells.append(r.choice(values))
    return (tuple(pattern), tuple(cells))


def accepts_cells(*args):
    return (
        len(args) == 2 and all(type(arg) is tuple and len(arg) <= 64 for arg in args)
        and all(
            type(rule) is str and len(rule) <= 80
            and re.fullmatch(r"_|=[\s\S]*|[+-][a-z][a-z0-9]*", rule) is not None
            for rule in args[0]
        )
        and all(type(cell) is str and len(cell) <= 80 for cell in args[1])
    )


FIT_CELLS = dict(
    id="fit_cells",
    entry="fit_cells",
    spec=(
        "Given two Python tuples, pattern and cells, match the rules in "
        "pattern to the strings in cells at the same positions. Each tuple "
        "has at most 64 elements and all elements are strings of at most 80 "
        "characters. Each rule is one of '_', '=literal', '+name', or "
        "'-name'. A name is a lowercase ASCII letter followed by zero or "
        "more lowercase ASCII letters or digits 0 through 9. A literal is "
        "everything after the '=' and can be empty. If the tuple lengths "
        "differ, return None. '_' accepts any cell. '=literal' requires "
        "the cell to equal literal. Each '+name' captures the cell for name "
        "and all '+name' occurrences for the same name must capture the "
        "same value. Each '-name' requires at least one '+name' in the "
        "pattern and requires its own cell to differ from that name's "
        "captured value. The capture can occur before or after the "
        "'-name' rule. Different names may capture the same value. All "
        "cell comparisons are exact and case sensitive, including "
        "whitespace. If any rule fails, return None. Otherwise return "
        "a dict mapping each captured name string to its cell string, "
        "with no requirement on key order. Two empty tuples match and "
        "return an empty dict."
    ),
    reference=CELL_REFERENCE,
    visible=[
        ((("-color", "+color", "=go"), ("orange", "red", "go")), {"color": "red"}),
        ((("+q", "_", "+q"), ("hi", "ignored", "bye")), None),
    ],
    hidden=[
        (((), ()), {}),
        ((("_",), ()), None),
        ((("= a= ", "_", "="), (" a= ", "blue\n", "")), {}),
        ((("+n1", "+z", "+n1", "-z"), ("E", "E", "E", "F")), {"n1": "E", "z": "E"}),
        ((("+v", "+v"), ("red", "blue")), None),
        ((("-a", "+b", "+a", "-a"), ("B", "D", "A", "D")), {"b": "D", "a": "A"}),
        ((("-x", "+x"), ("same", "same")), None),
        ((("+z", "-x"), ("yellow", "purple")), None),
        ((("=Ab",), ("ab",)), None),
    ],
    check=check_cells,
    gen=gen_cells,
    accepts=accepts_cells,
)


FIT_CELLS_TASK = Task(
    **FIT_CELLS,
    candidates=[
        Candidate("capture_lookup", "correct", dedent("""
            def fit_cells(pattern, cells):
                if len(pattern) != len(cells):
                    return None
                output = {}
                for index, rule in enumerate(pattern):
                    cell = cells[index]
                    operator, operand = rule[0], rule[1:]
                    if operator == "=" and cell != operand:
                        return None
                    if operator in "+-":
                        try:
                            first = pattern.index("+" + operand)
                        except ValueError:
                            return None
                        captured = cells[first]
                        if operator == "+":
                            if captured != cell:
                                return None
                            output[operand] = captured
                        elif captured == cell:
                            return None
                return output
        """), "Looks up the first capture directly in the pattern whenever a rule names it."),
        Candidate("capture_priority", "correct", dedent("""
            def fit_cells(pattern, cells):
                if len(pattern) != len(cells):
                    return None
                instructions = sorted(zip(pattern, cells), key=lambda pair: pair[0][0] != "+")
                result = {}
                for rule, cell in instructions:
                    code, operand = rule[0], rule[1:]
                    if code == "+":
                        if operand in result and result[operand] != cell:
                            return None
                        result[operand] = cell
                    elif code == "=":
                        if operand != cell:
                            return None
                    elif code == "-" and (operand not in result or cell == result[operand]):
                        return None
                return result
        """), "Orders all captures ahead of the other rules, preserving their relative order."),
        Candidate("value_index", "correct", dedent("""
            from collections import defaultdict

            def fit_cells(pattern, cells):
                if len(pattern) != len(cells):
                    return None
                names_by_value = defaultdict(set)
                names = {}
                guards = []
                for rule, cell in zip(pattern, cells):
                    operator, name = rule[0], rule[1:]
                    if operator == "+":
                        if name in names and name not in names_by_value[cell]:
                            return None
                        names[name] = cell
                        names_by_value[cell].add(name)
                    elif operator == "-":
                        guards.append((name, cell))
                    elif operator == "=" and name != cell:
                        return None
                for name, cell in guards:
                    if name not in names or name in names_by_value.get(cell, ()):
                        return None
                return names
        """), "Indexes capture names by cell value and uses membership to test exclusions."),
        Candidate("paired_positions", "buggy", dedent("""
            def fit_cells(pattern, cells):
                pairs = list(zip(pattern, cells))
                output = {rule[1:]: cell for rule, cell in pairs if rule.startswith("+")}
                for rule, cell in pairs:
                    op, arg = rule[0], rule[1:]
                    if op == "=" and arg != cell:
                        return None
                    if op == "+" and output[arg] != cell:
                        return None
                    if op == "-" and output.get(arg, cell) == cell:
                        return None
                return output
        """), "Uses zip without checking whether either argument had unpaired elements.",
                  family="boundary", witness=(("_",), ())),
        Candidate("shared_exclusions", "buggy", dedent("""
            def fit_cells(pattern, cells):
                if len(pattern) != len(cells):
                    return None
                captures = {}
                guards = []
                for rule, cell in zip(pattern, cells):
                    op, target = rule[0], rule[1:]
                    if op == "=" and target != cell:
                        return None
                    if op == "+" and captures.setdefault(target, cell) != cell:
                        return None
                    if op == "-":
                        guards.append((target, cell))
                values = set(captures.values())
                if any(name not in captures or cell in values for name, cell in guards):
                    return None
                return captures
        """), "Tests each guard against all captured values instead of the named capture only.",
                  family="algorithm", witness=(("+x", "+y", "-x"), ("a", "b", "b"))),
        Candidate("expression_literals", "buggy", dedent("""
            import re

            def fit_cells(pattern, cells):
                if len(pattern) != len(cells):
                    return None
                bindings = {}
                excluded = []
                for rule, cell in zip(pattern, cells):
                    operator, operand = rule[0], rule[1:]
                    if operator == "=" and re.fullmatch(operand, cell) is None:
                        return None
                    if operator == "+" and bindings.setdefault(operand, cell) != cell:
                        return None
                    if operator == "-":
                        excluded.append((operand, cell))
                for name, cell in excluded:
                    if bindings.get(name, cell) == cell:
                        return None
                return bindings
        """), "Interprets literal rules as regular expressions.",
                  family="algorithm", witness=(("=a.b",), ("acb",))),
        Candidate("nonempty_wildcard", "buggy", dedent("""
            def fit_cells(pattern, cells):
                if len(pattern) != len(cells):
                    return None
                result = {}
                for rule, cell in zip(pattern, cells):
                    if rule[0] == "+" and result.setdefault(rule[1:], cell) != cell:
                        return None
                for rule, cell in zip(pattern, cells):
                    op, operand = rule[0], rule[1:]
                    if op == "=" and cell != operand:
                        return None
                    if op == "-" and result.get(operand, cell) == cell:
                        return None
                    if op == "_" and not cell:
                        return None
                return result
        """), "Requires a nonempty cell for a wildcard match.",
                  family="partial", witness=(("_",), ("",))),
        Candidate("numbered_names", "buggy", dedent("""
            def fit_cells(pattern, cells):
                if len(pattern) != len(cells):
                    return None
                captures = {}
                guards = []
                for rule, cell in zip(pattern, cells):
                    op, arg = rule[0], rule[1:]
                    if op == "=" and arg != cell:
                        return None
                    if op in "+-":
                        stem = arg.rstrip("0123456789")
                        digits = arg[len(stem):]
                        name = stem + str(int(digits)) if digits else stem
                        if op == "+" and captures.setdefault(name, cell) != cell:
                            return None
                        if op == "-":
                            guards.append((name, cell))
                if any(captures.get(name, cell) == cell for name, cell in guards):
                    return None
                return captures
        """), "Canonicalizes trailing digits as numbers, discarding significant zeros in names.",
                  family="numeric", witness=(("+t01",), ("v",))),
    ],
)


TASKS = [MASK_SWITCHES_TASK, UNPACK_FIELDS_TASK, FOLD_EDITS_TASK, FIT_CELLS_TASK]
