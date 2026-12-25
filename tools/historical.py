"""Assemble the historical regression programs for both loader paths."""

from pathlib import Path
import argparse
import ural

ROOT = Path(__file__).resolve().parents[1] / "examples" / "historical"


def programs():
    for path in sorted(ROOT.glob("*.asm")):
        entry, mem, _ = ural.assemble(path.read_text(encoding="utf-8"))
        yield path.stem, entry, mem


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    folder = p.parse_args().output
    folder.mkdir(parents=True, exist_ok=True)
    for name, start, mem in programs():
        (folder / (name + ".mem")).write_text(ural.image(start, mem))
        (folder / (name + ".upt")).write_text(ural.tape(start, mem))
