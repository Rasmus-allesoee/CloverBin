"""The live display and the final summary, drawn with rich.

`Screen` draws a `cloverbin.progress.Reporter` ten times a second while a run works: the
steps as a checklist, the running step's bar with what it is doing, and at the bottom the bins
found so far and a row of clovers that open one by one as the whole run advances. It only reads
the reporter's state. The window's title shows the share done, for a run in another tab.

Some steps have a picture of their own (`PICTURES`), drawn from what `Stage.detail` returns:
- `networks`: every sample's networks filling up as they train, and the falling loss;
- `coverage`: how deep each sample's reads cover every sample's contigs, as the reads land;
- `groupings`: the ways the contigs were grouped so far, and how many genome-size groups each
  found.

`print_summary` prints a finished run's result (`cloverbin.summary`) for people, `print_map` a
finished mapping's (`cloverbin.mapping`) and `say` the one line of a short command. Colours
follow the terminal: none when the output is not one, or with NO_COLOR set.
"""

from __future__ import annotations

import math
import os
import textwrap
import time
from bisect import bisect_right
from collections.abc import Mapping, Sequence
from typing import TextIO

from rich.console import Console, ConsoleDimensions, Group
from rich.live import Live
from rich.table import Table
from rich.text import Text

from cloverbin import __version__
from cloverbin.progress import Reporter, Stage, bases, clock, count, rough

# From deep to light green; mid-tones, readable on dark and light terminals.
DEEP, LIGHT = (0, 128, 96), (124, 190, 60)
GREEN, SOFT, WARN, BAD = "#2ea05a", "#7cbe3c", "#c98a1b", "#d0453e"
OPENING = "·✢✣✤"  # a clover opening
SPIN = "✢✣✤✤✣✢·"
BLOCKS = "▁▂▃▄▅▆▇█"
DEPTHS = (0.1, 0.3, 1, 3, 10, 30, 100)  # where a depth's block gets higher: shallow to deep samples
MAX_WIDTH = 100
TITLE = 21  # width of the step titles' column


def _mix(a, b, t: float) -> tuple[int, int, int]:
    t = min(1.0, max(0.0, t))
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b, strict=True))


def _hex(rgb) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def bar(share: float, width: int, now: float) -> Text:
    """A bar in half-cell steps, deep to light green, with a glint running along it."""
    out = Text()
    halves = round(min(1.0, max(0.0, share)) * width * 2)
    glint = (now * 22) % (width + 24) - 6
    for i in range(width):
        if 2 * i + 2 <= halves or 2 * i + 1 == halves:
            colour = _mix(DEEP, LIGHT, i / max(1, width - 1))
            near = max(0.0, 1 - abs(i - glint) / 4)
            colour = _mix(colour, (225, 250, 190), 0.75 * near)
            out.append("━" if 2 * i + 2 <= halves else "╸", _hex(colour))
        else:
            out.append("─", "bright_black")
    return out


def sweep(width: int, now: float) -> Text:
    """A bar for work of unknown length: a glow that wanders from end to end."""
    out = Text()
    span = max(1, width - 1)
    place = abs((now * 0.45) % 2 - 1) * span
    for i in range(width):
        near = max(0.0, 1 - abs(i - place) / 7)
        if near > 0:
            out.append("━", _hex(_mix((90, 110, 95), LIGHT, near)))
        else:
            out.append("─", "bright_black")
    return out


def field_of_clovers(share: float, cells: int, now: float) -> Text:
    """The whole run: clovers opening from left to right."""
    out = Text()
    grown = min(1.0, max(0.0, share)) * cells
    for i in range(cells):
        opened = min(1.0, max(0.0, grown - i))
        glyph = OPENING[min(3, int(opened * 4))] if opened < 1 else "✤"
        if opened <= 0:
            out.append("·", "bright_black")
        elif opened < 1:  # the one opening now breathes
            pulse = 0.5 + 0.5 * abs((now * 1.2) % 2 - 1)
            out.append(glyph, "bold " + _hex(_mix(DEEP, (190, 240, 120), pulse)))
        else:
            out.append(glyph, _hex(_mix(DEEP, LIGHT, i / max(1, cells - 1))))
        if i + 1 < cells:
            out.append(" ")
    return out


