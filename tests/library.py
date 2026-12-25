"""Smolnikov M281–282. Execute the reviewed words using the production runner."""

import argparse
import csv
import json
import random
import subprocess
import sys
import tempfile
from collections import Counter
from decimal import Decimal as D
from decimal import getcontext
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import smolnikov as sm
import ural

U = sm.UNIT
getcontext().prec = 70


def rejects(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError("accepted invalid input")


def invoke(memory, *, tape=False, trace=False, measure=False, flags=()):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / ("deck.upt" if tape else "drum.mem")
        path.write_text((ural.tape if tape else ural.image)(sm.ENTRY, memory))
        cmd = [runner, path, "--max-tacts", "12000", *flags]
        log, dump = Path(tmp) / "trace", Path(tmp) / "end.mem"
        if trace or measure:
            cmd.extend(["--trace", log])
        if trace:
            cmd.extend(["--dump-drum", dump])
        proc = subprocess.run(cmd, text=True, capture_output=True, timeout=30)
        if proc.returncode:
            raise AssertionError(
                (proc.returncode, proc.stdout[:400], proc.stderr[:500])
            )
        result = json.loads(proc.stdout)
        assert result["reason"] == "halt"
        if measure:
            measuring = False
            result["durations"] = []
            with log.open() as stream:
                for line in stream:
                    if " execute 3000 " in line and not measuring:
                        first = int(line.split()[0])
                        measuring = True
                    elif " execute 3033 " in line:
                        assert measuring
                        result["durations"].append(int(line.split()[0]) - first + 1)
                        measuring = False
            assert not measuring
        if trace:
            final = ural.parse(dump.read_text())[1]
            assert all(final[a] == v for a, v in memory.items())
            result["events"] = [
                (int(t), name, *map(lambda x: int(x, 8), args))
                for t, name, *args in map(str.split, log.read_text().splitlines())
            ]
        return result


def verify_sources():
    with (sm.LIB / "catalogue.csv").open(encoding="utf-8") as stream:
        entries = list(csv.DictReader(stream))
    scans = set()
    for entry in entries:
        assert None not in entry and all(entry.values())
        lo, hi = map(int, entry["scans"].split("-"))
        scans.update(range(lo, hi + 1))
    assert scans == set(range(249, 326))
    assert len({e["id"] for e in entries}) == len(entries)
    for mode in ("fixed", "floating"):
        assert len({e["zone"] for e in entries if e["mode"] == mode}) == 10

    h = sm.reviewed_log()
    lines = []
    start, body, labels = ural.assemble((sm.LIB / "log32.asm").read_text(), lines)
    assert start == 0 and labels["mask"] == 0o54 and body == dict(enumerate(h))
    assert "\n".join(lines) + "\n" == (sm.LIB / "log32.lst").read_text()
    assert sm.targets(sm.words(h[0o54:-4]), *h[-4:-2]) == [
        1,
        2,
        3,
        4,
        7,
        0o10,
        0o11,
        0o14,
        0o15,
        0o22,
        0o23,
        0o25,
        0o27,
    ]
    # M256–257, M287–288. S2 precedes S1 in memory.
    assert sm.targets([0o023067777777, 0o261112050165], 0o61, 0o60) == [
        1,
        3,
        4,
        0o10,
        0o13,
        0o16,
        0o20,
        0o25,
        0o27,
        0o35,
        0o36,
        0o37,
        0o41,
        0o46,
        0o51,
        0o52,
        0o56,
        0o57,
        0o61,
    ]
    rejects(sm.targets, [0o261112050164], 0o61, 0o60)
    rejects(sm.parse, "0001 777778 000000")
    rejects(sm.parse, "0000 123456 000000\n0001 000000 000000")
    assert sm.relocate(h, 0o54, 0o1200)[0o1201] == 0o211234
    for base in (1, sm.ENTRY, 0o3700):
        rejects(sm.job, [1], base)
    for pos in (0o11, 0o55, 0o61):
        bad = h.copy()
        bad[pos] ^= 1
        rejects(sm.relocate, bad, 0o54, 0o1200)
    tan = sm.parse((sm.LIB / "tan.oct").read_text())
    assert sm.relocate(tan, 0o40, 0o1200)[0o1207] == 0o415236
    # Compare independent checksums with real 26, store and reload (M138).
    ln = sm.parse((sm.LIB / "ln.oct").read_text())
    assert sm.relocate(ln, 0o60, 0o1200)[0o1201] == 0o071242
    assert sm.words(ln)[20] == 0o002320625250 and sm.words(h)[18] == 0o002323625250
    for source, expected in [
        (h, 0o001776403237),
        (tan, 0o522073220625),
        (ln, 0o143027217125),
    ]:
        assert sm.words(source)[-1] == expected
        assert sm.checksum(sm.words(source)[:-1]) == expected
        offset = len(source) - 4
        driver = f""".org 20
CONST 0
BEGIN {0o4000 + offset:o}
again: -SUM {0o4100 + offset:o}
LOOP again
STORE 4060
LOAD 4060
PRINT
HALT 0"""
        mem = ural.assemble(driver)[1]
        mem.update(enumerate(source[:-2], 0o100))
        result = invoke(mem)
        assert not result["phi"] and result["printer"] == [f"{expected:012o}"]


def paths():
    # Normal, overflow and domain-error paths, including both signed zeros.
    for base in (0o100, 0o1200, 0o3400):
        samples = [U // 2, U - 1, U // 4, U // 2]
        mem = sm.job(samples, base)
        for tape in (False, True):
            result = invoke(mem, tape=tape, trace=True)
            assert result["printer"] == [
                "405427103002",
                "000000000004",
                "413056206000",
                "405427103002",
            ]
            assert not result["phi"] and result["counter"] == "0000"
            events = result["events"]
            first = next(
                t for t, k, a, *_ in events if k == "execute" and a == sm.ENTRY
            )
            writes = [a for t, k, a, *_ in events if k == "write" and t >= first]
            assert writes == [0o3771, 0o3710, 0o3712, 0o3714, 0o3714, 0o3716] * len(
                samples
            )
            steps = [
                (t, a, v)
                for t, k, a, v, *_ in events
                if k == "execute" and base <= a < base + 0o54
            ]
            assert len(steps) == 35 * len(samples)
            for i in range(len(samples)):
                call = steps[35 * i : 35 * (i + 1)]
                assert call[0][1] == base and call[-2][1:] == (base + 0o32, 0o303771)
                assert call[-1][1:] == (base + 0o33, 0o220000 + sm.ENTRY + 5 * i + 4)
                assert call[-2][0] - call[0][0] + 1 == 34
                # S at the return is modified ones' complement, PRINT uses direct code.
                state = next(e for e in events if e[:2] == (call[-1][0], "state"))
                direct = int(result["printer"][i], 8)
                assert state[5] == (direct if direct < U else 4 * U - 1 - (direct - U))
        for x in (0, U, U + 1, U + U // 2, 2 * U - 1):
            result = invoke(sm.job([x], base), trace=True)
            assert result["pc"] == f"{base + 0o35:04o}" and not result["printer"]
            assert result["R"] == "000024000000"
            assert result["tacts"] == (8 if x in (0, U) else 16 if x == U + 1 else 17)
    for x in range(1, 9):
        base = 0o1200
        result = invoke(sm.job([x], base), trace=True)
        steps = [e for e in result["events"] if e[1] == "execute"]
        assert result["phi"] == (x < 8) and result["tacts"] == (41 if x == 8 else 40)
        assert (base + 3 in [e[2] for e in steps]) == (x == 8)
        if x < 8:
            blocked = invoke(sm.job([x], base), flags=["--block-phi"])
            assert blocked["tacts"] == 41 and blocked["phi"]


def inputs(count):
    points = set(range(1, 9))
    for k in range(35):
        for mid in (1 << k, int(D(2).sqrt() * (1 << k))):
            points.update(x for x in range(mid - 1, mid + 2) if 0 < x < U)
    points.add(U - 1)
    rng = random.Random(1957)
    # Cycle through exponent bands, skipping exhausted small bands.
    k = 0
    while len(points) < count:
        lo = 1 << k
        points.add(rng.randrange(lo, lo * 2))
        k = (k + 1) % 35
    return sorted(points)


def reference(x, constants):
    """Integer evaluation of the listing for non-overflowing inputs."""

    def rounded(num, den=U):
        magnitude = (abs(num) * 2 + den) // (2 * den)
        return -magnitude if num < 0 else magnitude

    ln2, center, a3, a2, a1, a0 = constants
    p = x.bit_length() - 35
    half = rounded(x << -p, 2)
    beta = rounded((2 * p - 1) * ln2, 64)
    u = rounded((half - center) * U, half + center)
    square = rounded(u * u)
    poly = a3
    for coefficient in (a2, a1, a0):
        poly = coefficient + rounded(poly * square)
    return beta + rounded(u * poly)


def campaign(count):
    constants = sm.words(sm.reviewed_log())[16:22]
    xs = inputs(count)
    summary = {}
    timings = Counter()
    for start in range(0, len(xs), 192):
        batch = xs[start : start + 192]
        out = invoke(sm.job(batch, 0o3000), measure=True)
        assert len(out["printer"]) == len(batch)
        assert out["phi"] == (batch[0] < 8)
        assert out["tacts"] == 1 + 40 * len(batch) - sum(x < 8 for x in batch)
        assert out["durations"] == [34 if x < 8 else 35 for x in batch]
        timings.update(out["durations"])
        for x, bits in zip(batch, out["printer"]):
            y = int(bits, 8)
            if x >= 8:
                observed = y if y < U else U - y
                assert observed == reference(x, constants), (
                    x,
                    observed,
                    reference(x, constants),
                )
            exact = (D(x) / U).ln() * U / 32
            err = abs(D(y if y < U else U - y) - exact)
            key = "overflow" if x < 8 else "ordinary"
            row = summary.setdefault(key, dict(samples=0, above_bound=0, max_ulp=D(-1)))
            row["samples"] += 1
            row["above_bound"] += int(err > 4)
            if err > row["max_ulp"]:
                row.update(max_ulp=err, worst_input=f"{x:012o}", output=bits)
    for row in summary.values():
        row["max_absolute"] = format(row["max_ulp"] / U, ".12E")
        row["max_ulp"] = format(row["max_ulp"], ".12f")
    return dict(
        results=summary,
        entry_through_jump={str(k): v for k, v in timings.items()},
        samples=len(xs),
        unexpected_stops=0,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runner")
    p.add_argument("--extended", action="store_true")
    if not __debug__:
        p.error("run without -O")
    args = p.parse_args()
    runner = args.runner
    verify_sources()
    paths()
    report = campaign(100000 if args.extended else 4096)
    print(json.dumps(report, indent=2))
    golden = sm.LIB / f"log32-{report['samples']}.json"
    assert report == json.loads(golden.read_text()), "recheck historical discrepancies"
