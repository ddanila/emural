"""Y267–281. Clockwise lattice polygons and edge-to-edge assembly."""

from era_data import require
from era_overlay import Job, short, signed
from era_svg import COLORS, SVG

S = 4096


def prepare(d):
    pieces = d["pieces"]
    n = len(pieces)
    stride = sum(map(len, pieces)) - 2 * (n - 1) + 1
    require(
        n >= 2 and 0 < d["side"] <= 16 and 0 <= d.get("epsilon", 0) < 1, "bad puzzle"
    )
    j = Job("square")
    j.reserve("cornerx", [0] * 5)
    j.reserve("cornery", [0] * 5)
    j.reserve("three", [3])
    j.reserve("four", [4])
    j.cells(
        "link depth i k l bx by nx ny ax ay vx vy base count idx dx dy ux uy length target rc rs denom p q wx wy arg rest quot newlen first last top before after cx cy ex ey dot cross corners pops masks skipped"
    )
    for key, v in [
        ("scale", S),
        ("down", 131072 + 5),
        ("side", round(128 * d["side"] ** 2)),
        ("eps", int(128 * d.get("epsilon", 0))),
        ("stride", stride),
        ("total", n),
        ("mirror", int(d["mirror"])),
    ]:
        j.reserve(key, [v])
    vertices = []
    offsets = []
    for poly in pieces:
        validate(poly)
        require(
            len(poly) >= 3 and all(abs(x) <= 10 and abs(y) <= 10 for x, y in poly),
            "bad polygon",
        )
        offsets.append(len(vertices))
        vertices += poly * 2
    for axis, key in enumerate("xy"):
        j.reserve("source" + key, [short(v[axis] * S) for v in vertices])
        seed = [short(v[axis] * S) for v in pieces[0] + pieces[0][:1]]
        j.reserve("stack" + key, seed + [0] * (stride * n - len(seed)))
        j.reserve("clean" + key, [0] * stride)
    j.reserve("offset", offsets)
    j.reserve("size", list(map(len, pieces)))
    j.reserve("lengths", [len(pieces[0])] + [0] * (n - 1))
    j.reserve("used", [1] + [0] * (n - 1))
    for key in ("flip", "savei", "savek", "savel"):
        j.reserve(key, [0] * n)
    for name in (
        "main",
        "scan",
        "next",
        "match",
        "join",
        "rotate",
        "push",
        "reduce",
        "corners",
        "sidecheck",
        "pop",
        "reflect",
    ):
        j.module(name)
    return j


def edges(poly):
    return zip(poly, poly[1:] + poly[:1], strict=True)


def determinant(a, b, c):
    return ((b - a).conjugate() * (c - a)).imag


def validate(poly):
    pts = [complex(x, y) for x, y in poly]
    require(
        len(set(pts)) == len(pts)
        and all(determinant(a, b, c) <= 0 for a, b in edges(pts) for c in pts)
        and area(pts) > 0,
        "expected convex clockwise vertices",
    )


def area(poly):
    return sum(determinant(0, b, a) for a, b in edges(poly)) / 2


def square(polys, d):
    side = sum(map(area, polys)) ** 0.5
    # Independent separating-axis and convex hull checks. All coordinates
    # are small integers so these complex products are exact.
    if abs(round(128 * side**2) - round(128 * d["side"] ** 2)) > int(
        128 * d.get("epsilon", 0)
    ):
        return False
    for i, poly in enumerate(polys):
        for other in polys[:i]:
            if not any(
                all(determinant(a, b, c) >= 0 for c in right)
                for left, right in ((poly, other), (other, poly))
                for a, b in edges(left)
            ):
                return False
    points = sorted({z for poly in polys for z in poly}, key=lambda z: (z.real, z.imag))

    def half(seq):
        chain = []
        for z in seq:
            while len(chain) >= 2 and determinant(*chain[-2:], z) <= 0:
                chain.pop()
            chain.append(z)
        return chain[:-1]

    hull = half(points) + half(reversed(points))
    return (
        len(hull) == 4
        and -area(hull) == sum(map(area, polys))
        and all(abs(a - b) == side for a, b in edges(hull))
    )


