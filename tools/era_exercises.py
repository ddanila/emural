"""Build and independently verify Yushchenko's Chapter VII exercise decks."""

import argparse
import itertools
import json
import math
import shutil
import tempfile
from fractions import Fraction as Q
from pathlib import Path

import era_float as fp
from era_data import ROOT, require
from era_overlay import Job, save, short, signed

HOME = ROOT.parent / "exercises"
IDS = [f"E{i:02}" for i in range(1, 32)]
SEARCH = {"E15", "E16", "E19", "E22", "E24", "E25", "E26"}
TECH = ["switch", "increment", "decrement", "fixator", "offset", "loop", "fixator"]


def variants(key):
    if key == "E08":
        return IDS[:7]
    extra = []
    if key in IDS[:7]:
        extra.append(TECH[IDS.index(key)])
    if key in SEARCH:
        extra.append("minus-prime")
    if key in ("E17", "E22"):
        extra.append("literal")
    if key == "E21":
        extra.append("print")
    if key == "E23":
        extra.append("exchange")
    return ["standard", *extra]


def template(name):
    return (HOME / (name + ".era")).read_text()


def machine_word(x):
    require(type(x) is int and 0 <= x < 1 << 36, "expected unsigned 36-bit word")
    return x


class Exercise(Job):
    def __init__(self, key, variant, floating=False):
        super().__init__(key, floating)
        self.variant = variant
        self.types = {}
        self.references = {}
        self.outputs = {}
        self.printed = []
        self.scalar("minuszero", 0o400000, "raw")
        self.cells("i j k p q t u link")
        if floating:
            for name, v in (("nil", 0), ("unit", 1), ("two", 2), ("half", "1/2")):
                self.scalar(name, v, "real")

    def array(self, name, values, kind="int", header=False):
        values = list(values)
        width = 2 if kind in ("real", "word") else 1
        encode = {
            "real": lambda x: fp.pack(Q(x)),
            "int": short,
            "raw": int,
            "word": machine_word,
        }[kind]
        if header:
            self.reserve(name + "size", [len(values)], even=True)
        self.types[name] = kind
        addr = self.reserve(
            name,
            [encode(x) for x in values] or [0],
            width,
            even=not header or width == 2,
        )
        if header:
            require(
                (addr & 0o3777) == self.names[name + "size"] + width,
                "sequence header separated from data",
            )
        if width == 2:
            self.reserve(name + "ptr", [addr])
        return addr

    def scalar(self, name, value=0, kind="int"):
        return self.array(name, [value], kind)

    def alloc(self, names, kind="int"):
        for name in names.split():
            self.scalar(name, 0, kind)

    def module_text(self, name, body):
        self.module(name, body.replace("@done", "0001 -> status. halt."))

    def result(self, name, expected):
        vals = expected if isinstance(expected, list) else [expected]
        raw = self.read(self.mem, name)[: len(vals)]
        kind = self.types[name]
        actual = [
            {
                "real": lambda x: float(fp.unpack(x)),
                "int": signed,
                "word": int,
                "raw": int,
            }[kind](x)
            for x in raw
        ]
        require(
            len(actual) == len(vals)
            and all(
                math.isclose(a, float(b), abs_tol=2e-6, rel_tol=3e-6)
                if kind == "real"
                else a == b
                for a, b in zip(actual, vals)
            ),
            f"{self.name} {name}: {actual} expected {vals}",
        )
        self.references[name] = list(map(str, vals))
        self.outputs[name] = actual if isinstance(expected, list) else actual[0]

    def prints(self, values, kind="real"):
        self.printed.extend((v, kind) for v in values)

    def verify_print(self):
        require(len(self.printer) == len(self.printed), "printer count")
        for w, (v, kind) in zip(self.printer, self.printed, strict=True):
            raw = int(w, 8)
            require(
                math.isclose(
                    float(fp.unpack(raw)), float(v), abs_tol=2e-6, rel_tol=3e-6
                )
                if kind == "real"
                else signed(raw >> 18) == v,
                "printer value",
            )


