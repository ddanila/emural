"""Y246–253. Specialize the vector width, keeping all iterations on Ural."""

from decimal import Decimal as D
from decimal import localcontext
from fractions import Fraction as Q
from itertools import combinations

import era_float as fp
import pfk
import smolnikov
import ural
from era_data import ROOT, require
from era_overlay import Job
from era_svg import COLORS, SVG


def constraints(d):
    n = len(d["c"])
    return [[Q(int(i == j)) for j in range(n)] for i in range(n)] + [
        list(map(Q, row)) for row in d["A"]
    ], [Q(0)] * n + list(map(Q, d["b"]))


def install_root(j):
    j.free[1][0] = 0o1252
    j.install(ural.assemble((ROOT / "linear/root.asm").read_text())[1])
    j.install(
        smolnikov.relocate(pfk.listing("sqrt-fp"), pfk.ROUTINES["sqrt-fp"][1], 0o1200)
    )


def prepare(d):
    n = len(d["c"])
    require(
        n in (2, 3)
        and len(d["start"]) == n
        and len(d["A"]) == len(d["b"])
        and all(len(row) == n for row in d["A"]),
        "LP dimensions",
    )
    require(
        0 < Q(d["epsilon"]) < 1
        and 0 < d["limit"] <= 256
        and Q(d["lower"]) < Q(d["upper"]),
        "LP bounds",
    )
    j = Job("linear", True)
    install_root(j)
    A, b = constraints(d)
    A.append([-Q(x) for x in d["c"]])
    b.append(-Q(d["upper"]))

    def array(name, values):
        j.reserve(name, [j.reserve(name + "vec", [fp.pack(Q(v)) for v in values], 2)])

    for i, col in enumerate(zip(*A)):
        array(f"column{i}", col)
        j.reserve(f"x{i}", [fp.pack(Q(d["start"][i]))], 2)
        j.cells(f"g{i} a{i} v{i} best{i}", 2)
    array("rhs", b)
    array("residual", [0] * len(b))
    j.reserve("last", [2 * (len(b) - 1)])
    j.reserve("limit", [d["limit"]])
    j.reserve("minuszero", [0o400000])
    j.reserve("first", [0], even=True)
    j.cells("idx current feasible")
    for name, value in (
        ("lower", d["lower"]),
        ("epsilon", d["epsilon"]),
        ("step", 1),
        ("half", "1/2"),
    ):
        j.reserve(name, [fp.pack(Q(value))], 2)
    j.cells(
        "empty constant value objective difference ceiling F rad root left right twice direction",
        2,
    )

    def each(pattern, sep="\n"):
        return sep.join(pattern.format(i=i) for i in range(n))

    macros = {
        "row": each("'('column{i} + 'idx) -> a{i}."),
        "dot": each("('a{i} * 'x{i})", " + "),
        "save": each("'x{i} -> best{i}."),
        "seed": each("'a{i} -> g{i}."),
        "grad": each("'left * 'g{i} + ('right * 'a{i}) / 'twice -> g{i}."),
        "norm": each("('g{i} * 'g{i})", " + "),
        "direction": each("('g{i} * 'v{i})", " + "),
        "print": each("print 'x{i}. print 'g{i}.") + "\nprint 'step. print 'constant.",
        "advance": each("'g{i} / 'root * 'step -> v{i}.\n'x{i} + 'v{i} -> x{i}."),
    }
    for name in ("evaluate", "gradient", "move"):
        text = j.template(name)
        for k, v in macros.items():
            text = text.replace("@" + k, v)
        j.module(name, text)
    return j


def dot(x, y):
    return sum(a * b for a, b in zip(x, y, strict=True))


def vertices(A, b, n):
    # Enumerate intersections of n active planes including coordinate planes.
    answer = set()
    for subset in combinations(range(len(b)), n):
        mat = [A[i] + [b[i]] for i in subset]
        for k in range(n):
            pivot = next((i for i in range(k, n) if mat[i][k]), None)
            if pivot is None:
                break
            mat[k], mat[pivot] = mat[pivot], mat[k]
            mat[k] = [x / mat[k][k] for x in mat[k]]
            for i, row in enumerate(mat):
                if i != k:
                    mat[i] = [x - row[k] * y for x, y in zip(row, mat[k])]
        else:
            x = tuple(row[-1] for row in mat)
            if all(dot(row, x) >= rhs for row, rhs in zip(A, b)):
                answer.add(x)
    return sorted(answer)


