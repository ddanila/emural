"""Generate both Smolnikov libraries, recording jobs and M262–263 loader decks."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import pfk
import smolnikov as sm
import ural


def library(printed):
    zones = {}
    manifest = []
    mem = {}
    code = []
    cursor = 0o200
    with (sm.LIB / "catalogue.csv").open() as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        name = row["id"]
        if row["zone"] == "-":
            continue
        key = int(row["zone"], 8)
        if name == "pfk":
            h = sm.parse((sm.LIB / "pfk.oct").read_text(), pfk.PFK)
        else:
            h = pfk.listing(name, printed)
        zones[key] = h
        mem.update(enumerate(h, cursor))
        code.extend([0o314000 + cursor, 0o030000 + key, 0o004000 + cursor + len(h) - 2])
        cursor += len(h)
        words = sm.words(h)
        manifest.append(
            {
                "name": name,
                "zone": row["zone"],
                "scans": row["scans"],
                "halves": len(h),
                "checksum": f"{words[-1]:012o}",
                "computed": f"{sm.checksum(words[8:-1] if name == 'pfk' else words[:-1]):012o}",
                "sha256": hashlib.sha256(pfk.media({key: h}).encode()).hexdigest(),
                "corrections": []
                if printed
                else [
                    f"{i:04o} {old:06o} -> {new:06o}"
                    for i, old, new in pfk.CORRECTIONS.get(name, ())
                ],
            }
        )
    code.append(0o370000)
    assert 0o20 + len(code) <= 0o200 and cursor <= 0o4000 and len(zones) == 21
    mem.update(enumerate(code, 0o20))
    return dict(sorted(zones.items())), manifest, mem


def loader(mode):
    _, m, _ = ural.assemble((sm.LIB / "loader.asm").read_text())
    if mode != "literal":
        m[4] = 0o73
        m[0o55] = 0o221230
        m.update(ural.assemble((sm.LIB / "reload.asm").read_text())[1])
    if mode == "demo":
        m[0o73] = 0o220100
        m.update(ural.assemble((sm.LIB / "demo.asm").read_text())[1])
    lines = []

    def header(z):
        lines.append(f"# Zone {z}")
        lines.extend(
            f"8{2 if not i else 0}000{digit}00000"
            for i, digit in enumerate([2, 0, z, 0, 0])
        )

    for z, lo, hi in [
        (2, 2, 6),
        (3, 0o20, 0o73),
        (4, 0o100, 0o761),
        (5, 0o1230, 0o1310),
    ]:
        header(z)
        lines.extend(f"80{m.get(i, 0):06o}000" for i in range(lo, hi + 1))
        if z == 2:
            lines.extend(["80000000000"] * 20)
    header(6)
    # Editorial data for the missing 96 words. All exact multiples of 1/128.
    for i in range(96):
        numerator = (16 + 48 * i) % 127 or 127
        lines.append(f"80{numerator * 7812500:09d}")
    return "\n".join(lines) + "\n"


def build(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for variant in ["printed", "runnable"]:
        zones, manifest, mem = library(variant == "printed")
        (folder / f"{variant}.umt").write_text(pfk.media(zones))
        (folder / f"{variant}.json").write_text(json.dumps(manifest, indent=2) + "\n")
        (folder / f"record-{variant}.mem").write_text(ural.image(0o20, mem))
        (folder / f"record-{variant}.upt").write_text(ural.tape(0o20, mem))
    listing = []
    ural.assemble((sm.LIB / "loader.asm").read_text(), listing)
    (folder / "loader.lst").write_text("\n".join(listing) + "\n")
    for mode in ["literal", "loader", "demo"]:
        (folder / f"{mode}.upt").write_text(loader(mode))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    build(p.parse_args().folder)
