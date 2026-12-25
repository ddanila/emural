"""Build programs or inspect six-bit ПП-Урал-Эра fields (Y169–170, printed 166–167).

The pack and unpack commands operate on fields across cell boundaries.
Input consists of octal pairs, named tags or addr=NNNN / number=NNNN.
"""

import argparse
import re
from pathlib import Path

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
    if not re.fullmatch(rf"[0-7]{{{width}}}", text):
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
    actions = p.add_subparsers(dest="action", required=True)
    for name in ("pack", "unpack"):
        actions.add_parser(name).add_argument("tokens", nargs="+")
    build = actions.add_parser("build")
    build.add_argument("source", type=Path)
    build.add_argument("-o", type=Path, required=True)
    build.add_argument("--data", type=Path)
    build.add_argument("--routine", metavar="NAME@BASE")
    build.add_argument("--verify", metavar="URAL_RUN")
    args = p.parse_args()
    try:
        if args.action == "build":
            import era_job

            era_job.build(args.source, args.o, args.verify, args.data, args.routine)
        elif args.action == "pack":
            print(" ".join(f"{word:06o}" for word in pack(args.tokens)))
        else:
            print(
                " ".join(
                    f"{pair:02o}" for pair in unpack(octal(x, 6) for x in args.tokens)
                )
            )
    except (OSError, ValueError) as exc:
        p.error(str(exc))