def decimal(q):
    return D(q.numerator) / D(q.denominator)


def gradient(A, b, x):
    values = [decimal(dot(row, x) - rhs) for row, rhs in zip(A, b)]
    k = next((i for i, v in enumerate(values) if v < 0), None)
    require(k is not None, "no violated constraint for gradient")

    # Central difference of the scalar R-conjunction at the recorded point.
    def f(axis, h):
        def L(i):
            return values[i] + h * decimal(A[i][axis])

        v = L(k)
        for i in range(len(values)):
            if i != k:
                w = L(i)
                v = (v + w - (v * v + w * w).sqrt()) / 2
        return v

    h = D("1e-16")
    return [float((f(i, h) - f(i, -h)) / (2 * h)) for i in range(len(x))]


def check(j, d, folder):
    A, b = constraints(d)
    c = list(map(Q, d["c"]))
    n = len(c)
    require(all(v >= 0 for v in c), "nonnegative objective required")
    corners = vertices(A, b, n)
    optimum = min((dot(c, v) for v in corners), default=None)
    eps = Q(d["epsilon"])
    path = []
    size = 2 * n + 2
    require(len(j.printer) == j.get("iterations") * size, "LP trace truncated")
    expected = list(map(float, map(Q, d["start"])))
    prev = None
    length = 1
    with localcontext() as ctx:
        ctx.prec = 60
        for offset in range(0, len(j.printer), size):
            rec = [fp.unpack(int(w, 8)) for w in j.printer[offset : offset + size]]
            point = rec[:-2:2]
            g = list(map(float, rec[1:-2:2]))
            step, rhs = rec[-2:]
            ref = gradient(A + [[-v for v in c]], b + [rhs], point)
            error = max(abs(a - bb) for a, bb in zip(g, ref))
            require(error < 2e-5, "gradient disagreement")
            require(
                max(abs(float(v) - u) for v, u in zip(point, expected)) < 2e-5,
                "LP update disagreement",
            )
            if prev is not None and dot(prev, g) <= 0:
                length /= 2
            require(step == length, "wrong step reduction")
            scale = length / dot(g, g) ** 0.5
            prev = [v * scale for v in g]
            expected = [float(v) + u for v, u in zip(point, prev)]
            path.append(
                {
                    "point": list(map(float, point)),
                    "gradient": g,
                    "error": error,
                    "step": float(step),
                    "ceiling": -float(rhs),
                }
            )
    status = {
        1: "step below epsilon",
        2: "lower bound contradicted",
        3: "iteration limit",
        4: "stationary",
    }[j.get("status")]
    best = (
        [fp.unpack(j.get(f"best{i}")) for i in range(n)] if j.get("feasible") else None
    )
    gap = None
    if best:
        require(
            optimum is not None
            and all(dot(row, best) >= rhs - Q(1, 100000) for row, rhs in zip(A, b)),
            "invalid incumbent",
        )
        gap = dot(c, best) - optimum
        require(
            abs(dot(c, best) - fp.unpack(j.get("objective"))) < Q(1, 100000),
            "objective mismatch",
        )
    if n == 2 and path:
        pts = [r["point"] for r in path]
        plot = SVG(720, 520, "R-gradient · accepted steps and feasible vertices")
        scale = 400 / max(1, max(abs(float(x)) for p in pts + corners for x in p))

        def xy(p):
            return (260 + float(p[0]) * scale, 460 - float(p[1]) * scale)

        for p in corners:
            x, y = xy(p)
            plot.rect(x - 4, y - 4, 8, 8, COLORS[1])
        plot.path([xy(p) for p in pts], COLORS[0])
        for i, p in enumerate(pts):
            x, y = xy(p)
            plot.rect(x - 2, y - 2, 4, 4, COLORS[0])
        plot.text(20, 500, status)
        plot.save(folder / "convergence.svg")
    return {
        "decoded": {
            "termination": status,
            "best": list(map(str, best)) if best else None,
            "iterations": path,
        },
        "reference": {
            "optimum": str(optimum) if corners else None,
            "feasible": bool(corners),
            "gap": str(gap) if best else None,
            "within_epsilon": best is not None and abs(gap) <= eps,
        },
    }
