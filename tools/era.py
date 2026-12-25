"""Pack or inspect six-bit ПП-Урал-Эра fields (Y169–170, printed 166–167).

This is a field codec. Address operands can cross cell boundaries.
Input consists of octal pairs, named tags or addr=NNNN / number=NNNN.
"""

import argparse
import re

# Editorial English spellings of Table 4 and its two following mode codes.
TAGS = {
    "empty": 0o00,
    "dot": 0o15,
    "store": 0o16,
    "address": 0o17,
    "indexed": 0o20,
    "prime": 0o21,
    "open": 0o22,
    "close": 0o23,
    "end1": 0o24,
    "outer": 0o25,
    "predicate": 0o26,
    "zone": 0o27,
    "end": 0o30,
    "label": 0o31,
    "print": 0o32,
    "call": 0o33,
    "define": 0o34,
    "inner": 0o35,
    "unequal_abs": 0o36,
    "halt": 0o37,
    "integer": 0o40,
    "end2": 0o41,
    "native": 0o43,
    "float": 0o44,
    "fixed": 0o45,
}


def octal(text, width):
    if not re.fullmatch(r"[0-7]{%d}" % width, text):
        raise ValueError(f"expected {width} octal digits, got {text!r}")
    return int(text, 8)


def fields(tokens):
    for token in tokens:
        if token in TAGS:
            yield TAGS[token]
        elif token.startswith(("addr=", "number=")):
            name, digits = token.split("=", 1)
            n = octal(digits, 4)
            yield TAGS["address" if name == "addr" else "integer"]
            yield n >> 6
            yield n & 63
        else:
            yield octal(token, 2)


def pack(tokens):
    values = list(fields(tokens))
    if len(values) > 3 * 0o440:
        raise ValueError("input exceeds one 0440-cell segment")
    values.extend([0] * (-len(values) % 3))
    return [
        (a << 12) | (b << 6) | c
        for a, b, c in zip(values[::3], values[1::3], values[2::3])
    ]


def unpack(words):
    for word in words:
        if not 0 <= word < 1 << 18:
            raise ValueError("expected an 18-bit cell")
        yield from (word >> 12, (word >> 6) & 63, word & 63)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("pack", "unpack"))
    p.add_argument("tokens", nargs="+")
    args = p.parse_args()
    try:
        if args.action == "pack":
            print(" ".join(f"{word:06o}" for word in pack(args.tokens)))
        else:
            print(
                " ".join(
                    f"{pair:02o}" for pair in unpack(octal(x, 6) for x in args.tokens)
                )
            )
    except ValueError as exc:
        p.error(str(exc))
