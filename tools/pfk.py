"""Generate Smolnikov's ПФК job with direct or magnetic loading."""

import argparse
import csv
from pathlib import Path

import smolnikov as sm
import ural

with (sm.LIB / "catalogue.csv").open(encoding="utf-8") as f:
    ROUTINES = {
        row["id"]: (int(row["zone"], 8), (int(row["body_octal"], 8) + 1) & ~1)
        for row in csv.DictReader(f)
        if row["relocation"] == "PFK"
    }

# Relative halfword, printed value, editorial value. See library/reconstruction.md.
CORRECTIONS = {
    "to-decimal": [(0o62, 0o731023, 0o351027), (0o63, 0o240213, 0o160217)],
    "asin-fp": [(0o142, 0o75, 0o76), (0o143, 0o76, 0o75)],
    "tan-fp": [(0o7, 0o064055, 0o064056)],
}


def listing(name, printed=False):
    if name not in ROUTINES and name != "to-decimal":
        raise ValueError("unknown routine")
    origin = 0o3710 if name == "to-decimal" else 0
    h = sm.parse((sm.LIB / (name + ".oct")).read_text(), origin)
    if not printed:
        for i, old, new in CORRECTIONS.get(name, ()):
            if h[i] != old:
                raise ValueError(f"{name} source changed at {i:04o}")
            h[i] = new
        if sm.checksum(sm.words(h[:-2])) != sm.words(h)[-1]:
            raise ValueError(f"invalid {name} checksum")
    return h


PFK = 0o3660


def sources(name):
    pfk = sm.parse((sm.LIB / "pfk.oct").read_text(), PFK)
    body = listing(name)
    if len(pfk) != 0o120 or sm.checksum(sm.words(pfk[0o20:-2])) != sm.words(pfk)[-1]:
        raise ValueError("invalid ПФК")
    return {0o11: pfk, ROUTINES[name][0]: body}


def media(zones):
    return "".join(
        f"zone {z:04o}\n" + "".join(f"{w:012o}\n" for w in sm.words(h))
        for z, h in zones.items()
    )


def job(name, base, zones, direct=False):
    zone = ROUTINES[name][0]
    h = zones[zone]
    if base < 0o52 or base % 2 or base + len(h) > PFK:
        raise ValueError("invalid base or overlap")
    # k+3 must be in S on entry to each checker.
    caller = [
        0o317660,
        0o020011,
        0o007776,
        0o200023,
        0o223660,
        0o220031 if direct else 0o220026,
        0o314000 + base,
        0o020000 + zone,
        0o004000 + base + len(h) - 2,
        0o200031,
        0o223700,
    ]
    if name == "log32":
        caller.extend([0o200037, 0o163771, 0o024050, 0o220000 + base, 0o320000])
    caller.append(0o370000)
    m = dict(enumerate(caller, 0o20))
    m[0o50], m[0o51] = 0o200000, 0
    if direct:
        m.update(enumerate(zones[0o11], PFK))
        m.update(enumerate(h, base))
    return (0o23 if direct else 0o20), m


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("name", choices=ROUTINES)
    p.add_argument("--base", default="1200")
    p.add_argument("-o", type=Path, required=True, help="output stem")
    args = p.parse_args()
    try:
        zones = sources(args.name)
        params = args.name, ural.number(args.base, 0o3777), zones
        args.o.with_suffix(".mem").write_text(ural.image(*job(*params, direct=True)))
        args.o.with_suffix(".upt").write_text(ural.tape(*job(*params)))
        args.o.with_suffix(".umt").write_text(media(zones))
    except (ValueError, OSError) as exc:
        p.error(str(exc))