def functions(key, d, v):
    a = Exercise(key, v, True)
    values = [d["x"]] if key <= "E03" else d["values"]
    if key in ("E02", "E03"):
        require(0 <= d["n"] <= 64, "grid size")
        values = [Q(d["x"]) + i * Q(d["h"]) for i in range(d["n"] + 1)]
        a.scalar("arg", d["x"], "real")
        a.scalar("step", d["h"], "real")
    else:
        a.array("seq", values, "real", True)
        a.alloc("arg", "real")
    n = len(values)
    a.scalar("n", n)
    a.scalar("last", max(0, n - 1))
    a.alloc("val delta pos neg square product difference", "real")
    a.array("out", [0] * n, "real")
    a.scalar("bound", d["epsilon"] if key == "E07" else 0, "real")
    a.alloc("address choice")
    alt = v != "standard"
    start = "0000 -> i."
    test = "loop: if 'n <= 'i then finish."
    fetch = "'('seqptr + 'i + 'i) -> arg."
    advance = "0001 + 'i -> i.\ngoto loop."
    if key in ("E02", "E03"):
        fetch = ""
        advance = "float\n'arg + 'step -> arg.\nfixed\n" + advance
        if key == "E02" and alt:
            test = "loop:"
            advance = advance.replace("goto loop.", "if 'i <= 'last then loop.")
        if key == "E03" and alt:
            start = "'n -> k."
            test = "loop: if 'k <= 'zero then finish."
            advance = "'k - 'one -> k.\n" + advance
    elif v == "fixator":
        start = "'seqptr -> p."
        fetch = "''p -> arg."
        advance = "0002 + 'p -> p.\n" + advance
    elif v == "offset":
        start = "0000 -> k."
        fetch = "'('seqptr + 'k) -> arg."
        advance = "0002 + 'k -> k.\n" + advance
    elif v == "loop":
        test = "if 'n <= 'zero then finish.\ninner -1 'last."
        advance = "0001 + 'i -> i.\nend1."
    body = template("function" if key <= "E04" else key + "/main")
    post = ""
    if key <= "E04":
        dispatch = "if 'delta <= 'minuszero then emit."
        if v == "switch":
            dispatch = template("E08/switch")
        body = body.replace("@dispatch", dispatch).replace(
            "@emit", "print 'val." if key == "E02" else "'val -> ('outptr + 'i + 'i)."
        )
    if key == "E06":
        post = "float\n'pos - 'neg -> difference.\n'pos * 'neg -> product.\nfixed"
    a.module_text(
        "main", f"{start}\n{test}\n{fetch}\n{body}\n{advance}\nfinish:\n{post}\n@done"
    )

    def check():
        xs = list(map(Q, values))
        if key <= "E04":
            out = [abs(x) if abs(x) < 2 else x * x / 2 for x in xs]
            if key == "E02":
                a.prints(out)
            else:
                a.result("out", out)
        elif key == "E07":
            a.result(
                "address",
                next(
                    (
                        a.names["seq"] + 2 * i
                        for i, x in enumerate(xs)
                        if abs(x) <= Q(d["epsilon"])
                    ),
                    0,
                ),
            )
        else:
            pos = sum(x * x for x in xs if x > 0)
            neg = sum(x * x for x in xs if x < 0)
            a.result("pos", pos)
            if key == "E06":
                a.result("neg", neg)
                a.result("difference", pos - neg)
                a.result("product", pos * neg)

    return a, check


def series_reference(x, groups, eps, limit):
    # Evaluate each term directly as a rational number, independent of the
    # recurrence and of the shared sine/cosine calculations on the drum.
    for group in groups:
        for i in range(1, limit + 1):
            t = 2 * i
            sine = abs(x) ** (t + 1) / math.factorial(t + 1)
            cosine = abs(x) ** t / math.factorial(t)
            arctan = abs(x) ** (t + 1) / (t + 1)
            term = {
                "sin": sine,
                "cos": cosine,
                "joint": max(sine, cosine),
                "atan": arctan,
            }[group]
            yield term
            if term <= eps:
                break
        else:
            raise ValueError("series did not converge")


def exact_pivots(matrix):
    rows = [row.copy() for row in matrix]
    for k in range(len(rows)):
        index = max(range(k, len(rows)), key=lambda i: abs(rows[i][k]))
        rows[k], rows[index] = rows[index], rows[k]
        lead = rows[k][k]
        if not lead:
            return
        yield lead
        for i in range(k + 1, len(rows)):
            rows[i] = [
                x - y * rows[i][k] / lead for x, y in zip(rows[i], rows[k], strict=True)
            ]


