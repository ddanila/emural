"""End-to-end tests for the Chapter VII overlay jobs."""

import json
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from era_apps import build
from era_data import DEFAULT, ROOT
from era_overlay import Job

runner = sys.argv[1]


def data(name, stem=None):
    return json.loads((ROOT / name / ((stem or DEFAULT[name]) + ".json")).read_text())


def run(name, d, literal=False):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        report = build(name, d, path, runner, literal)
        manifest = report["memory"]
        assert manifest["peak_halves"] <= 2048
        assert report["runs"]["reload.upt"]["magnetic_reads"] >= 2
        for key in manifest["modules"]:
            assert (path / key / "program.umt").read_bytes() == (
                path / key / "native.umt"
            ).read_bytes()
        for svg in path.glob("*.svg"):
            ET.parse(svg)
        return report


def rejects(f, *args):
    try:
        f(*args)
    except ValueError:
        return
    raise AssertionError("invalid input accepted")


def overlays():
    with tempfile.TemporaryDirectory() as tmp:
        job = Job("test")
        job.module("start", "0003 -> status.\noverlay finish")
        job.module("finish", "0001 + 'status -> status. halt.")
        r = job.link(Path(tmp), runner)
        assert r["status"] == 4 and r["runs"]["reload.upt"]["magnetic_reads"] == 4
        rejects(job.install, {0o11: 0})
        broken = Job("test")
        broken.module("invalid", "overlay unknown")
        rejects(broken.link, Path(tmp), runner)
    print("Overlay recording, transfer, shared state and collision checks passed")


def weights():
    general = data("weights")
    run("weights", general)
    rejects(run, "weights", dict(general, symmetric=True))
    sym = data("weights", "symmetric")
    assert run("weights", sym, True)["decoded"] != run("weights", sym)["decoded"]
    for samples in (
        sym["input"],
        [[1] * 23 for _ in range(23)],
        [[int(i == j == 11) for j in range(24)] for i in range(23)],
    ):
        a, b = [
            run("weights", dict(sym, input=samples, symmetric=flag))
            for flag in (False, True)
        ]
        assert a["decoded"] == b["decoded"]
    print("Y244–246 full and triangular weights passed")


def linear():
    for key in ("bounded", "three", "boundary", "early", "infeasible"):
        r = run("linear", data("linear", key))
        ref = r["reference"]
        assert ref["feasible"] == (key != "infeasible")
        assert ref["within_epsilon"] == (key not in {"early", "infeasible"})
        assert r["status"] == (3 if key == "infeasible" else 1)
    print(
        "Y246–253 gradients, feasible incumbents, early stop and infeasibility passed"
    )


def schedule():
    d = data("schedule")
    rows = run("schedule", d)["decoded"]["operations"]
    assert rows[0][0] == 0 and rows[3][-2] < rows[0][-1] and len(rows) == 6
    assert run("schedule", d, True)["decoded"]["operations"][0][0] == 1
    d.update(shift=10, epsilon=1)
    d["batches"] = d["batches"][-1:]
    batch = d["batches"][0]
    batch["release"] = 9
    for length, start, end in [(2, 9, 10), (3, 10, 13), (11, 0, 10)]:
        batch["release"] = 9 if length < 10 else 0
        batch["route"] = [{"unit": length - 1, "machines": [0]}]
        assert run("schedule", d)["decoded"]["operations"] == [[0, 0, 0, start, end]]
    d["machines"][0]["available"] = 8
    batch["route"] = [{"unit": 2, "machines": [0, 2]}]
    assert run("schedule", d)["decoded"]["operations"][0][2] == 2
    batch["route"][0]["machines"] = [2]
    assert run("schedule", d)["status"] == 2
    batch["route"][0]["machines"] = [0]
    d["batches"] = [dict(batch, allowance=5), batch]
    assert run("schedule", d)["decoded"]["operations"][0][0] == 1
    print("Y253–267 shop, priorities, overlap, reserve, rounding and exhaustion passed")


def square():
    for key in ("triangles", "rectangles", "rotated", "mirror", "impossible"):
        d = data("square", key)
        r = run("square", d)
        assert r["decoded"]["solved"] == (key != "impossible")
        if key == "mirror":
            assert r["reference"]["mask"] == 1 and r["reference"]["rollbacks"] > 0
            assert not run("square", dict(d, mirror=False))["decoded"]["solved"]
    d = data("square")
    assert run("square", dict(d, side=4.01, epsilon=0.1))["status"] == 1
    assert run("square", dict(d, side=4.01, epsilon=0.05))["status"] == 2
    assert run("square", d)["reference"]["rollbacks"] == 2
    if "--extended" in sys.argv:
        for size in range(1, 10):
            tri = [[0, 0], [0, size], [size, 0]]
            assert run("square", dict(d, side=size, pieces=[tri, tri]))["status"] == 1
    print(
        "Y267–281 rotations, contour rollback, reflection, tolerance and exhaustion passed"
    )


if __name__ == "__main__":
    overlays()
    if "--overlays" not in sys.argv:
        weights()
        linear()
        schedule()
        square()
