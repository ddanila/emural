"""Generate a separate neural reading of the two historical PDF editions."""

from concurrent.futures import ProcessPoolExecutor
from subprocess import run
import os

from recognize import ROOT, MODELS, initialize, recognize, OUT
from books import EDITIONS

if __name__ == "__main__":
    run(["sha256sum", "-c", "reference/historical.sha256"], cwd=ROOT.parent, check=True)
    run(["sha256sum", "-c", ROOT / "MODEL_SHA256SUMS"], cwd=MODELS, check=True)
    jobs = [(path, n) for path, count in EDITIONS.values() for n in range(1, count + 1)]
    with ProcessPoolExecutor(
        max_workers=min(6, os.cpu_count() or 1), initializer=initialize
    ) as pool:
        for path in pool.map(recognize, jobs):
            print(path.relative_to(OUT), flush=True)
    from export_ocr import export

    for source, count in EDITIONS.values():
        # A long export can be resumed at the next book. Only reuse a
        # complete set newer than all recognized pages and the exporter.
        outputs = [OUT / (source.stem + suffix) for suffix in (".pdf", ".csv", ".txt")]
        inputs = [source, ROOT / "export_ocr.py", ROOT / "recognize.py"]
        inputs.extend((OUT / "pages" / source.stem).glob("*.rows"))
        latest = max(path.stat().st_mtime_ns for path in inputs)
        if all(path.is_file() and path.stat().st_mtime_ns > latest for path in outputs):
            print(source.stem, "export current")
        else:
            export(source, count)
