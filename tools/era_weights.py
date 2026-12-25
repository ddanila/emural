"""Y244–246. Stream short samples from magnetic zones 0100 onward."""

from era_data import require
from era_overlay import Job, short, signed
from era_svg import heatmap


def prepare(d, literal=False):
    j = Job("weights")
    u, c = d["input"], d["kernel"]
    n, m = len(u), len(u[0])
    require(
        23 <= n <= 64 and m >= 23 and all(len(r) == m for r in u),
        "expected at least 23 by 23 samples",
    )
    require(len(c) == 21 and all(len(r) == 21 for r in c), "kernel must be 21 by 21")
    sym = d["symmetric"]
    require(not literal or sym, "divisor reading requires symmetric weights")
    j.literal = literal
    require(
        max(abs(x) for r in u for x in r) < (32 if literal else 64 if sym else 512),
        "sample magnitude",
    )
    require(max(abs(x) for r in c for x in r) < 256, "weight magnitude")
    for i, row in enumerate(u):
        j.rows[0o100 + i] = [short(x * (512 if literal else 256)) for x in row]
    if sym:
        for i in range(-10, 11):
            for h in range(-10, 11):
                a, b = sorted((abs(i), abs(h)), reverse=True)
                require(
                    c[10 + i][10 + h] == c[10 + a][10 + b],
                    "kernel lacks eightfold symmetry",
                )
        j.reserve(
            "kernel",
            [
                short(
                    c[10 + a][10 + b]
                    * 512
                    // (8 if a == 0 else (4 if literal else 2) if b in (0, a) else 1)
                )
                for a in range(11)
                for b in range(a + 1)
            ],
        )
    else:
        j.matrix("kernel", [[short(v * 512) for v in r] for r in c])
    row = j.reserve("row", [0] * m)
    j.reserve("results", [0] * ((n - 20) * (m - 20)))
    j.cells("x y total k l wp sample rowid link back cx cy offset subtotal")
    for name, value in (
        ("maxx", n - 21),
        ("maxy", m - 21),
        ("ten", 10),
        ("twenty", 20),
        ("play", 0o020100),
    ):
        j.reserve(name, [value])
    # Patch only the continuation word of the resident row reader.
    j.install(
        dict(
            enumerate(
                [
                    0o010000 + j.names["play"],
                    0o160163,
                    0o310000 + row,
                    0,
                    row + m - 1,
                    0o300000 + j.names["link"],
                    0o220000,
                ],
                0o160,
            )
        )
    )
    j.module("main")
    j.module("sum", j.template("symmetric" if sym else "general"))
    j.module("output")
    return j


def check(j, d, folder):
    u, c = d["input"], d["kernel"]
    n, m = len(u) - 20, len(u[0]) - 20
    actual = list(map(signed, j.read(j.mem, "results")))
    expected = [
        sum(u[x + i][y + k] * c[i][k] for i in range(21) for k in range(21))
        for x in range(n)
        for y in range(m)
    ]
    if j.literal:
        # In doubled units only axis and diagonal terms have half weight.
        expected = [
            v
            + sum(
                u[x + i][y + k] * c[i][k]
                for i in range(21)
                for k in range(21)
                if (i == k == 10)
                or (i != 10 and k != 10 and abs(i - 10) != abs(k - 10))
            )
            for (x, y), v in zip(
                ((x, y) for x in range(n) for y in range(m)), expected, strict=True
            )
        ]
    require(
        actual == expected == [signed(int(w, 8) >> 18) for w in j.printer]
        and j.get("iterations") == len(actual),
        "weighted table mismatch",
    )
    if j.literal:
        actual = [v / 2 for v in actual]
    rows = [actual[i : i + m] for i in range(0, len(actual), m)]
    for name, values in (("input", u), ("kernel", c), ("output", rows)):
        heatmap(folder / (name + ".svg"), "Weighted table · " + name, values)
    return {"decoded": rows, "symmetric": d["symmetric"], "max_error": 0}
