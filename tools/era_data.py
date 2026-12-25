"""Drum layout and dataset encoding for the Chapter VII programs."""

from fractions import Fraction
from pathlib import Path

import era_float as fp

ROOT = Path(__file__).resolve().parents[1] / "examples/era/apps"
DEFAULT = {
    "weights": "general",
    "linear": "bounded",
    "schedule": "shop",
    "square": "triangles",
    "lookup": "grid",
    "sigma": "table",
    "production": "chain",
}
UNIT = 1 << 17


def require(ok, message):
    if not ok:
        raise ValueError(message)


class Layout:
    """Reserve contiguous named arrays. Full pointers include the word flag."""

    def __init__(self, floating=False):
        self.free = (
            [[0o60, 0o500], [0o1050, 0o1370], [0o1660, 0o2200]]
            if floating
            else [[0o60, 0o1600], [0o1660, 0o2200]]
        )
        self.names = {}
        self.initial = {}
        self.arrays = {}

    def reserve(self, name, values, width=1, even=False):
        values = list(values)
        require(
            name not in self.names and values and width in (1, 2),
            f"invalid array {name}",
        )
        length = len(values) * width
        for span in self.free:
            start = span[0] + span[0] % (2 if even else width)
            if start + length <= span[1]:
                span[0] = start + length
                break
        else:
            raise ValueError(f"no drum space for {name} ({length} halves)")
        for i, v in enumerate(values):
            require(
                type(v) is int and 0 <= v < 1 << (18 * width),
                f"invalid value in {name}",
            )
            halves = [v] if width == 1 else divmod(v, 1 << 18)
            self.initial.update(enumerate(halves, start + i * width))
        self.arrays[name] = {
            "start": f"{start:04o}",
            "count": len(values),
            "width": width,
        }
        self.names[name] = start + (0o4000 if width == 2 else 0)

        return self.names[name]

    def cells(self, names, width=1):
        for name in names.split():
            self.reserve(name, [0], width)

    def read(self, mem, name):
        a = self.arrays[name]
        start = int(a["start"], 8)
        return [
            mem[i] if a["width"] == 1 else mem[i] << 18 | mem[i + 1]
            for i in range(start, start + a["count"] * a["width"], a["width"])
        ]

    def source(self, body):
        return (
            "".join(f"cell {name} = {addr:04o}\n" for name, addr in self.names.items())
            + body
        )

    def indexed(self, name, values):
        start = self.reserve(name, values)
        self.names[name + "last"] = start + len(values) - 1


def lookup(d, m, body, literal):
    require(not literal, "lookup has no conflicting listing")
    step = d["step"]
    keys, values = d["keys"], d["values"]
    require(type(step) is int and 0 < step < UNIT, "step must be positive")
    require(
        len(keys) == len(values) > 0, "expected equally sized nonempty keys and values"
    )
    m.indexed("key", keys)
    m.indexed("value", values)
    m.names["values"] = m.names["value"]
    m.reserve("matches", [0] * len(keys))
    for k in ("origin", "step", "query", "needle"):
        m.reserve(k, [d[k]], even=k == "needle")
    m.reserve("last", [d["origin"] + (len(keys) - 1) * step])
    require(
        all(
            type(x) is int and 0 <= x < UNIT
            for x in [d["origin"], d["query"], d["origin"] + (len(keys) - 1) * step]
        ),
        "grid outside unsigned magnitude range",
    )
    m.reserve("dyadic", [int(not step & (step - 1))])
    # Odd short logical operands are aligned with the low half (T162).
    m.reserve("mask", [UNIT - step], even=True)
    m.reserve("shiftcount", [UNIT + step.bit_length() - 1])
    m.reserve("bound", [len(keys) - 1])
    m.reserve("zero", [0], even=True)
    m.cells("rest index binaryindex valid simple binary masked hit first count")
    return body


def production(d, m, body, literal):
    demand = d["demand"]
    costs = d["cost"]
    n = len(demand)
    require(
        n and len(costs) == n and all(len(row) == n for row in costs),
        "square cost matrix required",
    )
    require(
        all(type(x) is int and 0 <= x < UNIT for x in demand),
        "nonnegative integer demands required",
    )
    require(type(d["epsilon"]) is int and 0 < d["epsilon"] < UNIT, "invalid epsilon")
    m.indexed("pending", demand)
    m.indexed("plan", [0] * n)
    records = []
    for j in range(n):
        column = [Fraction(row[j]) * UNIT for row in costs]
        require(
            all(v >= 0 and v.denominator == 1 for v in column) and sum(column) < UNIT,
            "cost columns require nonnegative multiples of 2^-17 with sum below one",
        )
        entries = [(i, int(v)) for i, v in enumerate(column) if v] or [(j, 0)]
        for k, (i, v) in enumerate(entries):
            records.append(
                (
                    int(k == 0),
                    m.names["pending"] + j,
                    m.names["plan"] + j,
                    m.names["pending"] + i,
                    v,
                )
            )
    for key, values in zip(
        ("marker", "source", "total", "targetrow", "rate"), zip(*records), strict=True
    ):
        m.indexed(key, values)
    m.reserve("rows", [len(records) - 1])
    m.reserve("products", [n - 1])
    m.reserve("epsilon", [d["epsilon"]])
    m.reserve("zero", [0], even=True)
    m.cells("again passes target src dest demand part")
    if literal:
        before, tail = body.split("# Begin corrected group handling")
        body = before + tail.split("# End corrected group handling")[1]
    return body


def sigma(d, m, body, literal):
    n = d["N"]
    ends = d["ends"]
    require(
        type(n) is int
        and n > 100
        and len(ends) == len(d["R"]) == len(d["K"]) > 0
        and len(d["b"]) == 5,
        "invalid table dimensions",
    )
    require(
        all(type(x) is int for x in ends)
        and 0 < ends[0]
        and ends == sorted(set(ends))
        and ends[-1] == n,
        "invalid interval ends",
    )
    require(100 * (n - 100) <= 2048, "result table too large")
    result = m.reserve("results", [0] * (50 * (n - 100)), 2)
    m.reserve("outptr", [result])
    m.reserve("limit", [n - 100])
    m.reserve("fifty", [50])
    m.reserve("ends", ends)
    for k in ("R", "K"):
        base = m.reserve(k + "table", [fp.pack(Fraction(v)) for v in d[k]], 2)
        m.reserve(k, [base])
    counts = m.reserve("integers", [fp.pack(i) for i in range(max(n - 99, 50) + 1)], 2)
    m.reserve("counts", [counts])
    for i, b in enumerate(d["b"], 1):
        m.reserve(f"b{i}", [fp.pack(Fraction(b))], 2)
    m.cells("lo hi Q i cursor edge right size a n link")
    m.cells(
        "empty total value length numerator denominator result d1 d2 d3 d4 d5 d6", 2
    )
    if literal:
        body = body.replace("'b4 * 'd5", "'b4 * 'b5")
    return body


def prepare(name, d, literal):
    m = Layout(name == "sigma")
    body = (ROOT / name / "main.era").read_text()
    program = {"lookup": lookup, "sigma": sigma, "production": production}[name](
        d, m, body, literal
    )
    return m, m.source(program)