def numbers(key, d, v):
    a = Exercise(key, v, key in ("E09", "E13", "E14"))
    if key == "E09":
        xs = list(map(Q, d["values"]))
        require(xs, "empty range")
        a.array("seq", xs, "real", True)
        a.scalar("last", len(xs) - 1)
        a.alloc("low high x y delta odd even prev span larger lagged", "real")
        a.alloc("positive changes")
        a.module_text("main", template(key + "/main"))
        a.module_text("lag", template(key + "/lag"))

        def check():
            a.result("span", max(xs) - min(xs))
            a.result("larger", max(sum(xs[::2]), sum(xs[1::2])))
            a.result("positive", sum(x > 0 for x in xs))
            a.result("changes", sum(x * y < 0 for x, y in itertools.pairwise(xs)))
            a.result("lagged", sum(x * y for x, y in zip(xs, xs[3:])))
    elif key == "E10":
        xs = d["values"]
        base = a.array("seq", xs, header=True)
        a.scalar("bound", d["epsilon"])
        a.alloc("prod x even blocked acc prefix address")
        a.module_text("main", template(key + "/main"))

        def check():
            evens = [x for x in xs if x % 2 == 0]
            a.result("even", sum(evens))
            a.result("address", next((base + i for i, x in enumerate(xs) if x % 2), 0))
            pref = []
            for x in evens:
                if math.prod(pref) * x > d["epsilon"]:
                    break
                pref.append(x)
            a.result("prefix", sum(pref))
    elif key in ("E11", "E12"):
        n = d["n"]
        require(
            type(n) is int and 0 <= n <= (13 if key == "E11" else 37), "integer range"
        )
        a.scalar("n", n)
        a.scalar("answer", 1, "word")
        if key == "E11":
            a.alloc("acc empty", "word")
        else:
            m = d["m"]
            require(0 <= m <= n, "combination range")
            a.scalar("m", m)
            a.array("row", [1] + [0] * m, "word")
        a.module_text("main", template(key + "/main"))

        def check():
            a.result("answer", math.factorial(n) if key == "E11" else math.comb(n, m))
    else:
        x = Q(d["x"])
        require(
            abs(x) <= (Q(3, 4) if key == "E13" else 3)
            and 0 < Q(d["epsilon"]) <= Q(1, 1000000)
            and 1 <= d["limit"] <= 128,
            "series domain",
        )
        a.scalar("x", x, "real")
        a.scalar("eps", d["epsilon"], "real")
        a.scalar("limit", d["limit"])
        a.alloc(
            "order nextorder oddorder factor sinval cosval atanval term cosine error other gap",
            "real",
        )
        groups = ["sin", "cos", "atan"] if key == "E13" else ["joint"]
        for idx, g in enumerate(groups):
            joint = g == "joint"
            init = "'nil -> order."
            terms = ""
            trace = "'term sign 'zero -> error."
            if g in ("sin", "joint"):
                init += "\n'x -> sinval. 'x -> term."
                terms += "'term * 'factor / 'nextorder / 'oddorder -> term.\n'sinval + 'term -> sinval.\n"
            if g in ("cos", "joint"):
                cell = "cosine" if joint else "term"
                init += f"\n'unit -> cosval. 'unit -> {cell}."
                terms += f"'{cell} * 'factor / 'nextorder / 'oddorder -> {cell}.\n'cosval + '{cell} -> cosval."
                if joint:
                    trace += "\n'cosine sign 'zero -> other.\nfloat\n'other - 'error -> gap.\nfixed\nif 'gap <= 'nil then ready.\n'other -> error.\nready:"
            if g == "atan":
                init = "'unit -> order. 'x -> term. 'x -> atanval."
                terms = template(key + "/atan")
            if g in ("sin", "joint"):
                terms = terms.replace(
                    "/ 'nextorder / 'oddorder", "/ 'oddorder / ('oddorder + 'unit)", 1
                )
            text = (
                template("series")
                .replace("@init", init)
                .replace("@terms", terms)
                .replace("@trace", trace + "\nprint 'error.")
            )
            a.module_text(
                g,
                text
                + ("overlay " + groups[idx + 1] if idx + 1 < len(groups) else "@done"),
            )

        def check():
            # Direct rational sums to well beyond the packed precision.
            sine = sum(
                (-1) ** i * x ** (2 * i + 1) / math.factorial(2 * i + 1)
                for i in range(24)
            )
            cosine = sum(
                (-1) ** i * x ** (2 * i) / math.factorial(2 * i) for i in range(24)
            )
            a.result("sinval", sine)
            a.result("cosval", cosine)
            if key == "E13":
                a.result(
                    "atanval",
                    sum((-1) ** i * x ** (2 * i + 1) / (2 * i + 1) for i in range(96)),
                )
            errors = [float(fp.unpack(int(w, 8))) for w in a.printer]
            require(
                len(errors) == a.get("iterations")
                and sum(t <= float(Q(d["epsilon"])) for t in errors) == len(groups),
                "series convergence",
            )
            a.prints(series_reference(x, groups, Q(d["epsilon"]), d["limit"]))

    return a, check


