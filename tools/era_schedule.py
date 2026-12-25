"""Y253–267 shop scheduling, one provisional candidate per machine."""

import itertools
from fractions import Fraction

from era_data import require
from era_overlay import Job, save
from era_svg import COLORS, SVG


def prepare(d, literal=False):
    machines, batches = d["machines"], d["batches"]
    require(
        machines
        and batches
        and 0 <= d["epsilon"] < d["shift"]
        and d["reserve_delay"] >= 0,
        "invalid shop",
    )
    j = Job("schedule")
    j.literal = literal

    def scalar(key, v):
        require(type(v) is int and 0 <= v < 131072, "bad clock or input")
        j.reserve(key, [v], even=True)

    for k in [
        "batch",
        "op",
        "piece",
        "reps",
        "work",
        "option",
        "options",
        "machine",
        "primary",
        "spare",
        "free",
        "preferred",
        "alternative",
        "retry",
        "rate",
        "rest",
        "duration",
        "delay",
        "earliest",
        "minend",
        "start",
        "wait",
        "room",
        "extra",
        "candidate",
        "stopat",
        "waited",
        "num",
        "den",
        "importance",
        "rival",
        "other",
        "divisor",
        "lhs",
        "rhs",
        "best",
        "chosen",
    ]:
        scalar(k, 0)
    for k, v in [
        ("period", d["shift"]),
        ("epsilon", d["epsilon"]),
        ("threshold", d["reserve_delay"]),
        ("infinity", 131071),
        ("lastmachine", len(machines) - 1),
        ("lastbatch", len(batches) - 1),
    ]:
        scalar(k, v)
    header = []
    operations = []
    choices = []
    for b in batches:
        start = len(operations)
        require(
            b["route"] and b["quantity"] > 0 and b["allowance"] > 0, "invalid batch"
        )
        header.append(
            [
                start,
                start,
                start + len(b["route"]) - 1,
                len(b["route"]),
                b["quantity"],
                b["priority"],
                b["allowance"],
                b["release"],
                b["release"],
                0,
            ]
        )
        for op in b["route"]:
            ids = op["machines"]
            require(
                op["unit"] > 0 and all(0 <= m < len(machines) for m in ids),
                "bad operation",
            )
            operations.append([op["unit"], op.get("lag", 0), len(choices), len(ids)])
            choices += ids
    require(all(m["speed"] > 0 for m in machines), "machine speed")
    j.records(
        "gamma",
        "beginop cursor endop size qty priority budget previous finish accum",
        header,
    )
    j.records("alpha", "unit lag head count", operations)
    j.reserve("eligible", choices or [0])
    j.records(
        "nu",
        "speed setup available reserve",
        [
            [
                m["speed"],
                m["setup"],
                m.get("available", 0),
                int(m.get("reserve", False)),
            ]
            for m in machines
        ],
    )
    j.records(
        "rho",
        "present owner when pref until numer denom waiting",
        [[0] * 8 for _ in machines],
    )
    require(max(j.initial.values()) < 131072, "negative clock value")
    j.module("scan", j.template("choose"))
    for name in (
        "group",
        "duration",
        "roundtime",
        "score",
        "compete",
        "compare",
        "win",
        "commit",
    ):
        body = j.template(name)
        if literal and name == "compete":
            body = body.replace("'importance <= 'rival", "'rival <= 'importance")
        j.module(name, body)
    return j


