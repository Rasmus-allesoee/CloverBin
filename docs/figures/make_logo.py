"""CloverBin's hex logo, drawn as SVG.

Purpose: one drawing for every place the logo is shown. A four-leaf clover whose leaves are
genomes: contigs (blocks) and the DNA between them (the helix) close into a ring, shorter
contigs of other samples bridge them (overlap-linked co-assembly), stray contigs are taken in
(recruitment), and the stem is a helix. The idea is the owner's sketch; the lettering is drawn
here as strokes, so no font is needed anywhere.

Outputs, next to this file: `logo.svg` (the master), and with `--png` `logo.png` (transparent,
for the README and PyPI) and `social.png` (1280 x 640, for GitHub's social preview), both
rendered by headless Google Chrome.

Run from the repository root: `python3 docs/figures/make_logo.py --png` (standard library).
"""

from __future__ import annotations

import argparse
import math
import subprocess
import tempfile
from pathlib import Path

OUT = Path(__file__).resolve().parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

DARK, GREEN, TEAL, GOLD = "#0f5138", "#1f9a62", "#1b6074", "#ecae35"
PAPER, LEAF = "#f5fbf8", "#d8f0e3"
W, H = 520, 600  # a hex sticker standing on its point, 1 : 1.155
CENTRE = (260.0, 238.0)  # of the clover
SIZE = 0.94  # of the clover's leaves

Point = tuple[float, float]


# --- curves ------------------------------------------------------------------------------


def bezier(p0: Point, p1: Point, p2: Point, p3: Point, n: int = 60) -> list[Point]:
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t**3
        out.append(tuple(a * p0[k] + b * p1[k] + c * p2[k] + d * p3[k] for k in (0, 1)))
    return out


class Curve:
    """A polyline by its length: points and normals at any share of it."""

    def __init__(self, points: list[Point]):
        self.points = [points[0]]
        self.at = [0.0]
        for p in points[1:]:
            step = math.dist(p, self.points[-1])
            if step > 1e-6:
                self.points.append(p)
                self.at.append(self.at[-1] + step)
        self.length = self.at[-1]

    def point(self, share: float, offset: float = 0.0) -> Point:
        s = min(1.0, max(0.0, share)) * self.length
        i = max(1, next((k for k, a in enumerate(self.at) if a >= s), len(self.at) - 1))
        (x0, y0), (x1, y1) = self.points[i - 1], self.points[i]
        t = (s - self.at[i - 1]) / (self.at[i] - self.at[i - 1])
        # the direction over a few points, so that offsets stay smooth
        a, b = self.points[max(0, i - 4)], self.points[min(len(self.points) - 1, i + 3)]
        size = math.dist(a, b)
        nx, ny = -(b[1] - a[1]) / size, (b[0] - a[0]) / size
        return (x0 + (x1 - x0) * t + nx * offset, y0 + (y1 - y0) * t + ny * offset)

    def part(self, start: float, end: float, offset: float = 0.0, step: float = 2.0) -> list[Point]:
        n = max(2, round((end - start) * self.length / step))
        return [self.point(start + (end - start) * i / n, offset) for i in range(n + 1)]


def path(points: list[Point], close: bool = False) -> str:
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points) + ("Z" if close else "")


def stroke(points: list[Point] | str, color: str, width: float, cap: str = "butt") -> str:
    d = points if isinstance(points, str) else path(points)
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width:g}" '
            f'stroke-linecap="{cap}" stroke-linejoin="round"/>')  # fmt: skip


# --- the parts ---------------------------------------------------------------------------


def contig(curve: Curve, start: float, end: float, color: str, width: float = 17,
           offset: float = 0.0) -> str:  # fmt: skip
    """A block along the curve, with a dark edge."""
    edge = 2.6 / curve.length
    return (stroke(curve.part(start, end, offset), DARK, width)
            + stroke(curve.part(start + edge, end - edge, offset), color, width - 5.2))  # fmt: skip


