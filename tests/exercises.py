"""Translate and replay every Chapter VII exercise on the production CPU."""

import json
import math
import random
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import era_exercises as ex


def run(key, d=None, v="standard"):
    with tempfile.TemporaryDirectory() as tmp:
        report = ex.build(
            key, ex.dataset(key, v) if d is None else d, Path(tmp), sys.argv[1], v
        )
        ET.parse(Path(tmp) / "result.svg")
        assert len(report["runs"]) == 3 and report["memory"]["peak_halves"] <= 2048
        for name in report["memory"]["modules"]:
            path = Path(tmp) / name
            assert (path / "program.umt").read_bytes() == (
                path / "native.umt"
            ).read_bytes()
        return report["decoded"], report["printer"]


baseline = {}
for key in ex.IDS:
    for variant in ex.variants(key):
        got = run(key, v=variant)
        if variant == "standard":
            baseline[key] = got
        elif variant not in ("literal", "print"):
            assert got == baseline[variant if key == "E08" else key]
    print(key, "passed", flush=True)
for x in (-2, 0, 1, 2):
    run("E01", {"x": x}, "switch")
run("E07", {"values": [], "epsilon": 1})
run("E07", {"values": [-4, 2], "epsilon": 1})
for n in (0, 1, 13):
    run("E11", {"n": n})
for n, m in ((0, 0), (7, 7), (37, 18)):
    run("E12", {"n": n, "m": m})
for x in ("-3/4", 0, "1/4"):
    for key in ("E13", "E14"):
        run(key, dict(ex.dataset(key, "standard"), x=x))
for v in ("standard", "minus-prime"):
    run("E15", {"values": [0, 1 << 35, 0], "key": 0}, v)
    run("E16", {"values": [4, 4, 4], "key": 4, "new": 4}, v)
    run("E15", {"values": [], "key": 0}, v)
run("E17", {"x": [0, 0], "y": [1, 2]})
for src, dst in [
    ([1, 2, 3], [0, 1, 2]),
    ([0, 2, 4], [2, 4, 0]),
    ([0, 1], [0, 1]),
    ([], []),
]:
    run("E20", {"values": [1, 2, 3, 4, 5], "source": src, "destination": dst})
for v in ("standard", "print"):
    run("E21", {"x": [0, -1, 3], "y": [0, -2]}, v)
for v in ("standard", "minus-prime"):
    run("E22", {"x": [3, 3], "y": [0, 1]}, v)
run("E30", {"upper": [[1, 2, 3], [4, 6], [9]]})
for key in ex.IDS[22:]:
    for v in ex.variants(key):
        run(key, {"upper": [[0]], "matrix": [[0]], "key": 0, "new": 1}, v)


def reject(key, d):
    try:
        run(key, d)
    except (ValueError, OverflowError):
        return
    raise AssertionError(f"invalid {key} accepted")


reject("E11", {"n": 14})
reject("E12", {"n": 38, "m": 19})
reject("E13", dict(ex.dataset("E13", "standard"), limit=1))
reject("E20", {"values": [0], "source": [0], "destination": [1]})
reject("E29", {"upper": [[1], [2]]})
reject("E10", {"values": [131070, 2], "epsilon": 1})
assert run("E17", v="literal")[0]["total"] != baseline["E17"][0]["total"]
assert run("E22", v="literal")[0]["second"] != baseline["E22"][0]["second"]


def library(name, x, cosine=False):
    import standard
    import ural

    mantissa, exponent = math.frexp(x)
    unit = 1 << 35
    pc, mem, _ = standard.job(
        name,
        int(abs(mantissa) * unit) + (unit if x < 0 else 0),
        abs(exponent) + (131072 if exponent < 0 else 0),
        cosine=cosine,
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "library.mem"
        path.write_text(ural.image(pc, mem))
        state = json.loads(
            subprocess.check_output(
                [sys.argv[1], path, "--stop-phi", "--max-tacts", "5000"]
            )
        )
        assert state["reason"] == "halt"
        p, q = [int(w, 8) for w in state["printer"]]
        return math.ldexp(
            (unit - q if q >= unit else q) / unit,
            (unit - p if p >= unit else p) // (1 << 18),
        )


for name, cosine, field in [
    ("sincos-fp", False, "sinval"),
    ("sincos-fp", True, "cosval"),
    ("atan-fp", False, "atanval"),
]:
    assert math.isclose(
        library(name, 2 / 3, cosine), baseline["E13"][0][field], abs_tol=2e-6
    )

if "--extended" in sys.argv:
    rng = random.Random(1963)
    for n in range(1, 6):
        xs = [rng.randint(-5, 5) for _ in range(n)]
        ys = [rng.randint(-5, 5) for _ in range(n)]
        for key in ("E04", "E05", "E06", "E09", "E10"):
            run(key, {"values": xs, "epsilon": 15})
        run("E17", {"x": xs, "y": ys})
        run("E21", {"x": ys, "y": xs})
        words = [[rng.randrange(4) for _ in range(n)] for _ in range(n)]
        for key in ("E24", "E25", "E26"):
            d = {"matrix": words, "key": 2, "new": 0}
            assert run(key, d) == run(key, d, "minus-prime")
        upper = [
            [rng.randint(-2, 2) if j != i else 12 for j in range(i, n)]
            for i in range(n)
        ]
        matrix = [[upper[min(i, j)][abs(i - j)] for j in range(n)] for i in range(n)]
        packed = {"upper": upper}
        dense = {"matrix": matrix}
        a = run("E23", dense)[0]
        b = run("E27", packed)[0]
        assert all(a[k] == v for k, v in b.items())
        full = run("E28", dense)[0]["out"]
        assert run("E29", packed)[0]["out"] == [
            full[i * n + j] for i in range(n) for j in range(i, n)
        ]
        run("E30", packed)
    print("Seeded exercises and symmetric/dense parity passed")
