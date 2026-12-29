"""What a run tells its user while it works: a live display, plain lines, and a log file.

Purpose. The pipeline reports its steps here and never prints. Without a reporter (the
default, as in the benchmark harness and in library use) every call is a cheap no-op, so
reporting can never change a result.

Pipeline side (module functions, safe from worker threads):
- `with stage(key) as st:` marks one step of the plan. `st.total(n)` says how much work it
  has, `st.advance(k)` how much is done, `st.watch(f)` adds what `f()` returns to that (worker
  processes count in shared memory; None ends it), `st.note(text)` says what is happening,
  `st.done(text)` what came out, `st.skip()` that nothing had to be computed (a cache hit).
  Long code uses `st = begin(key)` and `st.end(result)` instead of `with`.
  A stage opened inside another is a phase of it: it fills its share of the outer bar, and
  its own result is only logged.
- `plan({key: weight})` declares the steps up front, so that the display can show what is to come.
- `tally(count)` gives the bins found so far per quality tier, `warn(text)` something the user
  should know now rather than at the end; both stay on the display and go to the log.

Display side (`Reporter`, started by the CLI):
- `live`: an animated checklist on a terminal, drawn on stderr with rich;
- `plain`: dated lines on stderr, for logs, pipes, job schedulers and AI agents: each step's
  start and result, and its progress at most every tenth of the step, 15 s apart, with a sign
  of life every 5 minutes;
- `off`: nothing on stderr.
In every mode the plain lines also go to the log file (`cloverbin.log` in the run folder), and
with the live display so does whatever libraries and tools write to stderr.

The overall bar weighs each step by its typical share of a run's time (`WEIGHTS`, from the
logged benchmark runs of E078), so it moves with time rather than with the number of steps.

The time left adds up what is still to come: the running step by its own pace, a phase that
repeats an earlier step by that step's time (`REPEATS`), and the rest by its weight and the
run's pace so far. It is shown only from `ETA_FROM` on, rounded, and called rough.
"""

from __future__ import annotations

import os
import sys
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TextIO

# Step -> (title, typical share of a run's time in percent, what it does in plain words).
STEPS: dict[str, tuple[str, float, str]] = {
    "read": ("Read contigs", 0.5, "Reading the assembly"),
    "genes": ("Find genes", 4, "Predicting every gene on the contigs"),
    "markers": ("Find marker genes", 6, "Genes every genome has once tell how complete a bin is"),
    "features": ("Learn embeddings", 50,
                 "Neural networks learn which contigs look like one genome"),
    "profile": ("Profile contigs", 1, "Measuring each contig's composition and depth"),
    "cluster": ("Cluster contigs", 20,
                "Grouping similar contigs in many ways, to get many candidate bins"),
    "select": ("Choose best bins", 2, "Keeping the most complete and pure candidates"),
    "recruit": ("Recruit contigs", 4, "Finding a home for contigs the bins left out"),
    "link": ("Link samples", 2.5, "Joining contigs of different samples where they overlap"),
    "pooled": ("Bin linked contigs", 11, "Binning again with evidence from all samples"),
    "taxonomy": ("Refine by taxonomy", 1, "Splitting mixed bins and recruiting by species"),
    "reassemble": ("Reassemble bins", 85, "Rebuilding each bin from its own reads with SPAdes"),
    "write": ("Write results", 1, "Writing the bins and the run's record"),
    # cloverbin map, contigs and refs (cloverbin.mapping sets its weights from the input's size)
    "check": ("Check input", 1, "Reading the contigs and the first reads of every sample"),
    "index": ("Index contigs", 4, "Building strobealign's index of all contigs"),
    "map": ("Map reads", 90, "Finding where every read fits on the contigs"),
    "merge": ("Merge depth", 1, "Joining the samples' depth into one table"),
    "join": ("Join assemblies", 1, "Writing every sample's contigs to one file"),
    "download": ("Download markers", 1, "Fetching the marker gene profiles"),
}  # fmt: skip
WEIGHTS = {key: weight for key, (_, weight, _) in STEPS.items()}
# The phases of the co-assembly step and their typical shares of its time (the same runs).
POOLED_WEIGHTS = {"genes": 2, "markers": 3, "profile": 1, "cluster": 6, "select": 0.3,
                  "recruit": 2.5}  # fmt: skip