def search_cells(a):
    a.alloc("cursor hit limit")
    a.scalar("stride", 2)


def search_module(a, name, body, match):
    minus = a.variant == "minus-prime"
    search = template("ordered" if minus else "direct").replace("@match", match)
    a.module_text(
        name,
        body.replace("@search", search) + ("\n" + template("minus") if minus else ""),
    )


def vectors(key, d, v):
    a = Exercise(key, v, key in ("E17", "E19"))
    if key in ("E15", "E16", "E19"):
        search_cells(a)
        real = key == "E19"
        kind = "real" if real else "word"
        xs = d["x" if real else "values"]
        base = a.array("seq", xs, kind, True)
        a.initial[a.names["limit"]] = base + 2 * len(xs)
        a.scalar("needle", d["key"], kind)
        a.alloc("count")
        if real:
            require(len(xs) == len(d["y"]), "vector sizes")
            a.array("y", d["y"], "real", True)
            a.alloc("item sumval", "real")
            match = template("E19/match")
        elif key == "E16":
            a.scalar("replacement", d["new"], "word")
            match = "'replacement -> 'hit."
        else:
            match = "0001 + 'count -> count."
        search_module(a, "main", template("selection"), match)

        def check():
            if real:
                mask = [fp.pack(Q(x)) == fp.pack(Q(d["key"])) for x in xs]
                a.result("sumval", sum(Q(y) for y, t in zip(d["y"], mask) if t))
                a.result("y", [0 if t else Q(y) for y, t in zip(d["y"], mask)])
            elif key == "E15":
                a.result("count", xs.count(d["key"]))
            else:
                a.result("seq", [d["new"] if t == d["key"] else t for t in xs])
    elif key == "E20":
        xs, src, dst = d["values"], d["source"], d["destination"]
        n = len(src)
        require(
            n == len(dst) == len(set(dst))
            and all(type(i) is int and 0 <= i < len(xs) for i in src + dst),
            "transfer addresses",
        )
        base = a.array("data", xs, "word")
        a.array("src", [base + 2 * i for i in src])
        a.array("dest", [base + 2 * i for i in dst])
        a.scalar(
            "regular", int(all(x[i] == x[0] + i for x in (src, dst) for i in range(n)))
        )
        a.scalar("n", n)
        a.scalar("last", max(0, n - 1))
        a.array("scratch", [0] * n, "word")
        a.module_text("main", template(key + "/main"))

        def check():
            expected = xs.copy()
            for s, t in zip(src, dst):
                expected[t] = xs[s]
            a.result("data", expected)
    else:
        x, y = d["x"], d["y"]
        require(len(x) == len(y), "vector sizes")
        if key == "E17":
            require(x, "empty vector")
            from era_linear import install_root

            install_root(a)
            x, y = list(map(Q, x)), list(map(Q, y))
            a.array("x", x, "real", True)
            a.array("y", y, "real", True)
            a.scalar("last", len(x) - 1)
            a.alloc("same changes defined")
            a.alloc(
                "a b xx yy value dot best diffval previous pair candidate total normx normy difference denom cosine",
                "real",
            )
            a.scalar("lag", d["y0"] if v == "literal" else 0, "real")
            lag = (
                "if 'last <= 'i then skip.\n'candidate -> total.\nskip:"
                if v == "literal"
                else "'candidate -> total."
            )
            a.module_text("main", template("E17/main").replace("@lag", lag))
            a.module_text("norms", template("E17/norms"))

            def check():
                products = [s * t for s, t in zip(x, y)]
                nx, ny = math.hypot(*x), math.hypot(*y)
                a.result("difference", nx - ny)
                a.result("defined", int(nx * ny != 0))
                if nx * ny:
                    a.result("cosine", sum(products) / (nx * ny))
                a.result("best", max(products))
                a.result("same", sum(fp.pack(s) == fp.pack(t) for s, t in zip(x, y)))
                a.result(
                    "changes", sum(s * t < 0 for s, t in itertools.pairwise(products))
                )
                pairs = (
                    zip(x[:-1], [Q(d["y0"]), *y]) if v == "literal" else zip(x[1:], y)
                )
                a.result("total", sum(s * t for s, t in pairs))
        else:
            a.array("x", x, "word", True)
            a.array("y", y, "word", True)
            a.array("mixed", [0] * len(x), "word")
            a.scalar("tmp", 0, "word")
            a.module_text("main", template(key + "/main"))

            def check():
                a.result(
                    "mixed", [t if i % 2 else s for i, (s, t) in enumerate(zip(x, y))]
                )
                left, right = x.copy(), y.copy()
                for i in range(1, len(x), 2):
                    left[i], right[i - 1] = y[i - 1], x[i]
                a.result("x", left)
                a.result("y", right)

    return a, check


