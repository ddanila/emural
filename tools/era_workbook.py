"""Generate Chapter VII figures and a linked index of verified jobs."""

import csv
import json
import math
from pathlib import Path

import era_float as fp
from era_overlay import save
from era_svg import COLORS, SVG, heatmap


def diagram(path, key, d, r):
    out = r["decoded"]
    printed = [float(fp.unpack(int(w, 8))) for w in r["printer"]]
    if printed:
        r["printed_values"] = printed
    if key in ("E13", "E14"):
        s = SVG(740, 340, key + " · magnitude of last series term")
        values = [math.log10(max(t, 1e-12)) for t in printed]
        for k in range(-12, 3, 2):
            y = 80 - 18 * k
            s.text(16, y + 4, f"10^{k}", 11)
            s.rect(64, y, 646, 1, "#d4d7da")
        prevx, prevy = 0, 0
        for i, v in enumerate(values):
            x = 70 + i * 636 / max(1, len(values) - 1)
            y = 80 - v * 18
            if i and v <= values[i - 1]:
                s.path([(prevx, prevy), (x, y)], COLORS[0])
            s.rect(x - 2, y - 2, 4, 4, COLORS[1])
            prevx, prevy = x, y
        s.text(65, 326, "Iteration order · a rise starts the next series")
    elif key in ("E23", "E28", "E29", "E30", "E31", "E27"):
        n = len(d.get("upper", d.get("matrix")))
        if key == "E30":
            row = int(r["memory"]["arrays"]["work"]["start"], 8) + 0o4000
            work = [float(fp.unpack(int(w, 8))) for w in r["raw"]["work"]]
            rows = []
            for w in r["raw"]["workrow"]:
                i = (int(w, 8) - row) // 2
                rows.append([round(x, 5) for x in work[i : i + n]])
            title = "Pivoted workspace · lower entries retained"
        elif key in ("E28", "E23"):
            data = out.get("transpose", out.get("out"))
            rows = [data[i : i + n] for i in range(0, n * n, n)]
            title = "Transpose" if key == "E23" else "Matrix square"
        else:
            data = out.get(
                "out", [float(fp.unpack(int(w, 8))) for w in r["raw"]["mat"]]
            )

            def get(i, j):
                lo, hi = sorted((i, j))
                return data[lo * n - lo * (lo + 1) // 2 + hi]

            rows = [[get(i, j) for j in range(n)] for i in range(n)]
            title = (
                "Symmetric square"
                if key == "E29"
                else f"Maximum column · {out['column']}"
            )
        heatmap(path / "result.svg", key + " · " + title, rows)
        return
    else:
        entries = list(out.items())
        if printed:
            entries.append(("printer", printed))
        if key == "E20":
            entries = [
                ("before", d["values"]),
                ("source", d["source"]),
                ("destination", d["destination"]),
                *entries,
            ]
        elif key in ("E15", "E16", "E22"):
            entries = [("input", d.get("values", d.get("x"))), *entries]
        elif key in ("E04", "E05", "E06", "E07", "E09", "E10"):
            entries.insert(0, ("input", d["values"]))
        lines = []
        for name, seq in entries:
            values = seq if isinstance(seq, list) else [seq]
            for i in range(0, max(1, len(values)), 6):
                lines.append((name, i, values[i : i + 6]))
        s = SVG(
            930,
            75 + 52 * len(lines),
            key + " · " + r["technique"] + " · drum and printer values",
        )
        for j, (name, start, vals) in enumerate(lines):
            y = 60 + 52 * j
            s.text(20, y + 20, name, 14)
            for i, val in enumerate(vals):
                x = 145 + 128 * i
                s.rect(x, y, 122, 32, COLORS[j % len(COLORS)])
                s.text(
                    x + 4,
                    y + 21,
                    f"{val:.7g}" if isinstance(val, float) else str(val),
                    13,
                    "white",
                )
                s.text(x + 5, y + 44, start + i + 1, 10)
    s.save(path / "result.svg")


def workbook(folder):
    with Path("reference/books/applications.csv").open() as f:
        catalogue = list(csv.DictReader(f))
    from era_exercises import variants

    rows = []
    for item in catalogue:
        key = item["id"]
        jobs = (
            [(v, Path("exercises") / key / v) for v in variants(key)]
            if key.startswith("E")
            else [("standard", Path("era-apps") / item["implementation"])]
        )
        if key == "VII.3":
            jobs.append(("symmetric", Path("era-apps/symmetric")))
        for style, base in jobs:
            report = json.loads((folder / base / "report.json").read_text())
            stats = report["runs"]["reload.upt"]
            rows.append(
                dict(
                    id=key,
                    title=item["algorithm"],
                    variant=style,
                    scan=item["first_scan"],
                    path=str(base),
                    result=report["decoded"],
                    **stats,
                )
            )
    save(folder / "chapter7.json", rows)
    lines = [
        "# Chapter VII · verified replays",
        "",
        "[Exercise notes](../examples/era/exercises/README.md) · [Application notes](../examples/era/apps/README.md)",
        "",
        "| Scan | Job | Variant | Instructions | Tacts | Files |",
        "|---|---|---|---:|---:|---|",
    ]
    for r in rows:
        base = r["path"]
        links = " ".join(
            f"[{label}]({base}/{file})"
            for label, file in (
                ("data", "dataset.json"),
                ("listing", "application.lst"),
                ("deck", "reload.upt"),
                ("tape", "native.umt"),
                ("report", "report.json"),
                ("plot", "result.svg"),
            )
            if (folder / base / file).is_file()
        )
        lines.append(
            f"| Y{r['scan']} | {r['id']} {r['title']} | {r['variant']} | {r['instructions']} | {r['tacts']} | {links} |"
        )
    (folder / "chapter7.md").write_text("\n".join(lines) + "\n")
    return rows


def publish(folder, rows):
    """Refresh the checked-in digest only when explicitly requested."""
    from era_exercises import HOME

    lines = [
        "# Worked exercise results",
        "",
        "Verified substitute datasets. Addresses in decoded output include the full-word flag and are decimal. The [runner](../../../tools/era_exercises.py) produces the octal listings and individual replay decks. Each row counts the magnetic reload, including the bootstrap. E08 replays the seven named alternatives.",
        "",
        "| Exercise and input | Variant | Peak halves | Instructions | Tacts |",
        "|---|---|---:|---:|---:|",
    ]
    results = []
    for row in rows:
        key = row["id"]
        if not key.startswith("E"):
            continue
        path = folder / row["path"]
        report = json.loads((path / "report.json").read_text())
        v = row["variant"]
        source = v if key == "E08" else key
        lines.append(
            f"| [{key}]({source}/default.json) | {v} | {report['memory']['peak_halves']} | {row['instructions']} | {row['tacts']} |"
        )
        if v in ("standard", "literal", "print"):
            data = dict(row["result"])
            if "printed_values" in report:
                data["printer"] = report["printed_values"]
            results.extend(
                [
                    f"### {key} · {row['title']} · {v}",
                    "",
                    "```json",
                    json.dumps(data, ensure_ascii=False),
                    "```",
                    "",
                ]
            )
        if (key, v) in {
            ("E04", "standard"),
            ("E14", "standard"),
            ("E15", "minus-prime"),
            ("E20", "standard"),
            ("E29", "standard"),
        }:
            (HOME / key / "result.svg").write_bytes((path / "result.svg").read_bytes())
    (HOME / "results.md").write_text(
        "\n".join(lines + ["", "## Decoded outputs", "", *results])
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--publish", action="store_true", help="also update the repository digest"
    )
    args = parser.parse_args()
    folder = Path("build")
    rows = workbook(folder)
    if args.publish:
        publish(folder, rows)
