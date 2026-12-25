"""Recognize local DjVu scans with Tesseract and DjVuLibre."""
import csv
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean
from subprocess import check_output, run
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "ocr"
os.environ["OMP_THREAD_LIMIT"] = "1"


# One-based scan numbers. These figures and tables were printed sideways.
CLOCKWISE = {
    "zhdanyuk_ural_pult": {14},
    "tu2": {
        4, 7, 14, 25, 27, 28, 29, 34, 36, 37, 39, 40, 45, 50, 51, 53,
        56, 57, 59, 61, 62, 66, 67, 71, 74, 75, 76, 77, 78, 81, 84, 86,
        88, 94, 101, 103, 104, 107, 109, 111, 124, 132, 137, 144, 146,
        148, 150, 153, 156, 161, 169, 184, 187, 189, 221, 224,
    },
}


def recognize(job):
    source, number = job
    folder = OUT / "pages" / source.stem
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{number:04d}"
    if all((folder / (name + ext)).exists() for ext in (".pdf", ".tsv", ".txt")):
        return
    with TemporaryDirectory(dir=folder) as tmp:
        image = Path(tmp) / "scan.pgm"
        # The last section has three times as many pixels per linear unit.
        scale = 3 if source.stem == "tu2" and number >= 166 else 1
        run(["ddjvu", "-format=pgm", f"-subsample={scale}", f"-page={number}",
             source, image], check=True)
        if number in CLOCKWISE.get(source.stem, set()):
            from PIL import Image
            with Image.open(image) as scan:
                image = Path(tmp) / "upright.pgm"
                scan.transpose(Image.Transpose.ROTATE_270).save(image)
        run(["tesseract", image, Path(tmp) / name, "-l", "rus", "--dpi", "300",
             "txt", "tsv", "pdf"], check=True)
        for ext in (".pdf", ".tsv", ".txt"):
            result = Path(tmp) / (name + ext)
            result.replace(folder / result.name)


def assemble(source, count):
    folder = OUT / "pages" / source.stem
    pages = [folder / f"{n:04d}" for n in range(1, count + 1)]
    pdf = OUT / (source.stem + ".pdf")
    with TemporaryDirectory(dir=OUT) as tmp:
        merged = Path(tmp) / pdf.name
        run(["pdfunite", *(p.with_suffix(".pdf") for p in pages), merged], check=True)
        extracted = check_output(["pdftotext", merged, "-"]).decode().split("\f")
        if len(extracted) != count + 1 or extracted[-1].strip():
            raise ValueError(f"Unexpected page count for {pdf}")
        merged.replace(pdf)

    with pdf.with_suffix(".txt").open("w", encoding="utf-8") as book, \
            pdf.with_suffix(".csv").open("w", newline="", encoding="utf-8") as report:
        writer = csv.writer(report)
        writer.writerow(["scan_page", "words", "mean_confidence", "review"])
        for n, page in enumerate(pages, 1):
            text = page.with_suffix(".txt").read_text(encoding="utf-8").strip()
            if any(c.isalpha() for c in text) and not extracted[n - 1].strip():
                raise ValueError(f"Missing PDF text on {page}")
            if n > 1:
                book.write("\f")
            book.write(text + "\n")
            with page.with_suffix(".tsv").open(encoding="utf-8") as tsv:
                rows = csv.DictReader(tsv, delimiter="\t", quoting=csv.QUOTE_NONE)
                scores = [float(r["conf"]) for r in rows
                          if r["level"] == "5" and (r["text"] or "").strip()]
            flags = []
            if len(scores) < 20:
                flags.append("sparse")
            if scores and mean(scores) < 70:
                flags.append("low confidence")
            writer.writerow([n, len(scores), round(mean(scores), 1) if scores else "",
                             ", ".join(flags)])


def main():
    run(["sha256sum", "-c", "SHA256SUMS"], cwd=ROOT, check=True)
    if not os.environ.get("TESSDATA_PREFIX") and (OUT / "tessdata").is_dir():
        os.environ["TESSDATA_PREFIX"] = str(OUT / "tessdata")
    with ThreadPoolExecutor(max_workers=min(10, os.cpu_count() or 1)) as pool:
        sources = [ROOT / line.split(maxsplit=1)[1]
                   for line in (ROOT / "SHA256SUMS").read_text().splitlines()]
        for source in sorted(sources, key=lambda f: f.stat().st_size):
            count = int(check_output(["djvused", source, "-e", "n"]))
            print(source.name, count, flush=True)
            list(pool.map(recognize, ((source, n) for n in range(1, count + 1))))
            assemble(source, count)


if __name__ == "__main__":
    main()
