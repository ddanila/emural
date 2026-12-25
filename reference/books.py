"""Index the Kitov–Krinitsky and Yushchenko PDF editions."""

from pathlib import Path
import argparse
import csv
import hashlib
import json
import re
from subprocess import check_output

ROOT = Path(__file__).resolve().parent
BUILD = ROOT.parent / "build"
EDITIONS = {
    "KK": (BUILD / "kitov1959/kitov.pdf", 295),
    "Y": (BUILD / "yushchenko1963/y1963.pdf", 292),
}

DATA = ROOT / "books"
INDEX = DATA / "pages.csv"
OUT = BUILD / "books"
COLUMNS = "book pdf folio section review evidence embedded_chars neural_chars low_boxes flags".split()


def folio(book, page):
    if book == "KK":
        return page
    if page <= 3 or page == 292:
        return None
    return page - (1 if page <= 28 else 3)


def read_csv(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pages():
    sections = read_csv(DATA / "sections.csv")
    review = {}
    for row in read_csv(DATA / "review.csv"):
        key = row["book"], int(row["pdf"])
        assert (
            key not in review
            and row["state"] in {"partial", "unresolved"}
            and row["evidence"]
        )
        review[key] = row
    for book, (_, count) in EDITIONS.items():
        starts = [
            (int(r["folio"]), r["chapter"] + "." + r["section"])
            for r in sections
            if r["book"] == book
        ]
        assert len(starts) == {"KK": 60, "Y": 45}[book]
        assert [f for f, _ in starts] == sorted({f for f, _ in starts})
        assert len({key for _, key in starts}) == len(starts)
        for n in range(1, count + 1):
            f = folio(book, n)
            if f is None:
                section = "front.cover" if n <= 3 else "back.cover"
            else:
                section = next(s for start, s in reversed(starts) if start <= f)
            r = review.pop((book, n), {})
            yield [
                book,
                str(n),
                str(f or "-"),
                section,
                r.get("state", "indexed"),
                r.get("evidence", ""),
            ]
    assert not review


def normalize(s):
    s = re.sub(r"(?<=\w)[\xad-][ \t]*\n\s*(?=\w)", "", s)
    return " ".join(s.replace("\xad", "").casefold().replace("ё", "е").split())


def readings():
    hashes = {
        path: sha
        for sha, path in (
            line.split()
            for line in (ROOT / "historical.sha256").read_text().splitlines()
        )
    }
    for book, (pdf, count) in EDITIONS.items():
        if (
            hashlib.sha256(pdf.read_bytes()).hexdigest()
            != hashes[str(pdf.relative_to(ROOT.parent))]
        ):
            raise ValueError(f"{book} edition mismatch")
        text = (
            check_output(["pdftotext", "-enc", "UTF-8", "-layout", pdf, "-"])
            .decode()
            .split("\f")
        )
        if len(text) != count + 1 or text[-1]:
            raise ValueError(f"{book} pagination mismatch")
        for n, raw in enumerate(text[:-1], 1):
            path = ROOT / "ocr" / "ppocr" / "pages" / pdf.stem / f"{n:04d}.rows"
            rows = json.loads(path.read_text(encoding="utf-8"))
            neural = "\n".join(" ".join(b[4] for b in row) for row in rows)
            scores = [b[5] for row in rows for b in row]
            flags = []
            if len(raw.strip()) < 150:
                flags.append("sparse-layer")
            if len(neural.strip()) < 150:
                flags.append("sparse-ocr")
            if scores and sum(scores) / len(scores) < 0.80:
                flags.append("low-mean")
            if book == "Y" and n in (29, 30):
                flags.append("repeat")
            if any("урал" in normalize(t) for t in (raw, neural)):
                flags.append("ural-string")
            yield (
                book,
                n,
                raw,
                neural,
                [
                    str(len(raw.strip())),
                    str(len(neural.strip())),
                    str(sum(s < 0.8 for s in scores)),
                    " ".join(flags),
                ],
            )


def build(write):
    records = []
    local = []
    for meta, (book, n, raw, neural, stats) in zip(pages(), readings(), strict=True):
        assert meta[:2] == [book, str(n)]
        records.append(dict(zip(COLUMNS, meta + stats, strict=True)))
        local.append(
            {"id": f"{book}{n}", "folio": meta[2], "embedded": raw, "ppocr": neural}
        )
    if write:
        with INDEX.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
        OUT.mkdir(parents=True, exist_ok=True)
        with (OUT / "text.jsonl").open("w", encoding="utf-8") as stream:
            for r in local:
                print(json.dumps(r, ensure_ascii=False), file=stream)
        for book in EDITIONS:
            for field in ("embedded", "ppocr"):
                (OUT / f"{book}-{field}.txt").write_text(
                    "\f".join(r[field] for r in local if r["id"].startswith(book)),
                    encoding="utf-8",
                )
    else:
        assert records == read_csv(INDEX)
        assert local == [
            json.loads(line)
            for line in (OUT / "text.jsonl").read_text(encoding="utf-8").splitlines()
        ]


def check():
    rows = read_csv(INDEX)
    for row, meta in zip(rows, pages(), strict=True):
        assert list(row) == COLUMNS and list(row.values())[:6] == meta
        for key in COLUMNS[6:9]:
            assert row[key].isdigit()
        assert int(row["neural_chars"]) > 0
        assert ("sparse-layer" in row["flags"]) == (int(row["embedded_chars"]) < 150)
        assert ("sparse-ocr" in row["flags"]) == (int(row["neural_chars"]) < 150)
        assert ("repeat" in row["flags"]) == (
            meta[0] == "Y" and meta[1] in ("29", "30")
        )
    print(
        len(rows),
        "PDF pages indexed,",
        sum(r["review"] != "indexed" for r in rows),
        "with selected readings",
    )


def search(query):
    term = normalize(query)
    if not term:
        raise ValueError("empty search")
    with (OUT / "text.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            obj = json.loads(line)
            for field in ("embedded", "ppocr"):
                text = normalize(obj[field])
                i = text.find(term)
                if i >= 0:
                    print(
                        obj["id"],
                        "p.",
                        obj["folio"],
                        field,
                        text[max(0, i - 45) : i + len(term) + 55],
                    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--build", action="store_true")
    action.add_argument("--local", action="store_true")
    action.add_argument("--search")
    args = parser.parse_args()
    if args.search is not None:
        search(args.search)
    else:
        if args.build or args.local:
            build(args.build)
        check()
