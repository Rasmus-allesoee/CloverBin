"""The README's benchmark figures, drawn from the run log.

Purpose: draw CloverBin v1.0's benchmark figures (E078) as SVG, reading every genome count
from `results/runs*.jsonl` by run id, so each plotted number traces to a logged run. The
baselines' runtimes and peak memory come from E078's job logs (the run log keeps only
CloverBin's own stage timings); they are written below with that source.

Inputs: the run log. Outputs: `docs/figures/{architecture,recovery,quality,runtime,modes}.svg` and, with
`--png`, a PNG copy of each at twice the size (headless Google Chrome renders them; the README
shows the PNGs, which PyPI can display too).

Run from the repository root: `python3 docs/figures/make_figures.py --png` (standard library).
"""

from __future__ import annotations

import argparse
import glob
import json
import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent

# The reference palette of the dataviz method (light surface): CloverBin is series 1 (blue);
# other tools are one neutral gray, so the comparison reads as "ours against the field".
SURFACE = "#ffffff"
TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"
OURS = "#257de0"
OTHER = "#8f8f8f"
NC_FILL = "#1b64be"  # blue 550: near-complete
MQ_FILL = "#84b9f3"  # blue 250: the rest of medium quality
FONT = "-apple-system, 'Helvetica Neue', Helvetica, Arial, sans-serif"

# --- the runs (E078; experiments/E078-m3-milestone/README.md) ------------------------------

RECOVERY = [  # (panel title, subtitle, [(tool, run id or None)])
    ("Six held-out people", "real human gut reads, scored with CheckM2", [
        ("CloverBin", "20261228T063015Z-c8f3e6"), ("SemiBin2", "20261228T112628Z-0f88af"),
        ("VAMB", "20261228T124739Z-a35deb"), ("MetaBAT2", "20261228T131031Z-d63505")]),
    ("CAMI II Urogenital", "sealed test site, scored against truth", [
        ("CloverBin", "20261227T234444Z-aa4f18"), ("SemiBin2", "20261204T013010Z-735357"),
        ("VAMB", "20261204T012948Z-b8224a"), ("MetaBAT2", "20261204T013348Z-45569f")]),
    ("CAMI II Airways", "sealed test site, scored against truth", [
        ("CloverBin", "20261228T035741Z-780544"), ("SemiBin2", "20261204T020842Z-546524"),
        ("VAMB", "20261204T004512Z-340b75"), ("MetaBAT2", "20261204T010427Z-15a6c2")]),
    ("CAMI II Gastrointestinal", "scored against truth", [
        ("CloverBin", "20261228T232424Z-a0af76"), ("SemiBin2", "20261130T120351Z-ddeff6"),
        ("VAMB", "20261130T041644Z-114207"), ("MetaBAT2", "20261130T042405Z-30b16d")]),
    ("CAMI II Marine", "non-human, scored against truth", [
        ("CloverBin", "20261228T152942Z-61efc3"), ("SemiBin2", "20261211T211259Z-be3221"),
        ("VAMB", None), ("MetaBAT2", None)]),
]  # fmt: skip

QUALITY = RECOVERY[0][2]  # the six held-out people

# Binning time and peak memory on the six people, one c3d-highmem-16 VM (16 vCPUs) each.
# CloverBin's come from its run record; the others from E078's job logs (step times; the
# tools' own peak memory). MetaBAT2's peak memory was not recorded.
RUNTIME = [  # (tool, minutes, peak GB or None)
    ("CloverBin", None, None),  # from the run record below
    ("SemiBin2", 152, 23.0),
    ("VAMB", 49, 1.0),
    ("MetaBAT2", 4, None),
]
RUNTIME_OURS = "20261228T063015Z-c8f3e6"

MODES = [  # development cohort (8 people): (label, runtime note, run id, ours?)
    ("SemiBin2", "171 min", "20261219T050542Z-4405ef", False),
    ("CloverBin default", "122 min", "20261224T232119Z-df8f67", True),
    ("+ taxonomy mode", "122 min, plus Metabuli", "20261229T051946Z-36879e", True),
    ("+ taxonomy mode and reassembly", "226 min, plus Metabuli", "20261229T002759Z-6f5f89", True),
]