def pairs(key, d, v):
    real = key == "E21"
    a = Exercise(key, v, real)
    x, y = d["x"], d["y"]
    kind = "real" if real else "word"
    bx = a.array("x", x, kind, True)
    by = a.array("y", y, kind, True)
    if real:
        x, y = list(map(Q, x)), list(map(Q, y))
        a.alloc("a b value total positive triangle lower denom", "real")
        a.alloc("same valid")
        a.module_text("main", template(key + "/main"))
        for shift, name in ((0, "ordinary"), (3, "shifted")):
            size = sum(max(0, len(y) - shift - i) for i in range(len(x)))
            a.array(name, [0] * size, "real")
            a.array(name + "mask", [0] * size)
            text = (
                template(key + "/table")
                .replace("@shift", "0003 + 'j" if shift else "'j")
                .replace("@mask", name + "mask")
            )
            output = (
                f"'value -> ('{name}ptr + 'k + 'k)."
                if v == "standard"
                else "print 'value."
            )
            a.module_text(
                name,
                text.replace("@output", output).replace(
                    "@end", "@done" if shift else "\noverlay shifted"
                ),
            )

        def check():
            products = [(i, j, r * s) for i, r in enumerate(x) for j, s in enumerate(y)]
            a.result("total", sum(x) * sum(y))
            a.result("positive", sum(z for i, j, z in products if z > 0))
            a.result(
                "same",
                sum((r > 0) == (s > 0) and (r < 0) == (s < 0) for r in x for s in y),
            )
            a.result("triangle", sum(z for i, j, z in products if i <= j))
            a.result("lower", sum(z for i, j, z in products if i > j and z > 0))
            for shift, name in ((0, "ordinary"), (3, "shifted")):
                args = [(r, s) for i, r in enumerate(x) for s in y[i + shift :]]
                values = [r * s / (r * r + s * s) if r or s else 0 for r, s in args]
                a.result(name + "mask", [int(bool(r or s)) for r, s in args])
                if v == "standard":
                    a.result(name, values)
                else:
                    a.prints(values)
    else:
        search_cells(a)
        a.initial[a.names["limit"]] = by + 2 * len(y)
        a.scalar("needle", d["key"] if key == "E25" else 0, "word")
        a.alloc("count addr present first absentaddr second best winner")
        a.array("matches", [0] * len(y))
        search_module(
            a,
            "main",
            template("E22/main").replace(
                "@second", "'first" if v == "literal" else "'absentaddr"
            ),
            template("E22/match"),
        )

        def check():
            freq = [y.count(t) for t in x]
            best = max(freq, default=0)
            first = next((i for i, n in enumerate(freq) if n), None)
            addr = bx + 2 * first if first is not None else 0
            a.result("first", addr)
            a.result(
                "second",
                addr
                if v == "literal"
                else next((bx + 2 * i for i, n in enumerate(freq) if not n), 0),
            )
            a.result("present", sum(n > 0 for n in freq))
            a.result("best", best)
            a.result("winner", bx + 2 * freq.index(best) if best else 0)
            a.result(
                "matches",
                [
                    by + 2 * i
                    for i, t in enumerate(y)
                    if first is not None and t == x[first]
                ],
            )

    return a, check