# The co-assembly step does these steps again on its own contigs: how long that takes, against
# the first time (typical of the logged runs; about 0.4 to 1 for genes and markers, which follow
# how many bases the linked contigs have).
REPEATS = {"genes": 0.7, "markers": 0.7, "cluster": 0.35, "select": 0.25, "recruit": 0.7}
OWN_PACE_FROM = 0.1  # share of a step done before its own pace tells when it ends
ETA_FROM = 0.3  # share of the run done before a time left is shown (the networks half trained)


def clock(seconds: float) -> str:
    """A duration for people: <0.1s, 0.4s, 42s, 2m 19s, 1h 05m."""
    if seconds < 0.1:
        return "<0.1s"
    if seconds < 9.95:
        return f"{seconds:.1f}s"
    s = int(round(seconds))
    if s < 60:
        return f"{s}s"
    if s < 3600:
        return f"{s // 60}m {s % 60:02d}s"
    m = int(round(seconds / 60))
    return f"{m // 60}h {m % 60:02d}m"


def rough(seconds: float) -> str:
    """A rough duration: to 10 s under two minutes, then minutes, 5 minutes, half hours."""
    if seconds < 120:
        return f"{max(10, round(seconds / 10) * 10)} s"
    minutes = seconds / 60
    if minutes < 20:
        return f"{round(minutes)} min"
    if minutes < 90:
        return f"{round(minutes / 5) * 5} min"
    return f"{round(minutes / 30) / 2:g} h"


def bases(bp: float) -> str:
    """Base pairs for people: 850 bp, 12.3 kb, 14.7 Mb, 3.2 Gb."""
    for unit, size in (("Gb", 1e9), ("Mb", 1e6), ("kb", 1e3)):
        if bp >= size:
            return f"{bp / size:.1f} {unit}"
    return f"{int(bp)} bp"


def count(n: int, one: str, many: str | None = None) -> str:
    """`1 bin`, `14,601 bins`."""
    return f"{n:,} {one if n == 1 else many or one + 's'}"


class NullStage:
    """The stage given out without a reporter: it ignores everything."""

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def total(self, n: float) -> None: ...

    def advance(self, k: float = 1) -> None: ...

    def watch(self, read: Callable[[], float] | None) -> None: ...

    def note(self, text: str) -> None: ...

    def detail(self, read: Callable[[], dict] | None) -> None: ...

    def done(self, text: str) -> None: ...

    def skip(self) -> None: ...

    def end(self, text: str = "") -> None: ...

    def phases(self, weights: Mapping[str, float]) -> None: ...


