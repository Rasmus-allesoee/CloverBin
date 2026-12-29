"""The live display and the final summary, drawn with rich.

`Screen` draws a `cloverbin.progress.Reporter` ten times a second while a run works: the
steps as a checklist, the running step's bar with what it is doing, and at the bottom a row of
clovers that open one by one as the whole run advances. It only reads the reporter's state.

`print_summary` prints a finished run's result (`cloverbin.summary`) for people. Colours follow
the terminal: none when the output is not one, or with NO_COLOR set.
"""

from __future__ import annotations

import os
import time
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
    """The training's detail: every sample's networks filling up, and the falling loss."""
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
        self.live = Live(self, console=self.console, refresh_per_second=10, transient=False,
                         redirect_stdout=False, redirect_stderr=False)  # fmt: skip

    def start(self) -> None:
        self.live.start()

    def stop(self) -> None:
        self.final = True  # the last picture stays: all steps, however short the window
        self.live.stop()

    def __rich__(self) -> Group:
        return self.frame(self.console.width, self.console.height)

    def frame(self, width: int, height: int, now: float | None = None) -> Group:
        """One picture of the run, at most `height` - 1 lines."""
        now = time.perf_counter() if now is None else now
        width = min(width, MAX_WIDTH) - 1
        stages = self.reporter.stages
        body: list[Text] = []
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
        lines = [Text(), head, Text(), *body, Text(), *foot]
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

    def _foot(self, width: int, now: float) -> list[Text]:
        r = self.reporter
        share = r.share()
        cells = min(24, max(6, (width - 48) // 2))
        line = Text(" ") + field_of_clovers(share, cells, now)
        line.append(f"  {share:4.0%}", "bold")
        line.append(f"  {clock(now - r.started)}", "bright_black")
        left = r.seconds_left()
        if left is not None:
            line.append(f" · roughly {rough(left)} left", "bright_black")
        return [line]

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
        if st._detail is not None:
            for extra in networks(st._detail(), width - len(indent)):
                lines.append(Text(indent) + extra)
        return lines


# --- the final summary ---------------------------------------------------------------------

TIER_STYLE = {"near-complete": GREEN, "medium": WARN, "low": "bright_black"}
MAX_ROWS = 20  # samples listed in the summary; bin_info.tsv has them all


def print_summary(summary: dict, stream: TextIO | None = None, width: int | None = None) -> None:
    """Print a finished run's summary (`cloverbin.summary.summarise`)."""
    console = Console(file=stream, highlight=False, width=width)
    if not console.is_terminal and width is None:
        console = Console(file=stream, highlight=False, width=MAX_WIDTH, no_color=True)
    out = console.print
    n = summary["bins"]
    samples = summary["samples"]
    head = Text.assemble((" ✤ ", "bold " + GREEN), (count(n, "bin"), "bold"),
                         (f" from {count(len(samples), 'sample')}", "bold"),
                         (f"   in {clock(summary['seconds'])}", "bright_black"))  # fmt: skip
    longest = 24 if console.width >= 84 else 8
    out()
    out(head)
    if n and summary["quality"] is not None:
        out()
        limits = {
            "near-complete": ("Near-complete", ">90% complete, <5% contaminated"),
            "medium": ("Medium quality", ">50% complete, <10% contaminated"),
            "low": ("Low quality", "the rest"),
        }
        for tier, (name, rule) in limits.items():
            k = summary["quality"][tier]
            line = Text.assemble((f"   {k:>5,}  ", "bold"))
            line.append(f"{name:<15}", TIER_STYLE[tier])
            line.append("━" * (max(1, round(longest * k / n)) if k else 0), TIER_STYLE[tier])
            line.append(" " * (10 + 15 + longest - line.cell_len))
            out(line.append(f"  {rule}", "bright_black"))
    if n or len(samples) > 1:
        out()
        out(_samples_table(summary))
    if summary["notes"]:
        out()
        for note in summary["notes"]:
            line = Text(" ! ", "bold " + WARN)
            grid = Table.grid(padding=0)
            grid.add_column(width=3, no_wrap=True)
            grid.add_column()
            grid.add_row(line, Text(note))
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


def _samples_table(summary: dict) -> Table:
    rated = summary["quality"] is not None
    table = Table(box=None, padding=(0, 2), header_style="bright_black", pad_edge=False)
    table.add_column("   Sample", no_wrap=True)
    table.add_column("Bins", justify="right")
    if rated:
        for name in ("Near-complete", "Medium", "Low"):
            table.add_column(name, justify="right")
    table.add_column("Assembled", justify="right")
    table.add_column("In bins", justify="right")
    rows = summary["samples"]
    for row in rows[:MAX_ROWS]:
        cells = ["   " + (row["sample"] or "all contigs"), f"{row['bins']:,}"]
        if rated:
            cells += [f"{row[t]:,}" for t in ("near-complete", "medium", "low")]
        share = row["bp_binned"] / row["bp"] if row["bp"] else 0.0
        # Never round up to all of it: 99.8% is ">99%".
        part = ">99%" if 0.99 < share < 1 else f"{share:.0%}"
        table.add_row(*cells, bases(row["bp"]), part)
    if len(rows) > MAX_ROWS:
        table.add_row(f"   +{len(rows) - MAX_ROWS} more samples", style="bright_black")
    return table