def sparkline(values: list[float]) -> str:
    """Values as a line of blocks, lowest to highest."""
    if not values:
        return ""
    low, high = min(values), max(values)
    span = (high - low) or 1.0
    return "".join(BLOCKS[min(7, int((v - low) / span * 7.999))] for v in values)


def networks(detail: dict, width: int) -> list[Text]:
    """Every sample's networks filling up as they train, and the falling loss."""
    lines = []
    cells = detail.get("cells", [])
    strip = Text()
    for k, (name, shares) in enumerate(cells):
        blocks = Text()
        for s in shares:
            glyph = "·" if s <= 0 else BLOCKS[min(7, int(s * 7.999))]
            style = "bright_black" if s <= 0 else _hex(_mix(DEEP, LIGHT, s))
            blocks.append(glyph, style)
        cell = Text(name[:12] + " ", "default") + blocks
        rest = len(cells) - k
        room = width - strip.cell_len - (0 if rest == 1 else len(f"  +{rest} more"))
        if strip.cell_len and cell.cell_len + 2 > room:
            strip.append(f"  +{rest} more", "bright_black")
            break
        if strip.cell_len:
            strip.append("  ")
        strip.append_text(cell)
    if strip.cell_len:
        lines.append(strip)
    loss = detail.get("loss", [])
    if len(loss) >= 2:
        lines.append(Text.assemble(
            ("training loss ", "bright_black"), (sparkline(loss), GREEN),
            (f"  {loss[0]:.2f} → {loss[-1]:.2f}", "bright_black"),
        ))  # fmt: skip
    return lines


def _height(level: float) -> tuple[str, str]:
    """A block of height `level` (0 to 1) and its colour."""
    return BLOCKS[min(7, int(level * 7.999))], _hex(_mix(DEEP, LIGHT, level))


def depth_block(depth: float) -> tuple[str, str]:
    """A depth as a block, one step higher each time it triples (`DEPTHS`)."""
    return ("·", "bright_black") if depth < 0.01 else _height(bisect_right(DEPTHS, depth) / 7)


def coverage(detail: dict, width: int, rows: int = 6) -> list[Text]:
    """A row for each sample's reads, a group of cells for each sample's contigs."""
    shown = detail["rows"][-rows:]
    if not shown:
        return []
    names, per = detail["assemblies"], detail["per"]
    label = max(5, min(12, max(len(r["sample"]) for r in shown)))
    head = Text(f"{'reads':<{label}}  ", "bright_black")
    cells = len(shown[0]["depth"])
    if per >= 3:
        for name in names:
            title = f"{name} contigs" if len(names) > 1 and len(name) + 8 <= per else name
            head.append(f"{title[:per]:<{per}} ", "bright_black")
    else:
        what = "a cell for each sample" if per or cells == len(names) else "all samples in order"
        title = f"contigs, {what}"
        wide = cells + (len(names) if per else 1)
        head.append(f"{title[:wide]:<{wide}}", "bright_black")
    lines = [head.append(" mapped", "bright_black")]
    if len(detail["rows"]) > len(shown):
        lines.append(Text(f"+{len(detail['rows']) - len(shown)} samples mapped", "bright_black"))
    for r in shown:
        line = Text(f"{r['sample'][:label]:<{label}}  ", "default")
        for i, depth in enumerate(r["depth"]):
            line.append(*depth_block(depth))
            if per and (i + 1) % per == 0:
                line.append(" ")
        line.append("" if per else " ")
        mapped = r["mapped"]
        text = "" if mapped is None else ">99%" if 0.99 < mapped < 1 else f"{mapped:.0%}"
        lines.append(line.append(f" {text}", "bold" if not r["done"] else "default"))
    key = Text(f"{'depth':<{label}}  ", "bright_black")
    steps = ((0.0, "none"), (0.05, "under 0.1×"), (1, "1×"), (10, "10×"), (100, "100×"))
    for depth, words in steps:
        key.append(*depth_block(depth)).append(f" {words}  ", "bright_black")
    return [*lines, key]