@dataclass
class Stage(NullStage):
    """One step of a run, or a phase of one."""

    reporter: Reporter
    key: str
    title: str
    weight: float
    about: str = ""
    state: str = "waiting"  # waiting, running, done, failed
    started: float = 0.0
    seconds: float = 0.0
    result: str = ""
    text: str = ""
    parent: Stage | None = None
    phase: Stage | None = None  # the phase running now
    phases_done: float = 0.0  # weights of the finished phases
    phase_weights: float = 0.0  # weights of all phases, if known (`phases`)
    finished: set = field(default_factory=set)  # the phases done
    _total: float = 0.0
    _count: float = 0.0
    _read: Callable[[], float] | None = None
    _detail: Callable[[], dict] | None = None
    _phase_weight: dict = field(default_factory=dict)
    _logged: float = 0.0  # the share at the last progress line
    _logged_at: float = 0.0
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def __enter__(self) -> Stage:
        self.state, self.started = "running", time.perf_counter()
        self._logged_at = self.started
        self.reporter.opened(self)
        return self

    def __exit__(self, kind, exc, tb) -> bool:
        self.seconds = time.perf_counter() - self.started
        self.state = "done" if kind is None else "failed"
        self.reporter.closed(self)
        return False

    def total(self, n: float) -> None:
        self._total, self._count, self._read = float(n), 0.0, None

    def advance(self, k: float = 1) -> None:
        with self._lock:
            self._count += k

    def watch(self, read: Callable[[], float] | None) -> None:
        self._read = read

    def note(self, text: str) -> None:
        self.text = text

    def detail(self, read: Callable[[], dict] | None) -> None:
        """What the display draws under the step: `read()` gives a picture's `kind` and data
        (`cloverbin.screen.PICTURES`)."""
        self._detail = read

    def done(self, text: str) -> None:
        self.result = text

    def skip(self) -> None:
        self.weight = 0.0

    def end(self, text: str = "") -> None:
        if text:
            self.result = text
        self.__exit__(None, None, None)

    def phases(self, weights: Mapping[str, float]) -> None:
        self.phase_weights = sum(weights.values())
        self._phase_weight = dict(weights)

    def share(self) -> float | None:
        """The share of this step that is done, 0 to 1; None if it cannot tell."""
        if self.state == "done":
            return 1.0
        if self.phase_weights:
            now = 0.0
            if self.phase is not None:
                now = self.phase.weight * (self.phase.share() or 0.0)
            return min(1.0, (self.phases_done + now) / self.phase_weights)
        if self._total > 0:
            read = self._read
            return min(1.0, (self._count + (float(read()) if read else 0.0)) / self._total)
        return None


