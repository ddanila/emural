"""Offline PP-OCRv5 inference on original Ural scans."""

import itertools
import json
import os
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from subprocess import check_output, run

import cv2
import numpy as np
from rapidocr import EngineType, LangRec, ModelType, OCRVersion, RapidOCR

ROOT = Path(__file__).resolve().parent
# One-based scan numbers. These figures and tables were printed sideways.
# fmt: off
CLOCKWISE = {
    "zhdanyuk_ural_pult": {14},
    "tu2": {
        4, 7, 14, 25, 27, 28, 29, 34, 36, 37, 39, 40, 45, 50, 51, 53,
        56, 57, 59, 61, 62, 66, 67, 71, 74, 75, 76, 77, 78, 81, 84, 86,
        88, 94, 101, 103, 104, 107, 109, 111, 124, 132, 137, 144, 146,
        148, 150, 153, 156, 161, 169, 184, 187, 189, 221, 224,
    },
}
# fmt: on

OUT = ROOT / "ocr" / "ppocr"
MODELS = ROOT / "ocr" / "models"


def initialize():
    global engine
    cv2.setNumThreads(1)
    engine = RapidOCR(
        params={
            "Global.use_cls": False,
            "Global.text_score": 0.3,
            "Global.max_side_len": 3200,
            "EngineConfig.openvino.inference_num_threads": 1,
            "EngineConfig.openvino.enable_cpu_pinning": False,
            "Det.engine_type": EngineType.OPENVINO,
            "Rec.engine_type": EngineType.OPENVINO,
            "Rec.rec_batch_num": 1,
            "Det.ocr_version": OCRVersion.PPOCRV5,
            "Rec.ocr_version": OCRVersion.PPOCRV5,
            "Det.model_type": ModelType.MOBILE,
            "Rec.model_type": ModelType.MOBILE,
            "Det.model_path": str(MODELS / "ch_PP-OCRv5_det_mobile.onnx"),
            "Rec.model_path": str(MODELS / "eslav_PP-OCRv5_rec_mobile.onnx"),
            "Rec.lang_type": LangRec.ESLAV,
            "Det.limit_side_len": 1440,
            "Det.limit_type": "max",
        }
    )


def page_image(source, number):
    if source.suffix == ".pdf":
        import pymupdf

        with pymupdf.open(source) as book:
            page = book[number - 1]
            pix = page.get_pixmap(
                matrix=pymupdf.Matrix(2.5, 2.5), colorspace=pymupdf.csGRAY
            )
            return np.frombuffer(pix.samples, dtype=np.uint8).reshape(
                pix.height, pix.width
            )
    scale = 3 if source.stem == "tu2" and number >= 166 else 1
    data = check_output(
        ["ddjvu", "-format=pgm", f"-subsample={scale}", f"-page={number}", source, "-"]
    )
    gray = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_GRAYSCALE)
    if number in CLOCKWISE.get(source.stem, set()):
        gray = cv2.rotate(gray, cv2.ROTATE_90_CLOCKWISE)
    return gray


def rows(lines):
    """Join fragments at the same baseline without flattening table rows."""
    boxes = []
    for line in lines:
        x, y = zip(*line["box"])
        text = line["text"].strip()
        if text:
            boxes.append((min(x), min(y), max(x), max(y), text, line["score"]))
    row = []
    for box in sorted(boxes, key=lambda b: b[1] + b[3]):
        if row:
            _, top, _, bottom, *_ = row[0]
            if abs((box[1] + box[3]) - (top + bottom)) > 0.85 * min(
                bottom - top, box[3] - box[1]
            ):
                yield sorted(row)
                row = []
        row.append(box)
    if row:
        yield sorted(row)


def refine(gray, lines):
    """Retry split prose as one image, preserving separate table cells."""
    result = []
    for row in rows(lines):
        x = min(b[0] for b in row)
        y = min(b[1] for b in row)
        right = max(b[2] for b in row)
        bottom = max(b[3] for b in row)
        original = " ".join(b[4] for b in row)
        if (
            len(row) > 1
            and len(re.findall("[А-Яа-яЁё]", original)) >= 15
            and not re.search(r"\d{3}", original)
            and all(b[0] - a[2] < bottom - y for a, b in itertools.pairwise(row))
        ):
            crop = gray[max(y, 0) : bottom, max(x, 0) : right]
            res = engine(cv2.cvtColor(crop, cv2.COLOR_GRAY2BGR), use_det=False)
            if res.txts:
                text = " ".join(res.txts[0].split())
                score = float(res.scores[0])
                weighted = sum(len(b[4]) * b[5] for b in row) / sum(
                    len(b[4]) for b in row
                )
                if (
                    score > weighted
                    and 0.9 <= len(text) / len(original) <= 1.1
                    and score >= 0.85
                ):
                    row = [(x, y, right, bottom, text, round(score, 5))]
        result.append(row)
    return result


def recognize(job):
    source, number = job
    folder = OUT / "pages" / source.stem
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{number:04d}.json"
    gray = None
    if not path.exists():
        gray = page_image(source, number)
        result = engine(cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR), use_det=True)
        lines = []
        if result.txts:
            for box, text, score in zip(
                result.boxes, result.txts, result.scores, strict=True
            ):
                lines.append(
                    {
                        "box": box.round().astype(int).tolist(),
                        "text": text,
                        "score": round(float(score), 5),
                    }
                )
        tmp = path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps({"shape": gray.shape, "lines": lines}, ensure_ascii=False),
            encoding="utf-8",
        )
        tmp.replace(path)
    output = path.with_suffix(".rows")
    if not output.exists():
        if gray is None:
            gray = page_image(source, number)
        lines = json.loads(path.read_text(encoding="utf-8"))["lines"]
        grouped = refine(gray, lines)
        tmp = output.with_suffix(".rows.tmp")
        tmp.write_text(json.dumps(grouped, ensure_ascii=False), encoding="utf-8")
        tmp.replace(output)
    return path


def books():
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        source = ROOT / line.split(maxsplit=1)[1]
        yield source, int(check_output(["djvused", source, "-e", "n"]))


def main():
    run(["sha256sum", "-c", "SHA256SUMS"], cwd=ROOT, check=True)
    run(["sha256sum", "-c", ROOT / "MODEL_SHA256SUMS"], cwd=MODELS, check=True)
    jobs = [
        (s, i) for s, n in sorted(books(), key=lambda b: b[1]) for i in range(1, n + 1)
    ]
    with ProcessPoolExecutor(
        max_workers=min(6, os.cpu_count() or 1), initializer=initialize
    ) as pool:
        for path in pool.map(recognize, jobs):
            print(path.relative_to(OUT), flush=True)


if __name__ == "__main__":
    main()
