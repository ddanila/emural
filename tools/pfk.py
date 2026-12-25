"""Generate Smolnikov's ПФК job with direct or magnetic loading."""

import argparse
from pathlib import Path
import smolnikov as sm
import ural

ROUTINES = {
    "log32": (0o171, 0o54),
    "tan": (0o172, 0o40),
    "ln": (0o71, 0o60),
    "asin2": (0o166, 0o122),
}
PFK = 0o3660


def sources(name):
    pfk = sm.parse((sm.LIB / "pfk.oct").read_text(), PFK)
    body = sm.parse((sm.LIB / (name + ".oct")).read_text())
    if len(pfk) != 0o120 or sm.checksum(sm.words(pfk[0o20:-2])) != sm.words(pfk)[-1]:
        raise ValueError("invalid ПФК")
    if sm.checksum(sm.words(body[:-2])) != sm.words(body)[-1]:
        raise ValueError("invalid routine")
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
        if args.name == "asin2":
            print("Use ural-run --shift-signed-zero for the M256 mask transition.")
        zones = sources(args.name)
        params = args.name, ural.number(args.base, 0o3777), zones
        args.o.with_suffix(".mem").write_text(ural.image(*job(*params, direct=True)))
        args.o.with_suffix(".upt").write_text(ural.tape(*job(*params)))
        args.o.with_suffix(".umt").write_text(media(zones))
    except (ValueError, OSError) as exc:
        p.error(str(exc))
