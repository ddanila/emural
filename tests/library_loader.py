"""M261–263. Record both libraries and replay the printed and reconstructed decks."""

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path("tools").resolve()))
import library_tape
import pfk
import smolnikov as sm
import ural


def run(source, *args):
    cmd = [
        sys.argv[1],
        d / source,
        "--trace",
        d / "trace",
        "--dump-drum",
        d / "end.mem",
        *args,
    ]
    state = json.loads(subprocess.check_output(cmd, timeout=15))
    assert state["reason"] == "halt" and not state["phi"], state
    events = [line.split() for line in (d / "trace").read_text().splitlines()]
    return state, ural.parse((d / "end.mem").read_text())[1], events


def word(mem, a):
    return mem[a] << 18 | mem[a + 1]


with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    library_tape.build(d)
    for artifact in d.iterdir():
        if not artifact.name.startswith("record-"):
            assert (
                artifact.read_bytes() == (sm.LIB / "media" / artifact.name).read_bytes()
            ), artifact.name
    for variant in ["printed", "runnable"]:
        manifest = json.loads((d / f"{variant}.json").read_text())
        assert len(manifest) == 21
        assert {int(r["zone"], 8) for r in manifest} == {
            0o11,
            *range(0o66, 0o100),
            *range(0o166, 0o200),
        }
        assert {r["name"] for r in manifest if r["checksum"] != r["computed"]} == (
            set(pfk.CORRECTIONS) if variant == "printed" else set()
        )
        output = d / f"{variant}-cpu.umt"
        for ext in ["upt", "mem"]:
            _, _, events = run(
                f"record-{variant}.{ext}", "--magnetic-write", "--dump-magnetic", output
            )
            assert sum(e[1] == "magnetic-commit" for e in events) == 21
            assert output.read_bytes() == (d / f"{variant}.umt").read_bytes()
    args = ["--magnetic", output, "--resume-at", "0005"]
    # M262 ends at 0072 and M263 runs the converter over live ПФК.
    literal, mem, _ = run("literal.upt", *args)
    assert mem[0o73] == 0 and literal["pc"] == "3714" and mem[0o3710] != 0o017777
    state, mem, events = run("loader.upt", *args, "--resume-at", "3720")
    assert [int(e[2], 8) for e in events if e[1] == "magnetic-seek"] == [
        0o11,
        0o176,
        0o11,
        0o173,
        0o170,
        0o177,
    ]
    assert [e[2:] for e in events if e[1] == "halt"] == [
        ["5", "0"],
        ["3720", "0"],
        ["3731", "523767333650"],
    ]
    assert state["pc"] == "3732"
    assert sm.checksum([word(mem, a) for a in range(0, 0o3776, 2)]) == int(
        state["R"], 8
    )
    for i in range(96):
        expected = ((16 + 48 * i) % 127 or 127) << 28
        assert abs(word(mem, 0o1500 + 2 * i) - expected) <= 2, i
    for name, base in [("sincos", 0o1320), ("exp4", 0o1364), ("from-decimal", 0o2000)]:
        body = sm.relocate(pfk.listing(name), pfk.ROUTINES[name][1], base)
        assert all(mem[a] == w for a, w in body.items()), name
    bad, _, _ = run(
        "loader.upt",
        "--magnetic",
        d / "printed-cpu.umt",
        "--resume-at",
        "5",
        "--resume-at",
        "3720",
    )
    assert bad["pc"] == "3723" and bad["R"] == "400000000000"
    demo, mem, _ = run("demo.upt", *args)
    assert demo["pc"] == "0123" and len(demo["printer"]) == 2
    for a, result, expected in zip(
        [0o1120, 0o1122], demo["printer"], [math.sin(math.pi / 4), math.exp(0.5) / 4]
    ):
        assert abs(word(mem, a) / sm.UNIT - expected) < 2e-8
        digits = f"{int(result, 8) * 2:09x}"
        assert digits.isdecimal() and abs(int(digits) / 1e9 - expected) < 2e-8
    print(
        "Both 21-zone tapes, M262–263, 96 conversions, checksum",
        state["R"],
        "and decimal results",
        demo["printer"],
        "passed",
    )
