"""Chapter VII. Run both compilers and all three CPU loading paths per dataset."""

import csv
import json
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import era_apps
import era_source
from era_data import ROOT, prepare


def data(name, stem):
    return json.loads((ROOT / name / (stem + ".json")).read_text())


def run(name, d, literal=False):
    report = era_apps.build(name, d, folder, sys.argv[1], literal)
    assert (folder / "program.umt").read_bytes() == (folder / "native.umt").read_bytes()
    assert len(report["runs"]) == 3
    for metrics in report["runs"].values():
        assert 0 < metrics["instructions"] <= metrics["tacts"]
    return report


def rejects(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(args)


with Path("reference/books/applications.csv").open() as f:
    inventory = list(csv.DictReader(f))
assert [r["id"] for r in inventory] == [f"VII.{n}" for n in range(1, 8)] + [
    f"E{n:02}" for n in range(1, 32)
]
assert {
    p for r in inventory for p in range(int(r["first_scan"]), int(r["last_scan"]) + 1)
} == set(range(238, 288))
assert inventory[14]["id"] == "E08" and inventory[14]["review"] == "reviewed"
assert all(r["implementation"] != "-" for r in inventory[:7])
for r in inventory:
    assert None not in r and all(r.values())
    if r["id"].startswith("E"):
        assert r["implementation"] == r["id"]
        assert (ROOT.parent / "exercises" / r["id"]).is_dir()
    else:
        assert any((ROOT / r["implementation"]).glob("*.era"))

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    grid = data("lookup", "grid")
    for x in (0, 7, 8, 11, 12, 19, 24, 25):
        result = run("lookup", dict(grid, query=x))
        assert result["decoded"]["matches"][:3] == [11, 35, 54]
    for needle in (0, 2, 7):
        run("lookup", dict(grid, keys=[2, 7], values=[0, 77], needle=needle, query=12))
    run("lookup", dict(grid, step=3, needle=100))
    run("lookup", dict(grid, keys=[7], values=[3], query=8, step=1))
    print("Y281–283 grid, binary step, first and repeated keys passed")

    table = data("sigma", "table")
    standard = run("sigma", table)
    literal = run("sigma", table, True)
    assert len(standard["decoded"]) == 100
    assert standard["reference"]["exact_packed_matches"] == 100
    assert standard["decoded"][0] == "65" and literal["decoded"][0] == "195/2"
    assert standard["raw"] != literal["raw"]
    # One-point intersections, empty second sum at a=1, outermost endpoints.
    run("sigma", dict(table, N=101, ends=[101], R=[1], K=[1]))
    print("Y242–244 full sigma grid and denominator witness passed")

    for path in sorted((ROOT / "production").glob("*.json")):
        d = json.loads(path.read_text())
        result = run("production", d)
        if path.stem == "multiple":
            assert result["decoded"]["plan"] == [64, 32, 16]
            assert run("production", d, True)["decoded"]["plan"] == [64, 32, 0]
        if path.stem == "threshold":
            assert result["decoded"]["plan"] == [2, 8]
        if path.stem == "cycle":
            assert result["decoded"]["passes"][0] > 1
    # A skipped group must skip its remaining sparse rows too.
    skip = {
        "demand": [44, 120, 58],
        "epsilon": 2,
        "cost": [[0, 0, 0], [0, "1/16", 0], ["1/16", "3/16", "3/16"]],
    }
    assert run("production", skip)["decoded"]["passes"] == [3]
    print("Y238–242 production cases and cleared-demand witness passed")

    rejects(prepare, "lookup", dict(grid, step=0), False)
    rejects(prepare, "sigma", dict(table, N=100), False)
    rejects(prepare, "sigma", dict(table, ends=[102] * 7), False)
    rejects(prepare, "sigma", dict(table, N=110, ends=[110], K=[1], R=[1]), False)
    rejects(prepare, "production", {"demand": [1], "cost": [[1]], "epsilon": 1}, False)
    rejects(era_source.encode, "call '0100 @missing 0101. halt. end")
    rejects(run, "sigma", dict(table, b=[1, 1, 0, 0, 0]))
    if "--extended" in sys.argv:
        rng = random.Random(1963)
        for _ in range(16):
            n = rng.randrange(1, 10)
            run(
                "lookup",
                dict(
                    grid,
                    step=1 << rng.randrange(5),
                    keys=rng.choices(range(5), k=n),
                    values=rng.choices(range(100), k=n),
                    needle=rng.randrange(6),
                    query=rng.randrange(40),
                ),
            )
            run(
                "production",
                {
                    "demand": [rng.randrange(128) for _ in range(3)],
                    "epsilon": rng.randrange(1, 5),
                    "cost": [
                        [f"{rng.randrange(4)}/16" for _ in range(3)] for _ in range(3)
                    ],
                },
            )
        for _ in range(4):
            run(
                "sigma",
                dict(
                    table,
                    ends=sorted(rng.sample(range(1, 102), 6)) + [102],
                    K=rng.choices(range(1, 10), k=7),
                    R=rng.choices(range(1, 10), k=7),
                ),
            )
        print("36 seeded Chapter VII datasets passed")