def load_runs() -> dict[str, dict]:
    runs = {}
    for path in sorted(glob.glob(str(ROOT / "results" / "runs*.jsonl"))):
        with open(path) as fh:
            for line in fh:
                record = json.loads(line)
                runs[record["run_id"]] = record
    return runs


# --- drawing -------------------------------------------------------------------------------


class Svg:
    def __init__(self, width: int, height: int):
        self.width, self.height = width, height
        self.parts: list[str] = []

    def text(self, x, y, s, size=12, color=TEXT, weight=400, anchor="start", italic=False):
        style = ' font-style="italic"' if italic else ""
        self.parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}"{style}>{escape(s)}</text>'
        )

    def line(self, x1, y1, x2, y2, color=GRID, width=1):
        self.parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{color}" stroke-width="{width}"/>'
        )

    def bar(self, x, y, w, h, color, round_end=True):
        """A horizontal bar from baseline x: square at the baseline, 4 px rounded data end."""
        if w <= 0:
            return
        r = min(4.0, w / 2, h / 2) if round_end else 0.0
        self.parts.append(
            f'<path d="M{x:.1f},{y:.1f} h{w - r:.1f} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r:.1f} '
            f'a{r},{r} 0 0 1 {-r},{r} h{-(w - r):.1f} z" fill="{color}"/>'
        )

    def rect(self, x, y, w, h, color, rx=0):
        self.parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
            f'fill="{color}"/>'
        )

    def save(self, path: Path, title: str) -> None:
        body = "\n".join(self.parts)
        path.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" '
            f'height="{self.height}" viewBox="0 0 {self.width} {self.height}" '
            f'font-family="{FONT}" role="img" aria-label="{escape(title)}">\n'
            f"<title>{escape(title)}</title>\n"
            f'<rect width="100%" height="100%" fill="{SURFACE}"/>\n{body}\n</svg>\n'
        )


def nice_ticks(top: float, step: float) -> list[float]:
    ticks, value = [], 0.0
    while value <= top + 1e-9:
        ticks.append(value)
        value += step
    return ticks


def header(svg: Svg, title: str, subtitle: str, y: float = 26) -> float:
    svg.text(24, y, title, size=17, weight=600)
    svg.text(24, y + 20, subtitle, size=12, color=TEXT2)
    return y + 44


def recovery(runs: dict[str, dict]) -> Svg:
    x0, plot_w, top = 136, 560, 300.0
    row, bar_h, group_gap = 22, 14, 16
    n_rows = sum(len(tools) for _, _, tools in RECOVERY)
    height = 70 + len(RECOVERY) * (34 + group_gap) + n_rows * row + 10
    svg = Svg(760, height)
    y = header(svg, "Near-complete genomes recovered",
               "Genomes with a bin > 90% complete and < 5% contaminated. "
               "Same contigs and depth for every tool.")  # fmt: skip
    scale = plot_w / top
    grid_top = y
    y += 8
    for title, subtitle, tools in RECOVERY:
        svg.parts.append(
            f'<text x="24" y="{y + 14:.1f}" font-size="13" fill="{TEXT}" font-weight="600">'
            f"{escape(title)}<tspan font-size=\"12\" font-weight=\"400\" fill=\"{TEXT2}\" "
            f'dx="10">{escape(subtitle)}</tspan></text>'
        )
        y += 26
        for tool, run_id in tools:
            ours = tool == "CloverBin"
            svg.text(x0 - 10, y + bar_h - 2, tool, size=12, anchor="end",
                     weight=600 if ours else 400)  # fmt: skip
            if run_id is None:
                svg.text(x0 + 2, y + bar_h - 2, "not run", size=12, color=TEXT2, italic=True)
            else:
                value = runs[run_id]["metrics"]["nc"]
                svg.bar(x0, y, value * scale, bar_h, OURS if ours else OTHER)
                svg.text(x0 + value * scale + 6, y + bar_h - 2, f"{value}", size=12,
                         weight=600 if ours else 400)  # fmt: skip
            y += row
        y += group_gap
    for tick in nice_ticks(top, 50):
        x = x0 + tick * scale
        svg.parts.insert(0, f'<line x1="{x:.1f}" y1="{grid_top:.1f}" x2="{x:.1f}" '
                            f'y2="{y - group_gap + 4:.1f}" stroke="{GRID}" stroke-width="1"/>')  # fmt: skip
        svg.text(x, y + 8, f"{int(tick)}", size=11, color=TEXT2, anchor="middle")
    svg.text(x0 + plot_w / 2, y + 26, "near-complete genomes", size=11, color=TEXT2,
             anchor="middle")  # fmt: skip
    return svg