class Reporter:
    """The run's steps, their log file and their display (see the module docstring)."""

    def __init__(self, mode: str = "off", log: str | Path | None = None,
                 stream: TextIO | None = None, eta_from: float = ETA_FROM,
                 brief: bool = False):  # fmt: skip
        if mode not in ("live", "plain", "off"):
            raise ValueError(f"unknown progress mode {mode!r}")
        self.mode, self.eta_from = mode, eta_from
        self.brief = brief  # a short command: only the running step, gone when it is done
        self.stream = stream or sys.stderr
        self.log_path = Path(log) if log else None
        self.stages: list[Stage] = []
        self.started = time.perf_counter()
        self.facts = ""  # the input in a few words, once it is read
        self.warnings: list[str] = []
        self.tallies: list[tuple[float, dict[str, int]]] = []  # when, bins per tier
        self._stack: list[Stage] = []
        self._told: dict[str, int] = {}  # the last tally in the log
        self._log: TextIO | None = None
        self._screen = None
        self._terminal: TextIO | None = None  # the real stderr, while the display has it
        self._pulse: threading.Thread | None = None
        self._stop = threading.Event()
        self._writing = threading.Lock()

    # --- a run's life ---------------------------------------------------------------------

    def __enter__(self) -> Reporter:
        global _active
        if self.log_path:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            self._log = open(self.log_path, "w", encoding="utf-8")  # noqa: SIM115 (closed in __exit__)
        if self.mode == "live":
            from cloverbin.screen import Screen

            self._screen = Screen(self, self._own_terminal())
            self._screen.start()
        self._pulse = threading.Thread(target=self._beat, daemon=True)
        self._pulse.start()
        _active = self
        return self

    def __exit__(self, *exc) -> bool:
        global _active
        _active = None
        self.abort()
        self._stop.set()
        if self._pulse is not None:
            self._pulse.join()
        if self._screen is not None:
            self._screen.stop()
        if self._terminal is not None:
            sys.stderr.flush()
            os.dup2(self._terminal.fileno(), 2)
            self._terminal.close()
            self._terminal = None
        if self._log is not None:
            self._log.close()
            self._log = None
        return False

    def _own_terminal(self) -> TextIO:
        """The terminal for the display alone.

        Libraries and tools write warnings straight to file descriptor 2, which would tear the
        picture, so while the display runs that descriptor is the log file.
        """
        if self._log is None or self.stream is not sys.__stderr__ or self.stream.fileno() != 2:
            return self.stream
        sys.stderr.flush()
        self._terminal = open(os.dup(2), "w", encoding="utf-8")  # noqa: SIM115 (closed in __exit__)
        os.dup2(self._log.fileno(), 2)
        return self._terminal

    def abort(self) -> None:
        """Mark every step that is still open (`begin` without `end`) as failed."""
        for st in reversed(list(self._stack)):
            st.__exit__(RuntimeError, None, None)

    def plan(self, weights: Mapping[str, float]) -> None:
        """The steps to come, in order, with their typical shares of the time."""
        self.stages = [self._make(k) for k in weights]
        for st in self.stages:
            st.weight = weights[st.key]

    def _make(self, key: str, parent: Stage | None = None) -> Stage:
        title, weight, about = STEPS[key]
        return Stage(self, key, title, weight, about, parent=parent)

    # --- stages ---------------------------------------------------------------------------

    def stage(self, key: str) -> Stage:
        if self._stack:
            st = self._make(key, parent=self._stack[-1])
            st.weight = st.parent._phase_weight.get(key, st.weight)
            return st
        for st in self.stages:
            if st.key == key and st.state == "waiting":
                return st
        st = self._make(key)
        self.stages.append(st)
        return st

    def opened(self, st: Stage) -> None:
        if st.parent is not None:
            st.parent.phase = st
        self._stack.append(st)
        self.line(f"{self.where(st)} ...")

    def closed(self, st: Stage) -> None:
        self._stack.remove(st)
        if st.parent is not None:
            st.parent.phases_done += st.parent._phase_weight.get(st.key, 0.0)
            st.parent.finished.add(st.key)
            st.parent.phase = None
        what = "FAILED" if st.state == "failed" else (st.result or "done")
        self.line(f"{self.where(st)}: {what} ({clock(st.seconds)})")
        if st.parent is None:
            self._tell()

    def _tell(self) -> None:
        """The bins so far in the log, when a step has changed them."""
        if self.tallies and self.tallies[-1][1] != self._told:
            self._told = self.tallies[-1][1]
            tiers = ", ".join(f"{n:,} {tier}" for tier, n in self._told.items())
            self.line(f"bins so far: {sum(self._told.values()):,} ({tiers})")

    def where(self, st: Stage) -> str:
        """`[4/9] Learn embeddings`, or `[9/9] Bin linked contigs > Find genes` for a phase."""
        chain = [st]
        while chain[0].parent is not None:
            chain.insert(0, chain[0].parent)
        number = next(i for i, s in enumerate(self.stages, start=1) if s is chain[0])
        return f"[{number}/{len(self.stages)}] " + " > ".join(s.title for s in chain)

    @property
    def running(self) -> Stage | None:
        """The step running now (the outer one)."""
        return self._stack[0] if self._stack else None

    @property
    def failed(self) -> str:
        """The step a stopped run stopped in."""
        return next((s.title for s in self.stages if s.state == "failed"), "")

    def share(self) -> float:
        """The share of the whole run that is done, by the steps' typical times."""
        whole = sum(s.weight for s in self.stages)
        part = sum(s.weight * (s.share() or 0.0) for s in self.stages if s.state != "waiting")
        return part / whole if whole else 0.0

    def seconds_left(self) -> float | None:
        """A rough estimate (see the module docstring), or None while it would mislead."""
        share = self.share()
        if share < self.eta_from or share >= 1:
            return None
        now = time.perf_counter()
        pace = (now - self.started) / (share * sum(s.weight for s in self.stages))
        took = {s.key: s.seconds for s in self.stages if s.state == "done"}
        return sum(self._left(s, pace, took, now) for s in self.stages)

    def _left(self, st: Stage, pace: float, took: Mapping[str, float], now: float) -> float:
        """Seconds a step still needs: `pace` is seconds per weight, `took` the steps done."""
        if st.state in ("done", "failed"):
            return 0.0
        phases = st._phase_weight or (POOLED_WEIGHTS if st.key == "pooled" else {})
        if phases:
            running = st.phase
            scale = st.weight / sum(phases.values())
            left = self._left(running, pace * scale, {}, now) if running is not None else 0.0
            for key, weight in phases.items():
                if key in st.finished or (running is not None and key == running.key):
                    continue
                again = key in REPEATS and key in took
                left += REPEATS[key] * took[key] if again else weight * scale * pace
            return left
        share = st.share() or 0.0
        if st.state == "running" and share >= OWN_PACE_FROM:
            return (now - st.started) * (1 - share) / share
        return st.weight * pace * (1 - share)

    # --- what the run found and should tell -------------------------------------------------

    def tally(self, count: Callable[[], Mapping[str, int]]) -> None:
        if len(self._stack) > 1:  # a phase's bins are its own, not yet the run's
            return
        now = dict(count())
        if not self.tallies or self.tallies[-1][1] != now:
            self.tallies.append((time.perf_counter(), now))
        if not self._stack:
            self._tell()

    def warn(self, text: str) -> None:
        if text not in self.warnings:
            self.warnings.append(text)
            self.line(f"WARNING: {text}")

    # --- plain lines ----------------------------------------------------------------------

    def line(self, text: str) -> None:
        """One dated line in the log file, and on stderr in plain mode."""
        with self._writing:
            now = datetime.now()
            if self._log is not None:
                self._log.write(f"{now:%Y-%m-%d %H:%M:%S} {text}\n")
                self._log.flush()
            if self.mode == "plain":
                print(f"{now:%H:%M:%S} {text}", file=self.stream, flush=True)

    def log_only(self, text: str) -> None:
        """Text for the log file alone, as it is (a traceback)."""
        if self._log is not None:
            self._log.write(text.rstrip("\n") + "\n")
            self._log.flush()

    def _beat(self) -> None:
        while not self._stop.wait(1.0):
            if self._screen is not None:
                self._screen.name_window()
            stack = list(self._stack)
            if not stack:
                continue
            st, now = stack[-1], time.perf_counter()
            share, quiet = st.share(), now - st._logged_at
            moved = share is not None and share - st._logged >= 0.1 and share < 1
            if (moved and quiet >= 15) or quiet >= 300:
                st._logged, st._logged_at = share or 0.0, now
                bits = [f"{share:.0%}"] if share is not None else ["working"]
                if st.text:
                    bits.append(st.text)
                left = self.seconds_left()
                if left is not None:
                    bits.append(f"whole run: roughly {rough(left)} left")
                self.line(f"{self.where(st)}: {', '.join(bits)}")


