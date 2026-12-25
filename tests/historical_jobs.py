"""Numerical and memory checks for both loading paths."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import historical
import ural


def execute(entry, mem):
    with tempfile.TemporaryDirectory() as tmp:
        for ext, write in [("mem", ural.image), ("upt", ural.tape)]:
            path = Path(tmp) / ("job." + ext)
            dump = Path(tmp) / "final"
            path.write_text(write(entry, mem))
            state = json.loads(
                subprocess.check_output(
                    [sys.argv[1], path, "--dump-drum", dump, "--max-tacts", "60000"],
                    timeout=15,
                )
            )
            assert state["reason"] == "halt" and not state["phi"], state
            out = ural.parse(dump.read_text())[1]
            assert all(out[a] == v for a, v in mem.items() if a < 0o100)
            yield ext, state, out


def euler(n):
    unit = 1 << 35

    def rnd(a, b):
        return (a * 2 + b) // (2 * b)

    def mul(a, b):
        return rnd(a * b, unit)

    def slope(x, y):
        return x + rnd((5 << 18) * unit, mul(x, x) + mul(y, y))

    x = y = unit // 64
    step = rnd(unit, 100)
    for i in range(1, n + 1):
        z = slope(x, y)
        predicted = y + mul(z, step)
        x += rnd(unit, 6400)
        z2 = slope(x, predicted)
        y += mul(step, rnd(z, 2) + rnd(z2, 2))
        yield 0o200 + 2 * i, y


def sparse(m):
    # Work in signed integers. These dyadic fixtures have exact short products.
    def signed(x):
        return x if x < 0o400000 else 0o400000 - x

    result = [0] * 3
    expected = {}
    for i in range(1, 6):
        row, col = divmod(m[0o120 + i] - 1, 3)
        result[row] += signed(m[0o110 + i]) * signed(m[0o131 + col]) // (1 << 17)
        expected[0o120 + i] = col + 1
    for i, v in enumerate(result, 0o141):
        expected[i] = v if v >= 0 else 0o400000 - v
    return expected


jobs = {name: (entry, m) for name, entry, m in historical.programs()}
assert set(jobs) == {
    "euler",
    "sum",
    "sparse",
    "prefix",
    "horner",
    "copy",
    "stride",
    "gather",
}
for n in (1, 10, 900):
    entry, original = jobs["euler"]
    mem = original.copy()
    mem[0o25] = 0o253776 + 2 * n
    mem[0o100] = 0o564200 + 2 * n
    if n == 900:
        assert mem == original
    for ext, state, out in execute(entry, mem):
        assert all(out[a] == v for a, v in mem.items())
        for a, y in euler(n):
            assert out[a] << 18 | out[a + 1] == y, (a, y)
        assert not out[a + 2] and state["pc"] == "0103"
        if n == 900:
            assert y == 0o321761227110
            assert state["tacts"] == {"mem": 58506, "upt": 58634}[ext]
print("Kitov–Krinitsky all 1, 10 and 900 steps passed")


def check(name, expected, changes=None):
    entry, m = jobs[name]
    mem = {**m, **(changes or {})}
    for _, state, out in execute(entry, mem):
        for a, v in expected.items():
            assert out[a] == v, (name, oct(a), oct(out[a]), oct(v))
        assert all(out[a] == v for a, v in mem.items() if a not in expected)
        assert mem[int(state["pc"], 8) - 1] == 0o370000


check("sum", {0o100: 0o160000, 0o101: 7})
check("sum", {0o100: 0o060000, 0o101: 3}, {0o112: 0o440000})
check("horner", {0o103: 0o60000})
check("horner", {0o103: 0o20000}, {0o102: 0})
check("prefix", {0o103: 0o140000})
check("prefix", {0o103: 0}, {0o110: 0o400001})
check("prefix", {0o103: 0o150000}, {0o112: 0})
check("gather", {0o103: 0o160000})
check("gather", {0o103: 0o20000}, {0o100: 0})
check("copy", {0o151: 0o100000, 0o165: 0o440000, 0o132: 0o020000})
check(
    "stride",
    {
        0o120: 0o100000,
        0o123: 0o440000,
        0o126: 0o20000,
        0o101: 0o116,
        0o102: 0o131,
        0o121: 0,
    },
)
check("stride", {0o120: 0o100000, 0o123: 0, 0o101: 0o112, 0o102: 0o123}, {0o100: 0})
for changes in (
    {},
    {
        0o121: 2,
        0o122: 3,
        0o123: 6,
        0o124: 8,
        0o125: 9,
        0o141: 1,
        0o142: 1,
        0o143: 1,
        0o144: 7,
    },
):
    m = {**jobs["sparse"][1], **changes}
    check("sparse", {**sparse(m), 0o100: 2}, changes)
print("Yushchenko examples 1–7 passed")
