"""Directed CPU checks from the technical description. All instruction words are octal."""

import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path("tools").resolve()))
import ural

sign = 1 << 35


def run(commands, data=None, flags=()):
    mem = dict(enumerate(commands + [0o370000], 0o20))
    for a, w in (data or {}).items():
        mem[a], mem[a + 1] = w >> 18, w & 0o777777
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "probe.mem"
        trace = path.with_suffix(".trace")
        path.write_text(ural.image(0o20, mem))
        result = json.loads(
            subprocess.check_output(
                [sys.argv[1], path, "--trace", trace, "--max-tacts", "100", *flags],
                timeout=5,
            )
        )
        assert result["reason"] == "halt"
        return [
            tuple(int(x, 8) for x in l.split()[2:])
            for l in trace.read_text().splitlines()
            if " state " in l
        ][:-1]


def probes():
    # 01/03/04/26 then 05. A negative result with a positive operand
    # must leave its magnitude and the result sign for multiplication.
    for op, x, y in [
        (1, sign + sign // 2, sign // 4),
        (3, 0, sign // 4),
        (4, 0, sign // 4),
        (0o26, sign + sign // 2, sign // 4),
    ]:
        t = run(
            [0o024100, op << 12 | 0o4102, 0o054104],
            {0o100: x, 0o102: y, 0o104: sign // 2},
        )
        yield (
            f"chain-{op:o}",
            (t[1][4], t[2][3]),
            (sign + y, 4 * sign - 1 - 3 * sign // 8),
        )
    for op in [0o10, 0o12, 0o13, 0o14]:
        x, y = 0o123456765432, 0o400001000111
        t = run([0o024100, op << 12 | 0o4102], {0o100: x, 0o102: y})
        yield (
            f"logic-R-{op:o}",
            t[-1][4],
            {0o10: sign + x, 0o12: x & y, 0o13: x | y, 0o14: x ^ y}[op],
        )
    for op in [0o12, 0o13, 0o14]:
        x, y = 0o377777703707, 0o777777
        t = run([0o024100, op << 12 | 0o103], {0o100: x, 0o102: y})
        yield f"odd-{op:o}", t[-1][3], {0o12: x & y, 0o13: x | y, 0o14: x ^ y}[op]
    yield "constant", run([0o204107])[-1][4], sign + (0o107 << 18)
    for value in (0, sign, 1, sign // 2, sign // 2 + 1):
        t = run([0o200001, 0o174100, 0o110000], {0o100: value})
        bits = (value << 1) % (2 * sign)
        yield (
            f"shift-{value:o}",
            (t[-1][4], t[-1][5] & 1),
            (bits, int(bits % (sign) == 0)),
        )
    # M106 and M114. Full cell 4000 comprises writable halves 0000 and 0001.
    t = run([0o200007, 0o160000, 0o020000, 0o024000])
    yield "cell-zero", (t[-2][3], t[-1][3]), (7 << 18, 7 << 18)
    t = run(
        [0o024100, 0o164000, 0o020000, 0o020001, 0o200000, 0o164000, 0o024000],
        {0o100: 0o123456234567},
    )
    yield (
        "cell-zero-pair",
        (t[2][3], t[3][3], t[-1][3]),
        (0o123456 << 18, 0o234567 << 18, 0),
    )
    # Characterize fallback cases separately from historically confirmed results.
    for a in (0, sign):
        for b in (0, sign):
            cmp_state = run([0o024100, 0o144102], {0o100: a, 0o102: b})[-1]
            yield (
                f"xor-zeros-{a:o}-{b:o}",
                (cmp_state[4], cmp_state[5] & 1),
                (a ^ b, int(a != b)),
            )
            for op in (6, 7):
                t = run(
                    [0o024100, op << 12 | 0o4102], {0o100: a, 0o102: b}, ["--block-phi"]
                )
                yield (
                    f"zeros-{op}-{a:o}-{b:o}",
                    (t[-1][3], t[-1][5] & 2),
                    (4 * sign - 1 if a != b else 0, 2 if op == 7 else 0),
                )
    for a in (0, sign):
        for b in (sign // 2, sign + sign // 2):
            minus = bool((a ^ b) & sign)
            for op in (6, 7):
                t = run([0o024100, op << 12 | 0o4102], {0o100: a, 0o102: b})
                yield (
                    f"zero-lhs-{op}-{a:o}-{b:o}",
                    t[-1][3],
                    4 * sign - 1 if minus else 0,
                )
            t = run([0o024100, 0o064102], {0o100: b, 0o102: a})
            yield f"zero-rhs-{a:o}-{b:o}", t[-1][3], 4 * sign - 1 if minus else 0
    t = run(
        [0o024100, 0o164103, 0o024102], {0o100: 0o111111222222, 0o102: 0o333333000000}
    )
    yield "odd-full-store", t[-1][3], 0o111111222222
    t = run(
        [0o024100, 0o154103, 0o024102], {0o100: 0o111111222222, 0o102: 0o333333000000}
    )
    yield "odd-full-norm", t[-1][3], 0o222222444444


def register():
    root = Path("reference")
    with (root / "discrepancies.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with (root / "books/review.csv").open(encoding="utf-8") as f:
        required = {
            row["book"] + row["pdf"]
            for row in csv.DictReader(f)
            if row["state"] == "unresolved"
        }
    assert required | {"M256"} <= {
        page for row in rows for page in row["pages"].split()
    }
    assert len({r["id"] for r in rows}) == len(rows)
    for row in rows:
        assert None not in row and all(row.values())
        path, marker = row["test"].split("#")
        assert marker in Path(path).read_text(encoding="utf-8"), row["id"]
        assert row["status"] in {"open", "confirmed", "editorial", "fixed"}


if __name__ == "__main__":
    register()
    failed = []
    for name, value, expected in probes():
        if value != expected:
            failed.append((name, value, expected))
    assert not failed, failed
    print("Technical description register, addressing and zero probes passed")