def helix(curve: Curve, start: float, end: float, half_turns: int, amplitude: float = 8.5) -> str:
    """Two strands around the curve, with rungs where they are apart."""
    n = 14 * half_turns
    one, two, rungs = [], [], []
    for i in range(n + 1):
        share = start + (end - start) * i / n
        swing = amplitude * math.sin(math.pi * half_turns * i / n)
        one.append(curve.point(share, swing))
        two.append(curve.point(share, -swing))
        if i % 14 in (5, 9):
            rungs.append((one[-1], two[-1], GOLD if (i // 14) % 2 else TEAL))
    return ("".join(stroke([a, b], color, 3.2) for a, b, color in rungs)
            + stroke(one, GREEN, 4.6, "round") + stroke(two, TEAL, 4.6, "round"))  # fmt: skip


def leaf_curve(angle: float) -> Curve:
    """A heart with its tip at the clover's centre, pointing to `angle` (degrees, 0 = up)."""
    half = (bezier((18, 0), (38, 6), (68, 50), (96, 66))
            + bezier((96, 66), (126, 83), (164, 74), (167, 44))
            + bezier((167, 44), (169, 20), (139, 20), (139, 0)))  # fmt: skip
    around = half + [(u, -v) for u, v in reversed(half)]
    a = math.radians(angle)
    along, across = (math.sin(a), -math.cos(a)), (math.cos(a), math.sin(a))
    return Curve([tuple(CENTRE[k] + SIZE * (u * along[k] + v * across[k]) for k in (0, 1))
                  for u, v in around])  # fmt: skip


def leaf(angle: float, colors: tuple[str, str, str, str], bridges: tuple[str, str]) -> str:
    curve = leaf_curve(angle)
    a, b, c, d = colors
    return "".join([
        f'<path d="{path(curve.part(0, 1), close=True)}" fill="{LEAF}"/>',
        helix(curve, 0.318, 0.682, 6, 8),
        contig(curve, 0.035, 0.165, a), contig(curve, 0.18, 0.325, b),
        contig(curve, 0.675, 0.82, c), contig(curve, 0.835, 0.965, d),
        # another sample's contig over the gap between two
        contig(curve, 0.12, 0.235, bridges[0], 10, -17),
        contig(curve, 0.765, 0.88, bridges[1], 10, -17),
    ])  # fmt: skip


def stray(x: float, y: float, turn: float, size: float, color: str) -> str:
    a = math.radians(turn)
    dx, dy = math.cos(a) * size / 2, math.sin(a) * size / 2
    return contig(Curve([(x - dx, y - dy), (x, y), (x + dx, y + dy)]), 0, 1, color, 13)


def lettering(x: float, y: float, scale: float, color: str, dot: str) -> tuple[str, float]:
    """`CloverBin` with its left edge at x and its baseline at y; returns it and its width."""
    glyphs = [  # strokes along the middle of each letter, their width, and the space after
        ("M43.5 -43.2A25 25 0 1 0 43.5 -6.8", 43.5, 15.5),
        ("M0 0V-52", 0, 16.5),
        ("M0 -17A17 17 0 1 0 34 -17A17 17 0 1 0 0 -17", 34, 13),
        ("M0 -34L14 0L28 -34", 28, 12.5),
        ("M1 -17H34A17 17 0 1 0 28.6 -4.6", 34, 16),
        ("M0 0V-34M0 -17C0 -28 6 -34 15 -34", 15, 15.5),
        ("M0 0V-50H17A12 12 0 0 1 17 -26H0M17 -26H19A13 13 0 0 1 19 0H0", 32, 17),
        ("M0 0V-34", 0, 17.5),
        ("M0 0V-34M0 -18C0 -28 6 -34 14.5 -34C23 -34 29 -28.5 29 -19V0", 29, 0),
    ]
    pen, out = 5.5, []
    for i, (d, width, space) in enumerate(glyphs):
        out.append(f'<g transform="translate({pen:g} 0)">{stroke(d, color, 11, "round")}</g>')
        if i == 7:
            out.append(f'<circle cx="{pen:g}" cy="-50" r="6.6" fill="{dot}"/>')
        pen += width + space
    width = (pen + 5.5) * scale
    return f'<g transform="translate({x:g} {y:g}) scale({scale:g})">{"".join(out)}</g>', width


def hexagon(margin: float) -> list[Point]:
    r = H / 2 - margin
    return [(W / 2 + r * math.sin(math.radians(60 * k)), H / 2 - r * math.cos(math.radians(60 * k)))
            for k in range(6)]  # fmt: skip


def logo() -> str:
    """The hex sticker's drawing, `W` x `H`."""
    frame = path(hexagon(14), close=True)
    stem = Curve(bezier((260, 246), (261, 304), (270, 354), (240, 394)))
    width = lettering(0, 0, 1.0, DARK, GOLD)[1]
    arrow = bezier((86, 378), (102, 380), (116, 370), (124, 355))
    tip = path([(116, 360), (127, 347), (132, 363)], close=True)
    return "".join([
        f'<path d="{frame}" fill="{PAPER}" stroke="{DARK}" stroke-width="20" '
        'stroke-linejoin="round"/>',
        helix(stem, 0.06, 1, 7, 8),
        leaf(-46, (TEAL, GREEN, GOLD, GREEN), (GOLD, TEAL)),
        leaf(46, (GREEN, GOLD, GREEN, GOLD), (TEAL, GREEN)),
        leaf(-127, (GOLD, GREEN, TEAL, GOLD), (TEAL, GREEN)),
        leaf(127, (GREEN, GOLD, GOLD, TEAL), (GOLD, GREEN)),
        f'<circle cx="{CENTRE[0]}" cy="{CENTRE[1]}" r="11" fill="{GOLD}" stroke="{DARK}" '
        'stroke-width="3"/>',
        stray(62, 348, 62, 30, GOLD), stray(59, 391, -28, 30, TEAL),
        stroke(arrow, DARK, 4, "round"), f'<path d="{tip}" fill="{DARK}"/>',
        lettering((W - width) / 2, 467, 1.0, DARK, GOLD)[0],
    ])  # fmt: skip


def svg(body: str, width: float, height: float, title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" '
            f'width="{width:g}" height="{height:g}" role="img"><title>{title}</title>'
            f"{body}</svg>\n")


def social() -> str:
    """The logo beside the name and what the tool does, on GitHub's 1280 x 640."""
    name, _ = lettering(0, 0, 1.75, DARK, GOLD)
    font = "font-family=\"-apple-system,'Segoe UI',Helvetica,Arial,sans-serif\" font-size=\"34\""
    lines = ("Metagenomic genome binning with", "contrastive learning, overlap-linked",
             "co-assembly and recruitment")  # fmt: skip
    text = "".join(f'<text x="600" y="{362 + 46 * i}" {font} fill="#3c5a4e">{line}</text>'
                   for i, line in enumerate(lines))  # fmt: skip
    return (f'<rect width="1280" height="640" fill="#ffffff"/>'
            f'<g transform="translate(96 74) scale(0.82)">{logo()}</g>'
            f'<g transform="translate(600 276)">{name}</g>{text}')  # fmt: skip


def render(drawing: str, width: int, height: int, out: Path, scale: float = 1) -> None:
    """A PNG of an SVG with a transparent background."""
    with tempfile.TemporaryDirectory() as folder:
        page = Path(folder) / "page.html"
        page.write_text(f"<style>*{{margin:0}}svg{{display:block}}</style>{drawing}")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={folder}/c",
                        "--default-background-color=00000000", "--hide-scrollbars",
                        f"--force-device-scale-factor={scale}", f"--window-size={width},{height}",
                        f"--screenshot={out}", page.as_uri()],
                       check=True, capture_output=True)  # fmt: skip


def main() -> int:
    parser = argparse.ArgumentParser(description="Draw CloverBin's logo.")
    parser.add_argument("--png", action="store_true", help="also render PNGs (headless Chrome)")
    args = parser.parse_args()
    drawing = svg(logo(), W, H, "CloverBin")
    (OUT / "logo.svg").write_text(drawing)
    if args.png:
        render(drawing, W, H, OUT / "logo.png", scale=1.5)
        render(svg(social(), 1280, 640, "CloverBin"), 1280, 640, OUT / "social.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