_active: Reporter | None = None
_NULL = NullStage()


def stage(key: str) -> Stage | NullStage:
    """The step or phase `key` (a context manager); does nothing without a reporter."""
    return _active.stage(key) if _active is not None else _NULL


def begin(key: str) -> Stage | NullStage:
    """Start the step or phase `key`; its `end(result)` finishes it."""
    return stage(key).__enter__()


def current() -> Stage | NullStage:
    """The innermost running stage, for functions called inside one."""
    if _active is None or not _active._stack:
        return _NULL
    return _active._stack[-1]


def plan(weights: Mapping[str, float]) -> None:
    """Declare the run's steps and their weights (ignored without a reporter)."""
    if _active is not None:
        _active.plan(weights)


def elapsed() -> float | None:
    """Seconds since the reporter started; None without one."""
    return time.perf_counter() - _active.started if _active is not None else None


def facts(text: str) -> None:
    """The input in a few words, for the display's header."""
    if _active is not None:
        _active.facts = text


def plan_weights(weights: Mapping[str, float]) -> None:
    """Change planned steps' weights once more is known (ignored without a reporter)."""
    if _active is not None:
        for st in _active.stages:
            st.weight = weights.get(st.key, st.weight)


def tally(count: Callable[[], Mapping[str, int]]) -> None:
    """The bins found so far: `count()` gives them per quality tier (called only with a reporter;
    ignored inside a phase, whose bins are not yet the run's)."""
    if _active is not None:
        _active.tally(count)


def warn(text: str) -> None:
    """Something the user should know while the run works (ignored without a reporter)."""
    if _active is not None:
        _active.warn(text)


def log(text: str) -> None:
    """Text for the log file alone, such as a tool's own messages (ignored without a reporter)."""
    if _active is not None:
        _active.log_only(text)