def simulate(d, literal):
    machines, batches = d["machines"], d["batches"]
    clock = [m.get("available", 0) for m in machines]
    shift, e = d["shift"], d["epsilon"]
    state = [[0, b["release"], b["release"], 0] for b in batches]
    output = []
    while True:
        candidates = []
        base = 0
        for p, (b, s) in enumerate(zip(batches, state)):
            route = b["route"]
            while s[0] < len(route) and not route[s[0]]["machines"]:
                s[2] += route[s[0]]["unit"] * b["quantity"]
                s[1] = s[2]
                s[0] += 1
            idx, prev, finish, acc = s
            base += len(route)
            if idx == len(route):
                continue
            op = route[idx]
            lag = op.get("lag", 0)
            ids = op["machines"]

            def earliest(res, ids=ids):
                return min(
                    (i for i in ids if bool(machines[i].get("reserve")) == res),
                    key=clock.__getitem__,
                    default=None,
                )

            m, r = earliest(False), earliest(True)
            if m is None:
                return output, 2

            def assignment(m, op=op, b=b, prev=prev, finish=finish, lag=lag):
                mac = machines[m]
                duration = (
                    mac["setup"]
                    + (op["unit"] * b["quantity"] + mac["speed"] - 1) // mac["speed"]
                )
                ready = max(prev, finish - duration) + lag
                return duration, ready, max(clock[m], ready)

            length, ready, t = assignment(m)
            if r is not None and t - ready > d["reserve_delay"] and clock[r] < clock[m]:
                m = r
                length, ready, t = assignment(m)
            remaining = shift - t % shift
            if length > remaining:
                extra = (t + length) % shift
                adjusted = (
                    remaining
                    if remaining <= e
                    else length - extra
                    if extra <= e
                    else length
                )
                if (
                    remaining <= e
                    and length > 2 * remaining
                    or t + adjusted < finish + lag
                ):
                    t += remaining
                else:
                    length = adjusted
            waited = acc + t - ready
            ratio = Fraction(waited * len(route), b["allowance"] * (idx + 1))
            candidates.append(
                (
                    (
                        t,
                        m,
                        -b["priority"] if literal else b["priority"],
                        -max(1, ratio),
                        t + length,
                        p,
                    ),
                    waited,
                    base - len(route) + idx,
                )
            )
        if not candidates:
            return output, 1
        (t, m, _, _, end, p), waited, op = min(candidates)
        output.append([p, op, m, t, end])
        clock[m] = end
        state[p] = [state[p][0] + 1, t, end, waited]


def check(j, d, folder):
    raw = [int(w, 8) >> 18 for w in j.printer]
    rows = [raw[k : k + 5] for k in range(0, len(raw), 5)]
    expected, status = simulate(d, j.literal)
    require(
        rows == expected
        and status == j.get("status")
        and j.get("iterations") == len(rows),
        "scheduling decisions differ",
    )
    # Independent resource, precedence and coverage checks on the actual omega table.
    batches = d["batches"]
    machines = d["machines"]
    bybatch = [[] for b in batches]
    bymachine = [[] for m in machines]
    shifts = {}
    for p, o, m, t, end in rows:
        require(t < end and t >= machines[m].get("available", 0), "invalid clock")
        bybatch[p].append((o, m, t, end))
        bymachine[m].append((p, o, t, end))
        for k in range(t // d["shift"], (end - 1) // d["shift"] + 1):
            shifts.setdefault(k, []).append(
                [p, o, m, max(t, k * d["shift"]), min(end, (k + 1) * d["shift"])]
            )
    for seq in bymachine:
        require(all(a[3] <= b[2] for a, b in itertools.pairwise(seq)), "double booking")
    base = 0
    for b, seq in zip(batches, bybatch):
        prev = finish = b["release"]
        cursor = iter(seq)
        for k, op in enumerate(b["route"]):
            if not op["machines"]:
                finish += b["quantity"] * op["unit"]
                prev = finish
                continue
            row = next(cursor, None)
            if row is None and status == 2:
                break
            require(
                row is not None and row[0] == base + k and row[1] in op["machines"],
                "route mismatch",
            )
            lag = op.get("lag", 0)
            require(row[2] >= prev + lag and row[3] >= finish + lag, "Y254 precedence")
            prev, finish = row[2:]
        base += len(b["route"])
    save(folder / "shifts.json", shifts)
    for name, groups in (("Machines", bymachine), ("Batches", bybatch)):
        svg = SVG(860, 104 + len(groups) * 56, "Shop schedule · " + name)
        end = max([r[-1] for r in rows] + [1])
        scale = 740 / end
        for x in range(0, end + 1, d["shift"]):
            svg.rect(80 + x * scale, 57, 1, 56 * len(groups), "#b9b6aa")
            svg.text(80 + x * scale, 53, x)
        for i, group in enumerate(groups):
            y = 65 + i * 56
            svg.text(22, y + 21, f"{name[0]}{i}")
            for a, b, t, e in group:
                label = a if name == "Machines" else b
                if name == "Batches":
                    y = 65 + i * 56 + 18 * (group.index((a, b, t, e)) % 2)
                svg.rect(
                    80 + t * scale, y, (e - t) * scale, 18, COLORS[label % len(COLORS)]
                )
                if (e - t) * scale > 25:
                    svg.text(
                        83 + t * scale,
                        y + 14,
                        ("B" if name == "Machines" else "M") + str(label),
                        12,
                        "white",
                    )
        svg.save(folder / (name.lower() + ".svg"))
    return {
        "decoded": {
            "operations": rows,
            "machines": bymachine,
            "batches": bybatch,
            "shifts": shifts,
            "complete": status == 1,
        }
    }
