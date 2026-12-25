"""Small deterministic plot writer. All geometry uses SVG user coordinates."""

from html import escape

COLORS = ["#196d7a", "#c85636", "#355694", "#947035", "#7f5594", "#35764d"]


class SVG:
    def __init__(self, w, h, title):
        self.items = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="sans-serif" fill="#172944"><title>{escape(title)}</title><rect width="100%" height="100%" fill="#faf8f1"/>'
        ]
        self.text(24, 33, title, 20)

    def text(self, x, y, t, size=13, color="#172944"):
        self.items.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{escape(str(t))}</text>'
        )

    def rect(self, x, y, w, h, color):
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>'
        )

    def path(self, points, color, closed=False):
        tag = "polygon" if closed else "polyline"
        coords = " ".join(f"{float(x):.3f},{float(y):.3f}" for x, y in points)
        self.items.append(
            f'<{tag} points="{coords}" fill="{color if closed else "none"}" fill-opacity="0.76" stroke="{color}" stroke-width="2"/>'
        )

    def save(self, path):
        path.write_text("\n".join(self.items + ["</svg>"]) + "\n")


def heatmap(path, title, rows):
    n, m = len(rows), len(rows[0])
    scale = min(640 / m, 500 / n)
    bound = max(1, max(abs(v) for row in rows for v in row))
    s = SVG(700, 600, title)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            a = round(180 * abs(v) / bound)
            c = (240 - a, 242 - a // 2, 243) if v >= 0 else (246, 238 - a, 220 - a)
            s.rect(25 + j * scale, 53 + i * scale, scale, scale, f"#{c[0]:02x}{c[1]:02x}{c[2]:02x}")
            if scale >= 60:
                s.text(33 + j * scale, 78 + i * scale, v)
    s.text(25, 580, f"{n} × {m}    ·    red −{bound}     white 0     blue +{bound}")
    s.save(path)
