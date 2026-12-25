"""Summarize a ПФК job's CPU trace. Addresses and words are octal."""

import argparse
from pathlib import Path

PHASES = {
    0o3660: "check ПФК",
    0o3670: "compare ПФК",
    0o3672: "return from self-check",
    0o3700: "read group parameters",
    0o3732: "compare routine",
    0o3751: "load mask",
    0o3771: "relocate",
    0o3774: "return from ПФК",
    0o36: "call log32",
    0o37: "print result",
}


def events(lines):
    for line in lines:
        t, name, *values = line.split()
        a, b = map(lambda x: int(x, 8), values[:2])
        if name == "state" and a == 0o3756 and int(values[4], 8) == 1 << 35:
            yield (
                int(t),
                "mask -0 omega=" + str(int(values[5], 8) & 1),
                a,
                int(values[9], 8),
            )
        elif name == "execute" and a in PHASES:
            yield int(t), PHASES[a], a, b
        elif name in ("magnetic-seek", "halt", "result"):
            yield int(t), name, a, b


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trace", type=Path)
    with p.parse_args().trace.open() as stream:
        for t, phase, a, b in events(stream):
            print(f"{t:6}  {phase:24} {a:04o} {b:06o}")