def quality(runs: dict[str, dict]) -> Svg:
    x0, plot_w, top = 136, 560, 400.0
    row, bar_h = 30, 18
    svg = Svg(760, 70 + 34 + len(QUALITY) * row + 50)
    y = header(svg, "Bin quality on the six held-out people",
               "CheckM2 1.1.0. Medium quality (> 50% complete, < 10% contaminated) "
               "includes the near-complete bins.")  # fmt: skip
    # legend
    svg.rect(x0, y + 2, 12, 12, NC_FILL, rx=2)
    svg.text(x0 + 18, y + 12, "near-complete (> 90%, < 5%)", size=12)
    svg.rect(x0 + 230, y + 2, 12, 12, MQ_FILL, rx=2)
    svg.text(x0 + 248, y + 12, "other medium-quality bins", size=12)
    y += 34
    scale = plot_w / top
    grid_top = y - 6
    for tool, run_id in QUALITY:
        m = runs[run_id]["metrics"]
        nc, mq = m["nc"], m["mq"]
        ours = tool == "CloverBin"
        svg.text(x0 - 10, y + bar_h - 4, tool, size=12, anchor="end", weight=600 if ours else 400)
        svg.bar(x0, y, nc * scale - 1, bar_h, NC_FILL, round_end=False)
        svg.bar(x0 + nc * scale + 1, y, (mq - nc) * scale - 1, bar_h, MQ_FILL)
        svg.text(x0 + 6, y + bar_h - 5, f"{nc}", size=11, color="#ffffff", weight=600)
        svg.text(x0 + mq * scale + 6, y + bar_h - 4, f"{mq}", size=12,
                 weight=600 if ours else 400)  # fmt: skip
        y += row
    for tick in nice_ticks(top, 50):
        x = x0 + tick * scale
        svg.parts.insert(0, f'<line x1="{x:.1f}" y1="{grid_top:.1f}" x2="{x:.1f}" '
                            f'y2="{y - row + bar_h + 6:.1f}" stroke="{GRID}" stroke-width="1"/>')  # fmt: skip
        svg.text(x, y + 8, f"{int(tick)}", size=11, color=TEXT2, anchor="middle")
    svg.text(x0 + plot_w / 2, y + 26, "bins (end label: all medium-quality bins)", size=11,
             color=TEXT2, anchor="middle")  # fmt: skip
    return svg