def groupings(detail: dict, width: int) -> list[Text]:
    """A block for each finished clustering: from the fewest genome-size clusters to the most."""
    lines = []
    rows = detail["rows"]
    counts = [k for _, found in rows for k in found if k >= 0]
    least, most = min(counts, default=0), max(counts, default=0)
    label = max((len(name) for name, _ in rows), default=0)
    room = max(1, width - label - 2)
    for name, found in rows:
        line = Text(f"{name:<{label}}  ")
        step = max(1, math.ceil(len(found) / room))
        for i in range(0, len(found), step):
            k = max(found[i : i + step])
            level = (k - least) / (most - least) if most > least else 1.0
            line.append(*(("·", "bright_black") if k < 0 else _height(level)))
        lines.append(line)
    if most > 0:
        lines.append(Text(f"a block for each way to group the contigs: {least:,} to {most:,} "
                          "genome-size groups", "bright_black"))  # fmt: skip
    return lines


PICTURES = {"networks": networks, "coverage": coverage, "groupings": groupings}


class _Terminal(Console):
    """A console as large as the terminal it writes to (rich asks stdin, stdout and stderr)."""

    @property
    def size(self) -> ConsoleDimensions:
        try:
            columns, lines = os.get_terminal_size(self.file.fileno())
        except (OSError, ValueError):
            return super().size
        return ConsoleDimensions(columns or 80, lines or 25)


