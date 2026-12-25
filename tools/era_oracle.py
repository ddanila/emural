"""Independent checks for Y238–244 and Y281–283. No translator dependencies."""

from fractions import Fraction


def require(ok, message):
    if not ok:
        raise ValueError(message)


def lookup(d):
    values = d["values"]
    x = d["query"] - d["origin"]
    inside = 0 <= x <= (len(values) - 1) * d["step"]
    i = x // d["step"] if inside else 0
    hits = [v for k, v in zip(d["keys"], values, strict=True) if k == d["needle"]]
    bits = inside and not (d["step"] & (d["step"] - 1))
    return {
        "valid": [int(inside)],
        "index": [i],
        "simple": [values[i] if inside else 0],
        "binaryindex": [i if bits else 0],
        "binary": [values[i] if bits else 0],
        "hit": [int(bool(hits))],
        "first": [hits[0] if hits else 0],
        "count": [len(hits)],
        "matches": hits + [0] * (len(values) - len(hits)),
    }


def sigma(d, literal):
    # Expand the two functions pointwise, independently of the interval algorithm.
    def expand(key):
        v = [Fraction(0)]
        for end, y in zip(d["ends"], d[key], strict=True):
            v.extend([Fraction(y)] * (end + 1 - len(v)))
        return v

    k, r = expand("K"), expand("R")
    b1, b2, b3, b4, b5 = map(Fraction, d["b"])
    for a in range(1, 51):
        for n in range(1, d["N"] - 99):
            numerator = (
                b1 * sum(r[n + a : n + 51]) + b2 * sum(r[n + 52 : n + a + 51])
            ) * sum(k[a : n + a + 1])
            denominator = (
                b3 * sum(r[n + 1 : n + a + 1])
                + b4 * (b5 if literal else k[n])
                + b5 * r[n]
            )
            require(denominator, f"zero denominator at a={a}, n={n}")
            yield numerator / denominator


def solve(cost, demand):
    # Gauss-Jordan on [I-K | a] over the rationals.
    rows = [
        [int(i == j) - x for j, x in enumerate(row)] + [Fraction(demand[i])]
        for i, row in enumerate(cost)
    ]
    for i, row in enumerate(rows):
        pivot = row[i]
        rows[i] = [x / pivot for x in row]
        for j, r in enumerate(rows):
            if j != i:
                rows[j] = [x - r[i] * y for x, y in zip(r, rows[i], strict=True)]
    return [row[-1] for row in rows]


def production(d, literal):
    pending = d["demand"].copy()
    total = [0] * len(pending)
    eps = d["epsilon"]
    cost = [list(map(Fraction, row)) for row in d["cost"]]
    exact = solve(cost, pending)
    require(max(exact) < 1 << 17, "plan exceeds short magnitude")
    history = []
    for _ in range(512):
        again = False
        for j, column in enumerate(zip(*cost)):
            if not literal and pending[j] < eps:
                continue
            amount = pending[j]
            if not literal:
                pending[j] = 0
                total[j] += amount
            for i, factor in enumerate(column):
                if not factor and (i != j or any(column)):
                    continue
                if literal:
                    amount = pending[j]
                    pending[j] = 0
                    total[j] += amount
                pending[i] += int(factor * amount)
                again |= pending[i] >= eps
        history.append([x for pair in zip(pending, total) for x in pair])
        if not again:
            break
    else:
        raise ValueError("production did not converge in 512 passes")
    residual = [
        a + sum(k * x for k, x in zip(row, total)) - b
        for a, row, b in zip(d["demand"], cost, total)
    ]
    if not literal:
        require(max(pending) < eps, "unmet demand")
        for r, p, row in zip(residual, pending, cost):
            require(
                0 <= r - p <= len(history) * sum(bool(x) for x in row),
                "excessive rounding loss",
            )
        norm = max(map(sum, zip(*cost)))
        require(
            sum(abs(x - y) for x, y in zip(exact, total)) <= sum(residual) / (1 - norm),
            "solution outside residual bound",
        )
    return (
        {"pending": pending, "plan": total, "passes": [len(history)]},
        history,
        exact,
        residual,
    )
