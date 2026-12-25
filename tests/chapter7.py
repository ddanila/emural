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


def run(name, d):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        report = build(name, d, path, runner)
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


if __name__ == "__main__":
    overlays()
    if "--overlays" not in sys.argv:
        weights()
        linear()