class Screen:
    """The live display of one run (`start`, `stop`)."""

    def __init__(self, reporter: Reporter, stream: TextIO):
        self.reporter = reporter
        self.final = False
        self.console = _Terminal(file=stream, highlight=False)
        self.live = Live(self, console=self.console, refresh_per_second=10,
                         transient=reporter.brief,
                         redirect_stdout=False, redirect_stderr=False)  # fmt: skip

    def start(self) -> None:
        self.live.start()

    def stop(self) -> None:
        self.final = True  # the last picture stays: all steps, however short the window
        self.live.stop()
        self.console.set_window_title("")  # the terminal's own title again

    def name_window(self) -> None:
        """The share done and the running step as the window's title (a no-op off a terminal)."""
        now = self.reporter.running
        what = now.title if now else "CloverBin"
        self.console.set_window_title(f"✤ {self.reporter.share():.0%} {what}")

    def __rich__(self) -> Group:
        return self.frame(self.console.width, self.console.height)

    def frame(self, width: int, height: int, now: float | None = None) -> Group:
        """One picture of the run, at most `height` - 1 lines."""
        now = time.perf_counter() if now is None else now
        width = min(width, MAX_WIDTH) - 1
        stages = self.reporter.stages
        body: list[Text] = []
        if self.reporter.brief:
            now_running = self.reporter.running
            return Group(*(self._step(now_running, width, now) if now_running else []))
        for st in stages:
            body += self._step(st, width, now)
        if not stages:
            body = [
                Text(
                    f" {SPIN[int(now * 7) % len(SPIN)]}  Starting: loading libraries",
                    "bold " + SOFT,
                )
            ]
        head, foot = self._head(width), self._foot(width, now)
        warnings = [line for w in self.reporter.warnings for line in self._warning(w, width)]
        lines = [Text(), head, *warnings, Text(), *body, Text(), *foot]
        if (
            len(lines) > height - 1 and not self.final
        ):  # a short window: only the running step and the foot
            finished = sum(s.state == "done" for s in stages)
            waiting = sum(s.state == "waiting" for s in stages)
            busy = [x for s in stages if s.state in ("running", "failed")
                    for x in self._step(s, width, now)]  # fmt: skip
            lines = [head, Text(f" {finished} steps done, {waiting} to come", "bright_black"),
                     *busy, *foot]  # fmt: skip
            lines = lines[: max(1, height - 1)]
        for line in lines:
            line.no_wrap = True
            line.truncate(width, overflow="ellipsis")
        return Group(*lines)

    def _head(self, width: int) -> Text:
        head = Text.assemble(
            (" ✤ ", "bold " + GREEN), ("CloverBin", "bold"), (f" {__version__}", "bright_black")
        )
        if self.reporter.facts:
            head.append(f"   {self.reporter.facts}", "bright_black")
        return head

    def _warning(self, text: str, width: int) -> list[Text]:
        wrapped = textwrap.wrap(text, max(20, width - 4))
        return [Text.assemble((" ! " if i == 0 else "   ", "bold " + WARN), " ", part)
                for i, part in enumerate(wrapped)]  # fmt: skip

    def _found(self, now: float) -> list[Text]:
        """The bins so far, and for a few seconds how the last step changed them."""
        tallies = self.reporter.tallies
        if not tallies or (self.final and not self.reporter.failed):  # the summary follows
            return []
        when, tiers = tallies[-1]
        before = tallies[-2][1] if len(tallies) > 1 else {}
        n = sum(tiers.values())
        line = Text.assemble((f" {count(n, 'bin')}", "bold"),
                             (" so far", "bright_black"))  # fmt: skip
        for tier, k in tiers.items():
            line.append("   ✤ ", TIER_STYLE[tier]).append(f"{k:,} {tier}")
            change = k - before.get(tier, 0)
            if before and change and now - when < 4 and not self.final:
                line.append(f" {change:+,}", "bold " + (SOFT if change > 0 else WARN))
        return [line]

    def _foot(self, width: int, now: float) -> list[Text]:
        r = self.reporter
        share = r.share()
        cells = min(24, max(6, (width - 48) // 2))
        line = Text(" ") + field_of_clovers(share, cells, now)
        line.append(f"  {share:4.0%}", "bold")
        line.append(f"  {clock(now - r.started)}", "bright_black")
        left = None if self.final else r.seconds_left()
        if left is not None:
            line.append(f" · roughly {rough(left)} left", "bright_black")
        return [*self._found(now), line]

    def _step(self, st: Stage, width: int, now: float) -> list[Text]:
        if st.state == "waiting":
            return [Text(f" ·  {st.title}", "bright_black")]
        if st.state in ("done", "failed"):
            good = st.state == "done"
            fresh = now - (st.started + st.seconds) < 1.0  # a finished step lights up briefly
            line = Text()
            line.append(" ✔  " if good else " ✖  ", "bold " + (SOFT if fresh else GREEN)
                        if good else "bold " + BAD)  # fmt: skip
            line.append(f"{st.title:<{TITLE}}", "bold" if fresh else "default")
            line.append(st.result if good else "stopped here", "bold" if fresh else "default")
            took = clock(st.seconds)
            line.truncate(width - len(took) - 2, overflow="ellipsis")
            line.append(" " * (width - line.cell_len - len(took)))
            return [line.append(took, "bright_black")]
        share = st.share()
        spin = SPIN[int(now * 7) % len(SPIN)]
        line = Text.assemble((f" {spin}  ", "bold " + SOFT))
        line.append(f"{st.title:<{TITLE}}", "bold default")
        took = clock(now - st.started)
        room = max(8, width - line.cell_len - 7 - len(took) - 1)
        line.append_text(sweep(room, now) if share is None else bar(share, room, now))
        line.append("       " if share is None else f"  {share:4.0%} ", "bold default")
        line.append(" " * max(0, width - line.cell_len - len(took)))
        line.append(took, "bright_black")
        lines = [line]
        indent = " " * (4 + TITLE)
        inner = st.phase
        note = f"{inner.title}: {inner.text or inner.about}" if inner else (st.text or st.about)
        lines.append(Text(indent + note, "bright_black"))
        read = (inner or st)._detail
        if read is not None:
            detail = read()
            for extra in PICTURES[detail["kind"]](detail, width - len(indent)):
                lines.append(Text(indent) + extra)
        return lines


# --- results -------------------------------------------------------------------------------

TIER_STYLE = {"near-complete": GREEN, "medium": WARN, "low": "bright_black"}
MAX_ROWS = 20  # samples listed in the summary; bin_info.tsv has them all
MAX_BINS = 40  # bins listed by `cloverbin show`


def _console(stream: TextIO | None = None, width: int | None = None) -> Console:
    console = Console(file=stream, highlight=False, width=width)
    if not console.is_terminal and width is None:
        console = Console(file=stream, highlight=False, width=MAX_WIDTH, no_color=True)
    return console


def say(text: str, seconds: float | None = None, stream: TextIO | None = None) -> None:
    """The one line of a short command that worked."""
    line = Text.assemble((" ✔ ", "bold " + GREEN), " ", text)
    if seconds is not None:
        line.append(f"   {clock(seconds)}", "bright_black")
    _console(stream).print(line, soft_wrap=True)


def print_summary(summary: dict, stream: TextIO | None = None, width: int | None = None,
                  bin_rows: Sequence[Mapping] = ()) -> None:  # fmt: skip
    """Print a finished run's summary (`cloverbin.summary.summarise`), and the bins one by one
    if their rows of `bin_info.tsv` are given (as text)."""
    console = _console(stream, width)
    out = console.print
    n = summary["bins"]
    samples = summary["samples"]
    out()
    out(_headline(f"{count(n, 'bin')} from {count(len(samples), 'sample')}", summary["seconds"]))
    if n and summary["quality"] is not None:
        out()
        limits = {
            "near-complete": ("Near-complete", ">90% complete, <5% contaminated"),
            "medium": ("Medium quality", ">50% complete, <10% contaminated"),
            "low": ("Low quality", "the rest"),
        }
        longest = 24 if console.width >= 84 else 8
        each = math.ceil(n / longest)  # bins to a clover
        for tier, (name, rule) in limits.items():
            k = summary["quality"][tier]
            line = Text.assemble((f"   {k:>5,}  ", "bold"))
            line.append(f"{name:<15}", TIER_STYLE[tier])
            line.append("✤" * math.ceil(k / each), TIER_STYLE[tier])
            line.append(" " * (10 + 15 + longest + 1 - line.cell_len))
            out(line.append(f"  {rule}", "bright_black"))
        if each > 1:
            out(Text(" " * 25 + f"✤ stands for {each} bins", "bright_black"))
    if n or len(samples) > 1:
        out()
        out(_samples_table(summary))
    if bin_rows:
        out()
        out(_bins_table(bin_rows))
    _ending(out, summary)


def _headline(text: str, seconds: float) -> Text:
    return Text.assemble((" ✤ ", "bold " + GREEN), (text, "bold"),
                         (f"   in {clock(seconds)}", "bright_black"))  # fmt: skip


def _ending(out, summary: Mapping) -> None:
    """What every summary ends with: notes, files, and the next command."""
    if summary["notes"]:
        out()
        for note in summary["notes"]:
            grid = Table.grid(padding=0)
            grid.add_column(width=3, no_wrap=True)
            grid.add_column()
            grid.add_row(Text(" ! ", "bold " + WARN), Text(note))
            out(grid)
    out()
    out(Text(" Files", "bold"))
    files = Table.grid(padding=(0, 2))
    files.add_column(no_wrap=True)
    files.add_column(style="bright_black")
    for path, what in summary["outputs"].items():
        files.add_row(Text("   " + path), what)
    out(files)
    if summary["next"]:
        out()
        out(Text(f" Next: {summary['next']['why']}", "bold"))
        out(Text("   " + summary["next"]["command"], GREEN), soft_wrap=True)
    out()


def _percent(share: float) -> str:
    """Never rounds up to all of it: 99.8% is ">99%"."""
    return ">99%" if 0.99 < share < 1 else f"{share:.0%}"


def _table(*columns: tuple[str, str]) -> Table:
    table = Table(box=None, padding=(0, 2), header_style="bright_black", pad_edge=False)
    for name, justify in columns:
        table.add_column(name, justify=justify, no_wrap=True)
    return table


def _more(table: Table, n: int, what: str) -> Table:
    if n > 0:
        table.add_row(f"   +{n:,} more {what}", style="bright_black")
    return table


def _samples_table(summary: dict) -> Table:
    rated = summary["quality"] is not None
    tiers = ("Near-complete", "Medium", "Low") if rated else ()
    table = _table(("   Sample", "left"), *((x, "right") for x in ("Bins", *tiers)),
                   ("Assembled", "right"), ("In bins", "right"))  # fmt: skip
    rows = summary["samples"]
    for row in rows[:MAX_ROWS]:
        cells = ["   " + (row["sample"] or "all contigs"), f"{row['bins']:,}"]
        if rated:
            cells += [f"{row[t]:,}" for t in ("near-complete", "medium", "low")]
        share = row["bp_binned"] / row["bp"] if row["bp"] else 0.0
        table.add_row(*cells, bases(row["bp"]), _percent(share))
    return _more(table, len(rows) - MAX_ROWS, "samples")


def _meter(share: float, width: int = 10, style: str = GREEN) -> Text:
    full = round(min(1.0, max(0.0, share)) * width)
    return Text("━" * full, style).append("─" * (width - full), "bright_black")


def print_map(summary: dict, stream: TextIO | None = None, width: int | None = None) -> None:
    """Print a finished mapping's summary (`cloverbin.mapping.map_reads`)."""
    out = _console(stream, width).print
    rows = summary["samples"]
    out()
    out(_headline(f"{count(len(rows), 'sample')} mapped to {count(summary['contigs'], 'contig')}",
                  summary["seconds"]))  # fmt: skip
    out()
    several = any(r["closest"] for r in rows)
    owned = any(r["own_share"] is not None for r in rows)
    unit = "Read pairs" if all(r["paired"] for r in rows) else "Reads"
    table = _table(("   Sample", "left"), (unit, "right"), ("Mapped", "left"),
                   ("Depth of its contigs" if owned else "Mean depth", "right"),
                   *([("Shares most with", "left")] if several else []))  # fmt: skip
    for r in rows[:MAX_ROWS]:
        style = GREEN if r["mapped"] >= 0.5 else WARN
        cells = ["   " + r["sample"], f"{r['reads']:,}",
                 _meter(r["mapped"], style=style).append(f" {_percent(r['mapped'])}", "default"),
                 "none" if r["depth"] is None else f"{r['depth']:.1f}×"]  # fmt: skip
        if several and r["closest"]:
            cells.append(f"{r['closest']}: {_percent(r['closest_share'])} of the mapped reads")
        table.add_row(*cells)
    out(_more(table, len(rows) - MAX_ROWS, "samples"))
    _ending(out, summary)


def _bins_table(rows: Sequence[Mapping]) -> Table:
    """The bins one by one, best first."""
    table = _table(("   Bin", "left"), ("Complete", "left"), ("Contaminated", "right"),
                   ("Size", "right"), ("Contigs", "right"), ("N50", "right"),
                   ("From", "left"))  # fmt: skip
    for r in rows[:MAX_BINS]:
        tier = r["quality"]
        rated = bool(tier)
        complete = Text("?")
        if rated:
            complete = _meter(float(r["completeness"]) / 100, style=TIER_STYLE[tier])
            complete.append(f" {float(r['completeness']):.0f}%", "default")
        origin = "co-assembly" if r["origin"] == "co-assembly" else "its sample"
        table.add_row(
            Text.assemble((" ✤ ", TIER_STYLE.get(tier, "default")), r["bin_id"]), complete,
            f"{float(r['contamination']):.1f}%" if rated else "?", bases(int(r["size_bp"])),
            f"{int(r['contigs']):,}", bases(int(r["n50"])),
            origin + (", reassembled" if r["reassembled"] == "yes" else ""),
        )  # fmt: skip
    return _more(table, len(rows) - MAX_BINS, "bins, all in bin_info.tsv")
