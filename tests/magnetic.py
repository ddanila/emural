"""CLI recording, bounded writes and persistence using the production CPU."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path("tools").resolve()))
import ural


def run(code, mem, *args, rc=0):
    mem.update(enumerate(code + [0o370000], 0o20))
    program = d / "test.mem"
    program.write_text(ural.image(0o20, mem))
    p = subprocess.run(
        [
            sys.argv[1],
            program,
            "--trace",
            d / "trace",
            "--dump-drum",
            d / "drum",
            *args,
        ],
        capture_output=True,
        check=False,
        timeout=10,
    )
    assert p.returncode == rc, (p.returncode, p.stdout, p.stderr)
    if rc != 1:
        return json.loads(p.stdout)


with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    old, new = d / "old.umt", d / "new.umt"
    original = "zone 0000\n123456\nzone 0177\n765432765431\n765430\n"
    old.write_text(original)
    mount = ["--magnetic", old]
    save = ["--magnetic-write", "--dump-magnetic", new]
    mem = {0o3777: 0o321000, 0: 0o123456, 1: 0o777777, 0o3776: 0o012345}
    short = [0o313777, 0o031177, 0o000001]
    full = [0o317776, 0o030177, 0o004000]
    check = run(
        short + full + [0o310100, 0o021177, 0o000102, 0o314104, 0o020177, 0o004106],
        mem.copy(),
        *mount,
        *save,
    )
    assert check["reason"] == "halt" and not check["phi"]
    _, out = ural.parse((d / "drum").read_text())
    assert [out[i] for i in range(0o100, 0o110)] == [
        0o321000,
        0o123456,
        0o777777,
        0,
        0o012345,
        0o321000,
        0o123456,
        0o777777,
    ]
    trace = (d / "trace").read_text()
    assert trace.count(" magnetic-commit ") == 2 and trace.count(" magnetic-data ") == 5
    assert (
        new.read_text()
        == "zone 0000\n123456\nzone 0177\n012345321000\n123456777777\nzone 1177\n321000123456\n777777\n"
    )
    run([0o310100, 0o021177, 0o000102], {}, "--magnetic", new)
    assert ural.parse((d / "drum").read_text())[1][0o102] == 0o777777
    # Shorter replacement drops the previous tail. Interrupt a second replacement.
    run([0o310000, 0o030177, 0], mem.copy(), *mount, *save)
    assert new.read_text() == "zone 0000\n123456\nzone 0177\n123456\n"
    run(full, mem.copy(), *mount, *save, "--max-tacts", "4", rc=2)
    assert new.read_text() == original
    for code, error in [
        (full, 7),
        ([0o310000, 0o030200, 0], 3),
        ([0o314000, 0o030010, 1], 5),
        ([0o314000, 0o030010, 0o010000], 3),
        ([0o310000, 0o030010, 0o3772], 8),
    ]:
        flags = [] if error == 7 else save
        state = run(code, {}, *mount, *flags, rc=3)
        assert state["reason"] == "tape" and state["tapeError"] == error, state
        assert " magnetic-error " in (d / "trace").read_text()
    state = run([0o310000, 0o030010, 0o3771], {}, *save)
    assert (
        state["reason"] == "halt"
        and len(new.read_text().splitlines()) == 1 + 0o3772 // 2
    )
    run(short, {}, *mount, "--magnetic-write", rc=1)
    run(short, {}, *mount, *save[:-1], old, rc=1)
    link = d / "alias"
    link.symlink_to(old)
    run(short, {}, *mount, *save[:-1], link, rc=1)
    run(short, {}, *save[:-1], d, rc=1)
    assert old.read_text() == original
print(
    "Magnetic heads, wrap, write limits, protection, interrupted replacement and persistence passed"
)
