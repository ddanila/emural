"""Check the scan register without needing local images or OCR models."""

import csv
from pathlib import Path
import re
import sys
import hashlib

ROOT = Path(__file__).resolve().parent
SOURCES = {"T": ("tu2", 241), "Z": ("zhdanyuk_ural_pult", 24)}
STATES = {"unchecked", "partial", "verified", "unresolved"}


def check(local=False):
    manifest = {
        s.split()[1]: s.split()[0]
        for s in (ROOT / "SHA256SUMS").read_text().splitlines()
    }
    with (ROOT / "scans.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    expected = []
    for code, (stem, count) in SOURCES.items():
        name = stem + ".djvu"
        assert re.fullmatch(r"[a-f0-9]{64}", manifest[name])
        expected.extend((code, i) for i in range(1, count + 1))
        if local:
            with (ROOT / name).open("rb") as f:
                assert hashlib.file_digest(f, "sha256").hexdigest() == manifest[name], (
                    name
                )
            with (ROOT / "ocr" / "ppocr" / (stem + ".csv")).open() as f:
                scores = list(csv.DictReader(f))
            assert [(int(s["scan_page"]), s["review"]) for s in scores] == [
                (int(r["scan"]), r["queue"]) for r in rows if r["source"] == code
            ]
    assert [(r["source"], int(r["scan"])) for r in rows] == expected
    for r in rows:
        assert r["section"] and r["review"] in STATES and r["folio"], r
    print(
        len(rows),
        "indexed scans",
        {k: sum(r["review"] == k for r in rows) for k in sorted(STATES)},
    )


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O")
    check("--local" in sys.argv)
