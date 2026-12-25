"""Export only the PP-OCRv5 detections, in scan order."""

import csv
import json
from statistics import mean

import cv2
import pymupdf as pdf

from recognize import OUT, books, page_image

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def add_page(doc, gray, grouped, font, dpi=300):
    scale = 72 / dpi
    h, w = gray.shape
    page = doc.new_page(width=w * scale, height=h * scale)
    page.insert_image(page.rect, stream=cv2.imencode(".png", gray)[1].tobytes())
    page.insert_font(fontname="DejaVu", fontfile=FONT)
    shape = page.new_shape()
    for row in grouped:
        for x, y, right, bottom, text, _ in row:
            size = max(1, (bottom - y) * scale * 0.80)
            point = pdf.Point(x * scale, bottom * scale - 0.18 * size)
            length = font.text_length(text, fontsize=size)
            stretch = (right - x) * scale / max(length, 0.01)
            shape.insert_text(
                point,
                text,
                fontsize=size,
                fontname="DejaVu",
                render_mode=3,
                morph=(point, pdf.Matrix(stretch, 1)),
            )
    shape.commit()


def export(source, count):
    directory = OUT / "pages" / source.stem
    font = pdf.Font(fontfile=FONT)
    pages, report = [], []
    target = OUT / (source.stem + ".pdf")
    tmp = target.with_suffix(".tmp.pdf")
    with pdf.open() as doc:
        for n in range(1, count + 1):
            data = json.loads((directory / f"{n:04d}.json").read_text(encoding="utf-8"))
            gray = page_image(source, n)
            if list(gray.shape) != data["shape"]:
                raise ValueError(f"Image changed on {source} page {n}")
            grouped = json.loads(
                (directory / f"{n:04d}.rows").read_text(encoding="utf-8")
            )
            text = "\n".join(" ".join(b[4] for b in row) for row in grouped)
            scores = [b[5] for row in grouped for b in row]
            flags = []
            if len(text) < 100:
                flags.append("sparse")
            if scores and mean(scores) < 0.8:
                flags.append("low confidence")
            report.append(
                [
                    n,
                    len(text),
                    round(mean(scores), 4) if scores else "",
                    sum(s < 0.8 for s in scores),
                    ", ".join(flags),
                ]
            )
            pages.append(text + "\n")
            add_page(doc, gray, grouped, font, 180 if source.suffix == ".pdf" else 300)
        doc.save(tmp, deflate=True, garbage=3)
    with pdf.open(tmp) as doc:
        if len(doc) != count:
            raise ValueError("Page count mismatch")
        for i, page in enumerate(doc):
            if pages[i].strip() and not page.get_text().strip():
                raise ValueError(f"Missing PDF text on {source} page {i + 1}")
    tmp.replace(target)
    target.with_suffix(".txt").write_text("\f".join(pages), encoding="utf-8")
    with target.with_suffix(".csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["scan_page", "characters", "mean_score", "regions_below_0.8", "review"]
        )
        writer.writerows(report)
    print(target.name, len(pages), "pages", flush=True)


if __name__ == "__main__":
    cv2.setNumThreads(1)
    for book, count in sorted(books(), key=lambda b: b[1]):
        export(book, count)