def runtime(runs: dict[str, dict]) -> Svg:
    stats = runs[RUNTIME_OURS]["binner_stats"]
    ours_min = sum(stats["seconds"].values()) / 60
    ours_gb = max(v["self"] for v in stats["peak_memory_mb"].values()) / 1024
    rows = [(t, ours_min if m is None else m, ours_gb if t == "CloverBin" else g)
            for t, m, g in RUNTIME]  # fmt: skip
    row, bar_h = 30, 18
    svg = Svg(760, 70 + 30 + len(rows) * row + 82)
    y = header(svg, "Binning time and memory on the six held-out people",
               "One 16-vCPU machine (c3d-highmem-16) per tool; read mapping and depth files "
               "are made beforehand for every tool.")  # fmt: skip
    panels = [("Runtime (minutes)", 1, 160.0, 40, 136, 230), ("Peak memory (GB)", 2, 25.0, 5, 476, 230)]
    y += 6
    for title, idx, top, step, x0, plot_w in panels:
        scale = plot_w / top
        yy = y
        svg.text(x0, yy + 12, title, size=13, weight=600)
        yy += 26
        grid_top = yy - 6
        for name, minutes, gb in rows:
            value = minutes if idx == 1 else gb
            ours = name == "CloverBin"
            svg.text(x0 - 10, yy + bar_h - 4, name, size=12, anchor="end",
                     weight=600 if ours else 400)  # fmt: skip
            if value is None:
                svg.text(x0 + 2, yy + bar_h - 4, "not recorded", size=12, color=TEXT2, italic=True)
            else:
                svg.bar(x0, yy, value * scale, bar_h, OURS if ours else OTHER)
                shown = f"{value:.0f}" if idx == 1 else (f"{value:.0f}" if value >= 10 else f"{value:.1f}")
                svg.text(x0 + value * scale + 6, yy + bar_h - 4, shown, size=12,
                         weight=600 if ours else 400)  # fmt: skip
            yy += row
        for tick in nice_ticks(top, step):
            x = x0 + tick * scale
            svg.parts.insert(0, f'<line x1="{x:.1f}" y1="{grid_top:.1f}" x2="{x:.1f}" '
                                f'y2="{yy - row + bar_h + 6:.1f}" stroke="{GRID}" stroke-width="1"/>')  # fmt: skip
            svg.text(x, yy + 8, f"{int(tick)}", size=11, color=TEXT2, anchor="middle")
    y = y + 26 + len(rows) * row + 40
    svg.text(24, y, "CloverBin's marker-gene step was cached from an earlier run on these "
             "contigs; without the cache it adds about 7 minutes.", size=11, color=TEXT2)  # fmt: skip
    svg.text(24, y + 16, "MetaBAT2's peak memory was not recorded. COMEBin and TaxVAMB need a "
             "GPU and were not run here.", size=11, color=TEXT2)  # fmt: skip
    return svg


def modes(runs: dict[str, dict]) -> Svg:
    x0, plot_w, top = 236, 470, 400.0
    row, bar_h = 34, 18
    svg = Svg(760, 70 + 8 + len(MODES) * row + 66)
    y = header(svg, "CloverBin's options on the development cohort",
               "Eight people, real reads, CheckM2. The options were chosen on this cohort, "
               "so their gains are not held-out evidence.")  # fmt: skip
    y += 8
    scale = plot_w / top
    grid_top = y - 6
    for label, note, run_id, ours in MODES:
        value = runs[run_id]["metrics"]["nc"]
        svg.text(x0 - 10, y + 10, label, size=12, anchor="end", weight=600 if ours else 400)
        svg.text(x0 - 10, y + 24, note, size=11, anchor="end", color=TEXT2)
        svg.bar(x0, y, value * scale, bar_h, OURS if ours else OTHER)
        svg.text(x0 + value * scale + 6, y + bar_h - 4, f"{value}", size=12,
                 weight=600 if ours else 400)  # fmt: skip
        y += row
    for tick in nice_ticks(top, 50):
        x = x0 + tick * scale
        svg.parts.insert(0, f'<line x1="{x:.1f}" y1="{grid_top:.1f}" x2="{x:.1f}" '
                            f'y2="{y - row + bar_h + 6:.1f}" stroke="{GRID}" stroke-width="1"/>')  # fmt: skip
        svg.text(x, y + 8, f"{int(tick)}", size=11, color=TEXT2, anchor="middle")
    svg.text(x0 + plot_w / 2, y + 26, "near-complete genomes", size=11, color=TEXT2,
             anchor="middle")  # fmt: skip
    svg.text(24, y + 50, "Row notes: binning time on 16 vCPUs, marker genes cached. The taxonomy "
             "mode also needs Metabuli's contig labels (made once, not timed).", size=11,
             color=TEXT2)  # fmt: skip
    return svg


