"""Run unmodified ПФК, including its own stop and retry paths."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import pfk
import pfk_trace
import smolnikov as sm
import ural


def run(name, base, zones, direct=False, retry=None, signed=False):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        image = folder / ("caller.mem" if direct else "caller.upt")
        trace, dump = folder / "trace", folder / "end.mem"
        image.write_text(
            (ural.image if direct else ural.tape)(*pfk.job(name, base, zones, direct))
        )
        cmd = [
            sys.argv[1],
            image,
            "--max-tacts",
            "3000",
            "--trace",
            trace,
            "--dump-drum",
            dump,
        ]
        if signed and name == "asin2":
            cmd.append("--shift-signed-zero")
        if not direct:
            for flag, content in [("--magnetic", zones), ("--retry-magnetic", retry)]:
                if content:
                    path = folder / flag
                    path.write_text(pfk.media(content))
                    cmd.extend([flag, path])
        state = json.loads(subprocess.check_output(cmd, timeout=10))
        assert state["reason"] == "halt" and not state["phi"], state
        lines = trace.read_text().splitlines()
        events = list(pfk_trace.events(lines))
        if name == "asin2" and state["pc"] == "0034":
            # M256: after SHIFT at 3755, minus zero takes 3756 to 3745.
            states = [
                tuple(int(x, 8) for x in line.split()[2:])
                for line in lines
                if " state " in line
            ]
            transition = [
                (s[3], s[5] & 1, s[9], n[0])
                for s, n in zip(states, states[1:])
                if s[0] == 0o3756 and s[4] == 1 << 35
            ]
            assert transition == [((1 << 37) - 1, 1, 0o7761, 0o3745)], transition
        return state, ural.parse(dump.read_text())[1], events


def verify(name, base, zones, result):
    state, out, events = result
    zone, length = pfk.ROUTINES[name]
    h = zones[zone]
    expected = sm.relocate(h, length, base)
    assert all(out[a] == v for a, v in expected.items()), (name, base)
    assert all(out[base + i] == v for i, v in enumerate(h[length:], length))
    assert [v & 0o3777 for _, p, a, v in events if p == "relocate"] == [
        a for a, v in expected.items() if v != h[a - base]
    ]
    assert [v for _, p, a, v in events if p == "load mask"] == [
        0o024000 + base + i for i in range(len(h) - 6, length - 1, -2)
    ]
    assert [v for _, p, a, v in events if p.startswith("return")] == [
        0o220025,
        0o220033,
    ]
    assert out[0o3660] == 0o544160 and out[0o3661] == 0o134033 and out[0o3677] == 0o23
    for a, v in enumerate(zones[0o11], pfk.PFK):
        if name == "log32" and 0o3710 <= a <= 0o3717:
            continue
        if a not in (0o3660, 0o3661, 0o3677, 0o3751, 0o3771):
            assert out[a] == v
    assert state["printer"] == (["405427103002"] if name == "log32" else [])
    assert state["pc"] == ("0041" if name == "log32" else "0034")


def failures(name, zones):
    zone, length = pfk.ROUTINES[name]
    for key, index in [
        (0o11, 0o70),
        (0o11, -1),
        (zone, 0),
        (zone, length - 1),
        (zone, length),
        (zone, -3),
        (zone, -1),
    ]:
        bad = {k: h.copy() for k, h in zones.items()}
        bad[key][index] ^= 1
        state, out, events = run(name, 0o1200, bad)
        assert state["R"] == f"02{key:04o}000000" and state["pc"] == (
            "3675" if key == 0o11 else "3737"
        ), (name, index, state)
        assert not any(p == "relocate" for _, p, a, v in events)
        if key != 0o11:
            assert all(out[a] == v for a, v in enumerate(bad[key], 0o1200))
        result = run(name, 0o1200, bad, retry=zones)
        assert [a for _, p, a, v in result[2] if p == "magnetic-seek"] == (
            [0o11, 0o11, zone] if key == 0o11 else [0o11, zone, zone]
        )
        verify(name, 0o1200, zones, result)


lines = []
start, m, labels = ural.assemble((sm.LIB / "pfk.asm").read_text(), lines)
assert start == pfk.PFK and labels["form"] == 0o3700
assert m == dict(enumerate(pfk.sources("log32")[0o11], start))
assert "\n".join(lines) + "\n" == (sm.LIB / "pfk.lst").read_text()
for name, (zone, length) in pfk.ROUTINES.items():
    zones = pfk.sources(name)
    for base in (0o100, 0o1200, pfk.PFK - len(zones[zone])):
        direct = run(name, base, zones, True)
        tape = run(name, base, zones)
        for result in (direct, tape):
            verify(name, base, zones, result)
        assert [e[1:] for e in direct[2]] == [
            e[1:] for e in tape[2] if e[1] != "magnetic-seek"
        ]
    failures(name, zones)
    print(name, "ПФК relocation and media retry passed")
# The compatibility flag now agrees with the unmodified CPU.
zones = pfk.sources("asin2")
assert run("asin2", 0o1200, zones) == run("asin2", 0o1200, zones, signed=True)
