"""Make a single-call Smolnikov drum image or punched tape from octal inputs."""

import argparse
from pathlib import Path

import pfk
import smolnikov as sm
import ural

NAMES = (*pfk.ROUTINES, "to-decimal")


def job(name, argument, exponent=None, base=0o1200, cosine=False, magnetic=False):
    floating = name.endswith("-fp") or name == "ln"
    if name not in NAMES or not 0 <= argument < 2 * sm.UNIT:
        raise ValueError("invalid routine or argument")
    if floating != (exponent is not None) or floating and not 0 <= exponent <= 0o777777:
        raise ValueError("only floating routines require an 18-bit exponent")
    if cosine and name not in ("sincos", "sincos-fp"):
        raise ValueError("cosine requires a sine/cosine routine")
    if base < 0o100 or base % 2:
        raise ValueError("use an even base of at least 0100")
    zones = {}
    mem = {}
    code = []
    entry = base
    if name == "to-decimal":
        entry = 0o3732
    elif magnetic:
        zones = pfk.sources(name)
        _, loader = pfk.job(name, base, zones)
        # Keep both read groups and the call to ПФК. Resume at k+5.
        code.extend(loader[i] for i in range(0o20, 0o33))
    else:
        mem.update(sm.relocate(pfk.listing(name), pfk.ROUTINES[name][1], base))
    if name.startswith("to-decimal"):
        # M268. The fixed zone replaces ПФК after formation.
        if magnetic:
            zones[0o177] = pfk.listing("to-decimal")
            code.extend([0o317710, 0o020177, 0o007772])
        else:
            mem.update(enumerate(pfk.listing("to-decimal"), 0o3710))
    if cosine:
        if floating:
            code.extend([0o200000, 0o160000 + base + 0o21])
        else:
            entry += 1
    # M295 skips the power loop at r=0 but reads its scratch result.
    if name == "from-decimal-fp" and not exponent & 0o377777:
        mem.update({0o64: 0o377777, 0o65: 0o777777})
        code.extend([0o024064, 0o167730])
    mem.update({0o60: argument >> 18, 0o61: argument & 0o777777})
    ret = 0o20 + len(code) + (6 if floating else 4)
    code.extend([0o200000 + ret, 0o163771, 0o024060])
    if floating:
        mem[0o62] = exponent
        code.extend([0o167774, 0o020062])
    code.append(0o220000 + entry)
    if not name.startswith("to-decimal"):
        code.append(0o320000)
        if floating:
            code.extend([0o027774, 0o320000])
    code.append(0o370000)
    mem.update(enumerate(code, 0o20))
    return 0o20, mem, zones


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("name", choices=NAMES)
    p.add_argument("argument", help="36-bit word, octal")
    p.add_argument("--exponent", help="18-bit order, octal")
    p.add_argument("--base", default="1200")
    p.add_argument("--cosine", action="store_true")
    p.add_argument(
        "--magnetic",
        action="store_true",
        help="write a .upt bootstrap and sibling .umt zones",
    )
    p.add_argument("-o", type=Path, required=True)
    a = p.parse_args()
    try:
        pc, mem, zones = job(
            a.name,
            ural.number(a.argument, 2 * sm.UNIT - 1),
            None if a.exponent is None else ural.number(a.exponent, 0o777777),
            ural.number(a.base, 0o3777),
            a.cosine,
            a.magnetic,
        )
        if a.o.suffix not in (".mem", ".upt") or a.magnetic and a.o.suffix != ".upt":
            p.error("use .mem for drum or .upt for tape (required for --magnetic)")
        if zones:
            a.o.with_suffix(".umt").write_text(pfk.media(zones))
        a.o.write_text((ural.tape if a.o.suffix == ".upt" else ural.image)(pc, mem))
    except (ValueError, OSError) as exc:
        p.error(str(exc))
