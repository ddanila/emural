"""Build and verify a Chapter VII application on the production CPU."""

import argparse
import json
import shutil
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

import era_float as fp
import era_job
import era_oracle
import ural
from era_data import DEFAULT, ROOT, prepare, require


def execute(runner, folder, program, overlay=False):
    dump = folder / (program + ".final")
    cmd = [
        runner,
        folder / program,
        "--dump-drum",
        dump,
        "--max-tacts",
        "60000000" if overlay else "10000000",
        "--stop-phi",
    ]
    if overlay or program == "reload.upt":
        cmd += ["--magnetic", folder / "native.umt"]
    p = subprocess.run(cmd, check=False, capture_output=True, text=True, timeout=30)
    require(p.stdout, p.stderr)
    state = json.loads(p.stdout)
    require(
        not p.returncode and state["reason"] == "halt" and not state["phi"],
        f"{program}: {state['reason']} at {state['pc']}",
    )
    return state, ural.parse(dump.read_text())[1]


def verify(name, d, literal, layout, mem, printer):
    def read(key):
        return layout.read(mem, key)

    details = {}
    if name == "sigma":
        raw = read("results")
        expected = list(era_oracle.sigma(d, literal))
        errors = []
        for i, (word, value) in enumerate(zip(raw, expected, strict=True)):
            err = abs(fp.unpack(word) - value)
            require(
                err <= abs(value) * Fraction(1, 1 << 21),
                f"sigma result {i} disagrees with exact sum",
            )
            errors.append(err)
        require(raw == printer, "table and printer differ")
        return {"results": raw}, {
            "exact": list(map(str, expected)),
            "max_absolute_error": str(max(errors)),
            "exact_packed_matches": sum(
                fp.pack(v) == w for v, w in zip(expected, raw, strict=True)
            ),
        }
    if name == "lookup":
        want = era_oracle.lookup(d)
        printed = [
            want[key][0]
            for key in ("valid", "simple", "binary", "hit", "first", "count")
        ]
    else:
        want, history, exact, residual = era_oracle.production(d, literal)
        printed = [v for row in history for v in row]
        details = {
            "exact": list(map(str, exact)),
            "residual": list(map(str, residual)),
            "passes": history,
        }
    got = {k: read(k) for k in want}
    require(got == want, f"{name}: got {got}, expected {want}")
    require(printer == [v << 18 for v in printed], f"{name}: printer sequence mismatch")
    return got, details


def build(name, d, folder, runner, literal=False):
    # Publish a coherent set of inputs, media and report only after verification.
    with tempfile.TemporaryDirectory() as tmp:
        report = _check_job(name, d, Path(tmp), runner, literal)
        shutil.copytree(tmp, folder, dirs_exist_ok=True)
        return report


def _check_job(name, d, folder, runner, literal):
    if name in ("weights", "linear", "schedule", "square"):
        import era_overlay

        return era_overlay.build(name, d, folder, runner, literal)
    layout, src = prepare(name, d, literal)
    source = folder / "application.era"
    source.write_text(src)
    data = folder / "initial.asm"
    words = []
    prev = -2
    for a, v in sorted(layout.initial.items()):
        if a != prev + 1:
            words.append(f".org {a:04o}")
        words.append(f".half {v:06o}")
        prev = a
    data.write_text("\n".join(words) + "\n")
    (folder / "dataset.json").write_text(json.dumps(d, indent=2) + "\n")
    era_job.build(source, folder, runner, data)
    symbols = json.loads((folder / "symbols.json").read_text())
    allocation = symbols["allocation"]
    listing = []
    lines = src.splitlines()
    runs = {}
    reference = None
    for program in ("program.mem", "program.upt", "reload.upt"):
        state, mem = execute(runner, folder, program)
        runs[program] = {k: state[k] for k in ("pc", "tacts", "instructions")}
        current = ([mem[a] for a in layout.initial], state["printer"], state["pc"])
        if reference is None:
            reference = current
        require(current == reference, f"{program} execution differs from drum image")
    printer = state["printer"]

    _, image = ural.parse((folder / "program.mem").read_text())
    for pc, z, i in allocation["mapping"]:
        line = symbols["source"]["lines"][z][i]
        listing.append(f"{pc:04o} {image[pc]:06o}  {line:3} {lines[line - 1]}")
    (folder / "application.lst").write_text("\n".join(listing) + "\n")
    code = len(listing)
    require(int(state["pc"], 8) == 0o2200 + code, "unexpected stop before final halt")
    raw, details = verify(name, d, literal, layout, mem, [int(x, 8) for x in printer])
    memory = {
        "arrays": layout.arrays,
        "data_halves": len(layout.initial),
        "instructions": code,
        "program": f"2200-{0o2200 + code - 1:04o}",
        "reload": "-".join(f"{v:04o}" for v in allocation["reload"]),
        "switchboard": "3765-3776",
        "forward_labels": len(allocation["forward"]),
        "loop_counters": "3755-3763",
        "temporaries": "1600-1647",
        "comparison": "3750-3753",
        "interpreter": ["0500-1043", "1370-1373", "1410-1475", "3445", "3734"]
        if allocation["floating"]
        else [],
    }
    report = {
        "application": name,
        "variant": "literal"
        if literal
        else "corrected"
        if name != "lookup"
        else "standard",
        "memory": memory,
        "runs": runs,
        "printer": printer,
        "raw": {
            k: [f"{w:012o}" if name == "sigma" else f"{w:06o}" for w in vals]
            for k, vals in raw.items()
        },
        "decoded": [str(fp.unpack(w)) for w in raw["results"]]
        if name == "sigma"
        else raw,
        "reference": details,
    }
    (folder / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("name", choices=DEFAULT)
    p.add_argument("--data", type=Path)
    p.add_argument("--verify", default="build/ural-run", metavar="URAL_RUN")
    p.add_argument("--literal", action="store_true")
    p.add_argument("-o", type=Path, required=True)
    args = p.parse_args()
    try:
        path = args.data or ROOT / args.name / (DEFAULT[args.name] + ".json")
        result = build(
            args.name, json.loads(path.read_text()), args.o, args.verify, args.literal
        )
        print(args.o / "report.json", result["runs"])
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        ArithmeticError,
        subprocess.SubprocessError,
    ) as exc:
        p.error(str(exc))