def determinant(m):
    # Independent exact cofactor expansion for the small drum fixtures.
    if len(m) == 1:
        return m[0][0]
    return sum(
        (-1) ** i * x * determinant([r[:i] + r[i + 1 :] for r in m[1:]])
        for i, x in enumerate(m[0])
        if x
    )


def matrices(key, d, v):
    packed = key in ("E27", "E29", "E30", "E31")
    words = key in SEARCH
    raw = d["upper" if packed else "matrix"]
    n = len(raw)
    require(
        1 <= n <= 8
        and all(len(row) == n - (i if packed else 0) for i, row in enumerate(raw)),
        "square shape",
    )
    a = Exercise(key, v, not words)
    base = a.array("mat", [x for row in raw for x in row], "word" if words else "real")
    a.array("rows", [0] * n)
    a.scalar("n", n)
    a.scalar("last", n - 1)
    a.scalar("width", 2 * n)
    a.alloc("r c column")
    a.initial[a.names["column"]] = 1
    work = ""
    if key == "E30":
        a.array("work", [0] * (n * n), "real")
        a.array("workrow", [0] * n)
        work = "'workptr + 'q -> (workrow + 'i).\n'q + 'width -> q."
    a.module_text(
        "rows",
        template("rows")
        .replace("@work", work)
        .replace("@bias", "- 'i - 'i" if packed else ""),
    )
    if words:
        search_cells(a)
        a.scalar("needle", d["key"] if key == "E25" else 0, "word")
        a.alloc("count best addr address offset")
        if key == "E24":
            match = "'addr -> address. @done"
        elif key == "E25":
            a.scalar("replacement", d["new"], "word")
            a.scalar("down", 131073, "raw")
            a.array("rowids", [0] * n**2)
            a.array("colids", [0] * n**2)
            match = template("E25/match")
        else:
            a.scalar("modeval", 0, "word")
            a.initial[a.names["stride"]] = 2 * n
            a.initial[a.names["limit"]] = base + 2 * n * n
            match = "0001 + 'count -> count."
        search_module(a, "main", template(key + "/main"), match)

        def check():
            if key == "E24":
                other = {x for row in raw for x in row[1:]}
                a.result(
                    "address",
                    next(
                        (
                            base + 2 * i * n
                            for i, row in enumerate(raw)
                            if row[0] in other
                        ),
                        0,
                    ),
                )
            elif key == "E25":
                hits = [
                    (i + 1, j + 1)
                    for i, row in enumerate(raw)
                    for j, x in enumerate(row)
                    if x == d["key"]
                ]
                a.result("count", len(hits))
                a.result("rowids", [i for i, j in hits])
                a.result("colids", [j for i, j in hits])
                a.result(
                    "mat",
                    [d["new"] if x == d["key"] else x for row in raw for x in row],
                )
            else:
                freq, col, value = max(
                    ((c.count(x), j, x) for j, c in enumerate(zip(*raw), 1) for x in c),
                    key=lambda t: t[0],
                )
                a.result("column", col)
                a.result("best", freq)
                a.result("modeval", value)

        return a, check
    m = [
        [Q(raw[min(i, j)][abs(i - j)] if packed else raw[i][j]) for j in range(n)]
        for i in range(n)
    ]
    a.alloc("x y magnitude best delta sumval traceval positive", "real")
    fetch = (
        template("fetch") if packed else "get: '('(rows + 'r) + 'c + 'c).\nreturn link"
    )
    if key in ("E23", "E27", "E31"):
        end = "0000 -> k.\noverlay transpose" if key == "E23" else "@done"
        a.module_text(
            "main", template("reduce").replace("@end", end).replace("@fetch", fetch)
        )
        if key == "E23":
            if v == "exchange":
                exchange = (
                    "'(rows + 'j) + 'i + 'i -> q.\n''p -> x.\n''q -> 'p.\n'x -> 'q."
                )
            else:
                a.array("out", [0] * n * n, "real")
                exchange = (
                    "'(rows + 'j) - 'matptr + 'outptr + 'i + 'i -> q.\n''p -> 'q."
                )
            a.module_text(
                "transpose",
                template("E23/transpose")
                .replace("@exchange", exchange)
                .replace("@begin", "'i" if v == "exchange" else "0000"),
            )

        def check():
            sums = [sum(map(abs, c)) for c in zip(*m)]
            a.result("column", sums.index(max(sums)) + 1)
            a.result("best", max(sums))
            a.result("traceval", sum(m[i][i] for i in range(n)))
            a.result(
                "positive",
                sum(x for i, row in enumerate(m) for x in row[i + 1 :] if x > 0),
            )
            if key == "E23":
                target = "mat" if v == "exchange" else "out"
                a.result(target, [x for c in zip(*m) for x in c])
                a.outputs["transpose"] = a.outputs.pop(target)
                a.references["transpose"] = a.references.pop(target)
    elif key == "E30":
        a.alloc("det factor diagonal", "real")
        a.alloc("pivot lead")
        for name in ("main", "pivot", "eliminate"):
            a.module_text(name, template("E30/" + name).replace("@fetch", fetch))

        def check():
            a.result("det", determinant(m))
            require(len(a.printer) <= n, "pivot count")
            pivots = list(exact_pivots(m))
            # Truncation can leave a tiny nonzero pivot in a singular matrix.
            a.prints(pivots + [0] * (len(a.printer) - len(pivots)))
    else:
        a.array("out", [0] * sum(map(len, raw)), "real")
        a.module_text(
            "main",
            template("square")
            .replace("@start", "'i" if packed else "0000")
            .replace("@fetch", fetch),
        )

        def check():
            a.result(
                "out",
                [
                    sum(r * s for r, s in zip(row, col))
                    for i, row in enumerate(m)
                    for j, col in enumerate(zip(*m))
                    if not packed or j >= i
                ],
            )

    return a, check