def replay(d, stream):
    pieces = [[complex(*v) for v in poly] for poly in d["pieces"]]
    trace = []
    stats = {"trials": 0, "off_grid": 0, "rollbacks": 0}

    def read():
        value = next(stream, None)
        require(value is not None, "short search trace")
        return value

    def search(boundary, placed, mask):
        if len(placed) == len(pieces):
            return placed if square(list(placed.values()), d) else None
        for i, (a, b) in enumerate(edges(boundary)):
            for k, poly in enumerate(pieces):
                if k in placed:
                    continue
                flip = (mask >> (k - 1)) & 1
                for l, (c, e) in enumerate(edges(poly)):
                    stats["trials"] += 1
                    if abs(c - e) != abs(a - b):
                        continue
                    rest = poly[l + 2 :] + poly[:l] if l < len(poly) - 1 else poly[1:-1]
                    if flip:
                        c, e = e.conjugate(), c.conjugate()
                        rest = [z.conjugate() for z in reversed(rest)]
                    factor = (b - a) * (c - e).conjugate()
                    norm = ((c - e) * (c - e).conjugate()).real
                    nums = [(z - e) * factor for z in rest]
                    if any(z.real % norm or z.imag % norm for z in nums):
                        stats["off_grid"] += 1
                        continue
                    require(
                        [read() for _ in range(5)] == [len(placed), i, k, l, flip],
                        "different candidate order",
                    )
                    insert = [complex(read(), read()) / S for _ in rest]
                    require(insert == [a + z / norm for z in nums], "rotation mismatch")
                    updated = {**placed, k: [b, a, *insert]}
                    trace.append(
                        (f"Join {i} · piece {k} · edge {l} · mask {mask}", updated)
                    )
                    answer = search(
                        boundary[: i + 1] + insert + boundary[i + 1 :], updated, mask
                    )
                    if answer:
                        return answer
                    require(read() == 0, "missing rollback")
                    stats["rollbacks"] += 1
                    trace.append((f"Undo piece {k}", placed))
        return None

    for mask in range(1 << (len(pieces) - 1) if d["mirror"] else 1):
        answer = search(pieces[0], {0: pieces[0]}, mask)
        if answer:
            break
    stats["mask"] = mask
    require(next(stream, None) is None, "extra search events")
    return trace, answer, stats


def draw(path, title, steps):
    svg = SVG(720, 60 + 240 * ((len(steps) + 2) // 3), title)
    for i, (label, polys) in enumerate(steps):
        x, y = 120 + i % 3 * 240, 160 + i // 3 * 240
        points = [z for poly in polys.values() for z in poly]
        xmin, xmax = min(z.real for z in points), max(z.real for z in points)
        ymin, ymax = min(z.imag for z in points), max(z.imag for z in points)
        scale = 170 / max(xmax - xmin, ymax - ymin)
        center = complex(xmin + xmax, ymin + ymax) / 2
        for k, poly in polys.items():
            svg.path(
                [
                    (x + (z - center).real * scale, y - (z - center).imag * scale)
                    for z in poly
                ],
                COLORS[k % len(COLORS)],
                True,
            )
        svg.text(x - 105, y + 110, label, 12)
    svg.save(path)


def check(j, d, folder):
    trace, answer, stats = replay(d, iter(signed(int(w, 8) >> 18) for w in j.printer))
    require(
        j.get("status") == (1 if answer else 2)
        and all(
            j.get(v) == stats[k]
            for k, v in zip(
                stats, ("iterations", "skipped", "pops", "masks"), strict=True
            )
        ),
        "search outcome differs",
    )
    inputs = [
        (f"Piece {k}", {k: [complex(*p) for p in poly]})
        for k, poly in enumerate(d["pieces"])
    ]
    draw(folder / "pieces.svg", "Input polygons", inputs)
    draw(
        folder / "search.svg",
        "Search · first 60 joins and rollbacks",
        trace[:60] or [("No matching edge", inputs[0][1])],
    )
    draw(
        folder / "result.svg",
        "Square assembly",
        [("Verified square", answer)]
        if answer
        else [("Search exhausted", inputs[0][1])],
    )
    return {
        "decoded": {
            "solved": bool(answer),
            "placements": {
                k: [[int(z.real), int(z.imag)] for z in poly]
                for k, poly in (answer or {}).items()
            },
        },
        "reference": stats,
    }
