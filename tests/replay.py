"""Shared direct and bootstrapped historical fixture runner."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ural


def execute(entry, mem, mutable=()):
    with tempfile.TemporaryDirectory() as tmp:
        for ext, write in [("mem", ural.image), ("upt", ural.tape)]:
            path = Path(tmp) / ("job." + ext)
            dump = Path(tmp) / "final"
            path.write_text(write(entry, mem))
            state = json.loads(
                subprocess.check_output(
                    [sys.argv[1], path, "--dump-drum", dump, "--max-tacts", "60000"],
                    timeout=15,
                )
            )
            assert state["reason"] == "halt" and not state["phi"], state
            out = ural.parse(dump.read_text())[1]
            assert all(
                out[a] == v for a, v in mem.items() if a < 0o100 and a not in mutable
            )
            yield ext, state, out