def prepare(key, d, v):
    if key <= "E07":
        return functions(key, d, v)
    if key <= "E14":
        return numbers(key, d, v)
    if key <= "E20":
        return vectors(key, d, v)
    if key <= "E22":
        return pairs(key, d, v)
    return matrices(key, d, v)


def dataset(key, variant):
    return json.loads(
        (HOME / (variant if key == "E08" else key) / "default.json").read_text()
    )


def build(key, d, folder, runner, variant):
    require(variant in variants(key), "unsupported variant")
    base = variant if key == "E08" else key
    style = TECH[IDS.index(base)] if key == "E08" else variant
    a, check = prepare(base, d, style)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        report = a.link(path, runner)
        require(a.get("status") == 1, "exercise did not finish")
        check()
        a.verify_print()
        report.update(
            exercise=key,
            variant=variant,
            technique=style,
            decoded=a.outputs,
            reference=a.references,
        )
        from era_workbook import diagram

        diagram(path, base, d, report)
        save(path / "dataset.json", d)
        save(path / "report.json", report)
        shutil.copytree(path, folder, dirs_exist_ok=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", choices=IDS + ["all"])
    parser.add_argument("--data", type=Path)
    parser.add_argument("--variant")
    parser.add_argument("--verify", default="build/ural-run")
    parser.add_argument("-o", type=Path, required=True)
    args = parser.parse_args()
    if args.key == "all" and (args.data or args.variant):
        parser.error("select an exercise for a custom input or variant")
    for key in IDS if args.key == "all" else [args.key]:
        for v in (
            [args.variant]
            if args.variant
            else variants(key)
            if args.key == "all" or key == "E08"
            else ["standard"]
        ):
            d = json.loads(args.data.read_text()) if args.data else dataset(key, v)
            dest = (
                args.o / key / v
                if args.key == "all"
                else args.o / v
                if key == "E08" and not args.variant
                else args.o
            )
            r = build(key, d, dest, args.verify, v)
            print(key, v, r["decoded"])


if __name__ == "__main__":
    main()