STEPS = [  # (name, description, a letter of the name?)
    ("Contrastive Learning", "Two small networks per sample embed each contig from its 4-mers and the "
     "depth of its two halves (in-batch negatives, augmented views)", True),
    ("Marker genes", "107 single-copy genes (pyrodigal + pyhmmer) score each candidate's "
     "completeness and contamination", False),
    ("Candidate bins", "kNN graphs of the embedding, clustered with Leiden at many resolutions, "
     "per sample and network", False),
    ("Selection", "DAS Tool-style scoring keeps the best non-overlapping bins by marker quality",
     False),
    ("Recruitment", "A classifier trained on the run's own bins adds left-over contigs, down to "
     "500 bp", True),
    ("OVErlap-linked co-assembly", "Contigs of all samples are joined along overlaps into pieces "
     "and binned again; each sample keeps the better version of each genome", True),
]  # fmt: skip

HIGHLIGHT = {  # the letters of the name: C L / OVE / R
    "Contrastive Learning": [("C", True), ("ontrastive ", False), ("L", True), ("earning", False)],
    "Recruitment": [("R", True), ("ecruitment", False)],
    "OVErlap-linked co-assembly": [("OVE", True), ("rlap-linked co-assembly", False)],
}


def box(svg: Svg, x, y, w, h, fill="#f2f2f2", dashed=False, stroke=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    line = f' stroke="{stroke}" stroke-width="1.5"' if stroke else ""
    svg.parts.append(
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="8" '
        f'fill="{fill}"{line}{dash}/>'
    )


def arrow(svg: Svg, x, y1, y2, color=TEXT2):
    svg.line(x, y1, x, y2 - 6, color=color, width=1.5)
    svg.parts.append(
        f'<path d="M{x - 5:.1f},{y2 - 8:.1f} L{x:.1f},{y2:.1f} L{x + 5:.1f},{y2 - 8:.1f} z" '
        f'fill="{color}"/>'
    )


def architecture(runs: dict[str, dict]) -> Svg:
    del runs
    svg = Svg(760, 860)
    y = header(svg, "How CloverBin works",
               "Each sample keeps its own bins; the samples help each other through depth "
               "and through overlapping contigs.")  # fmt: skip
    # inputs
    y += 4
    for x, title, sub in ((24, "Assemblies", "one FASTA per sample"),
                          (392, "Reads", "one FASTQ set per sample")):  # fmt: skip
        box(svg, x, y, 344, 46)
        svg.text(x + 16, y + 20, title, size=13, weight=600)
        svg.text(x + 16, y + 36, sub, size=12, color=TEXT2)
    arrow(svg, 196, y + 46, y + 76)
    arrow(svg, 564, y + 46, y + 76)
    y += 76
    prep = (
        (24, "cloverbin contigs", "joins the assemblies into one FASTA", "with sample-prefixed contig ids"),
        (392, "strobealign  →  cloverbin depth", "maps every sample's reads to all contigs;",
         "depth per contig and per contig half"),
    )  # fmt: skip
    for x, title, l1, l2 in prep:
        box(svg, x, y, 344, 62)
        svg.text(x + 16, y + 21, title, size=13, weight=600)
        svg.text(x + 16, y + 38, l1, size=12, color=TEXT2)
        svg.text(x + 16, y + 54, l2, size=12, color=TEXT2)
    arrow(svg, 380, y + 62, y + 92)
    y += 92
    # cloverbin run
    step_h = 52
    run_h = 40 + len(STEPS) * step_h + 8
    box(svg, 24, y, 712, run_h, fill="#f7f9fc", stroke="#c9d7ea")
    svg.text(44, y + 26, "cloverbin run", size=14, weight=600)
    svg.text(156, y + 26, "per sample, all samples in one run", size=12, color=TEXT2)
    yy = y + 40
    for i, (name, desc, ours) in enumerate(STEPS, start=1):
        cx, cy = 60, yy + 20
        svg.parts.append(f'<circle cx="{cx}" cy="{cy}" r="12" fill="{OURS if ours else OTHER}"/>')
        svg.text(cx, cy + 4.5, str(i), size=12, color="#ffffff", weight=600, anchor="middle")
        parts = HIGHLIGHT.get(name, [(name, False)])
        spans = "".join(
            f'<tspan fill="{OURS if hi else TEXT}">{escape(s)}</tspan>' for s, hi in parts
        )
        svg.parts.append(
            f'<text x="84" y="{yy + 17:.1f}" font-size="13" font-weight="600">{spans}</text>'
        )
        words = desc.split(" ")
        lines, line = [], ""
        for word in words:  # wrap at about 100 characters
            if len(line) + len(word) + 1 > 100:
                lines.append(line)
                line = word
            else:
                line = f"{line} {word}".strip()
        lines.append(line)
        for k, text in enumerate(lines[:2]):
            svg.text(84, yy + 34 + 15 * k, text, size=12, color=TEXT2)
        yy += step_h
    y += run_h
    # options
    arrow(svg, 380, y, y + 28)
    y += 28
    options = (
        (24, "Taxonomy mode  (--config taxonomy)", "Metabuli labels (GTDB) add species candidates,",
         "split bins that mix genera, recruit by label"),
        (392, "Reassembly  (--reassemble)", "SPAdes rebuilds each bin from its own",
         "sample's reads"),
    )  # fmt: skip
    for x, title, l1, l2 in options:
        box(svg, x, y, 344, 62, fill="#ffffff", dashed=True, stroke="#9c9c9c")
        svg.text(x + 16, y + 21, title, size=13, weight=600)
        svg.text(x + 16, y + 38, l1, size=12, color=TEXT2)
        svg.text(x + 16, y + 54, l2, size=12, color=TEXT2)
    svg.text(380, y + 80, "optional", size=11, color=TEXT2, anchor="middle", italic=True)
    arrow(svg, 380, y + 86, y + 112)
    y += 112
    box(svg, 24, y, 712, 46, fill="#eaf2fc")
    svg.text(40, y + 20, "Bins", size=13, weight=600)
    svg.text(40, y + 36, "bins.tsv and one FASTA per bin and sample (bins/<sample>_<bin>.fa), "
             "ready for CheckM2 or GTDB-Tk", size=12, color=TEXT2)  # fmt: skip
    y += 46
    svg.parts.append(
        f'<text x="736" y="{y + 26:.1f}" font-size="11" fill="{TEXT2}" text-anchor="end">'
        f'The name: <tspan fill="{OURS}" font-weight="600">C</tspan>ontrastive '
        f'<tspan fill="{OURS}" font-weight="600">L</tspan>earning, '
        f'<tspan fill="{OURS}" font-weight="600">OVE</tspan>rlap-linked co-assembly and '
        f'<tspan fill="{OURS}" font-weight="600">R</tspan>ecruitment</text>'
    )
    svg.height = int(y + 40)
    return svg


CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def render_png(svg_path: Path, width: int, height: int) -> None:
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or CHROME
    png = svg_path.with_suffix(".png")
    subprocess.run(
        [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
         "--force-device-scale-factor=2", f"--window-size={width},{height}",
         f"--screenshot={png}", svg_path.as_uri()],
        check=True, capture_output=True,
    )  # fmt: skip


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--png", action="store_true", help="also render PNGs (headless Chrome)")
    args = parser.parse_args()
    runs = load_runs()
    figures = {
        "architecture": (architecture, "How CloverBin works"),
        "recovery": (recovery, "Near-complete genomes recovered"),
        "quality": (quality, "Bin quality on the six held-out people"),
        "runtime": (runtime, "Binning time and memory on the six held-out people"),
        "modes": (modes, "CloverBin's options on the development cohort"),
    }
    for name, (draw, title) in figures.items():
        svg = draw(runs)
        path = OUT / f"{name}.svg"
        svg.save(path, title)
        if args.png:
            render_png(path, svg.width, svg.height)
        print(f"{path.relative_to(ROOT)} ({svg.width}x{svg.height})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
