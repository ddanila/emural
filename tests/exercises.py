"""Translate and replay every Chapter VII exercise on the production CPU."""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import era_exercises as ex


def run(key, d=None, v="standard"):
    with tempfile.TemporaryDirectory() as tmp:
        report = ex.build(
            key, ex.dataset(key, v) if d is None else d, Path(tmp), sys.argv[1], v
        )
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
