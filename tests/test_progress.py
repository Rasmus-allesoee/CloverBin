"""What a run tells its user: progress, the log file, the live display, the summary, errors."""

from __future__ import annotations

import json
import os
import pty
import subprocess
import sys

import numpy as np
import pytest
from scipy import sparse

from cloverbin import progress
from cloverbin.cli import main
from cloverbin.io import read_bins
from cloverbin.pipeline import Config, run
from cloverbin.progress import Reporter
from cloverbin.screen import Screen, depth_block, groupings, print_summary, sparkline
from cloverbin.summary import bin_rows, count_tiers, summarise, tier

SPLIT = dict(
    method="v0", min_contig_length=1000, markers="test-panel", knn_k=10,
    leiden_percentiles=(100,), leiden_bandwidths=(1.0,), leiden_resolutions=(0.05,),
    min_bin_bp=0, multisplit="split-and-cluster",
)  # fmt: skip


def table(path):
    rows = [line.split("\t") for line in path.read_text().splitlines()]
    return [dict(zip(rows[0], r, strict=True)) for r in rows[1:]]


def test_without_a_reporter_every_call_does_nothing():
    with progress.stage("read") as st:
        st.total(3)
        st.advance()
        st.watch(lambda: 1 / 0)  # never called
        st.done("x")
    progress.begin("read").end("x")
    progress.plan({"read": 1})
    assert progress.elapsed() is None


def test_the_bar_weighs_steps_and_phases_by_time(tmp_path):
    with Reporter("off", tmp_path / "log") as r:
        progress.plan({"read": 10, "pooled": 80, "write": 10})
        with progress.stage("read") as st:
            st.total(4)
            st.advance(1)
            assert r.share() == pytest.approx(0.025)
            st.watch(lambda: 1)  # work counted elsewhere adds to it
            assert r.share() == pytest.approx(0.05)
        st = progress.begin("pooled")
        st.phases({"genes": 1, "cluster": 3})
        with progress.stage("genes"):
            assert st.share() == 0
        assert st.share() == pytest.approx(0.25)
        inner = progress.begin("cluster")
        inner.total(2)
        inner.advance()
        assert st.share() == pytest.approx(0.625)
        assert r.share() == pytest.approx(0.1 + 0.8 * 0.625)
        inner.end()
        st.end("2 bins")
        with progress.stage("write") as st:
            st.skip()
        assert r.share() == 1
    log = (tmp_path / "log").read_text()
    assert "[2/3] Bin linked contigs > Find genes: done" in log
    assert "[2/3] Bin linked contigs: 2 bins (" in log


def test_a_stopped_run_names_the_step(tmp_path):
    with Reporter("off", tmp_path / "log") as r:
        progress.plan({"read": 1, "cluster": 1})
        with progress.stage("read"):
            pass
        progress.begin("cluster")
        r.abort()
        assert r.failed == "Cluster contigs"
    assert "[2/2] Cluster contigs: FAILED" in (tmp_path / "log").read_text()


CELLS = [(f"sample{k}", [0.5, 0.0]) for k in range(12)]
READS = [{"sample": f"sample{k}", "depth": [0.0, 0.5, 9.0] * 4, "mapped": 0.999, "done": k < 7}
         for k in range(8)]  # fmt: skip
PICTURES = [
    {"kind": "networks", "cells": CELLS, "loss": [5.2, 3.0, 2.0]},
    {"kind": "coverage", "assemblies": ["A", "B"], "per": 6, "rows": READS},
    {"kind": "coverage", "assemblies": list("ABCDEFGHIJKL"), "per": 1, "rows": READS},
    {"kind": "coverage", "assemblies": list("ABCDEFGHIJKL") * 9, "per": 0, "rows": READS},
    {"kind": "coverage", "assemblies": ["A"], "per": 12, "rows": []},
    {"kind": "groupings", "rows": [("network 1", [0, 9, -1] * 40), ("network 2", [-1] * 120)]},
]


@pytest.mark.parametrize("picture", PICTURES)
@pytest.mark.parametrize("width,height", [(120, 50), (80, 24), (60, 12), (40, 6)])
def test_the_display_fits_its_window(width, height, picture):
    r = Reporter("off")
    r.plan({k: w for k, w in progress.WEIGHTS.items() if k != "profile"})
    r.facts = "12 samples · 1,234,567 contigs · 3.4 Gb"
    screen = Screen(r, sys.stderr)
    done, busy = r.stages[0], r.stages[3]
    done.state, done.result = "done", "a long result " * 10
    busy.state, busy.started = "running", 1.0
    busy.total(24)
    busy.advance(9)
    busy.detail(lambda: picture)
    r.warn("Something the user should know now, in more words than fit on one line of a window.")
    r.tally(lambda: {"near-complete": 3, "medium": 1, "low": 0})
    lines = screen.frame(width, height, now=20.0).renderables
    assert len(lines) <= height - 1
    assert all(line.cell_len <= width for line in lines)
    assert any("Learn embeddings" in line.plain for line in lines)
    screen.final = True  # the last picture lists every step, however short the window
    text = [line.plain for line in screen.frame(width, height, now=20.0).renderables]
    assert sum(any(s.title in x for x in text) for s in r.stages) == len(r.stages)


def test_a_block_rises_each_time_the_depth_triples():
    glyphs = [depth_block(d)[0] for d in (0, 0.05, 0.1, 0.3, 1, 3, 10, 30, 100, 5000)]
    assert "".join(glyphs) == "·▁▂▃▄▅▆▇██"


def test_the_bins_so_far_are_told_when_a_step_changed_them(tmp_path):
    with Reporter("off", tmp_path / "log") as r:
        progress.plan({"select": 1, "pooled": 1})
        with progress.stage("select"):
            progress.tally(lambda: {"near-complete": 1, "medium": 0, "low": 0})
            progress.tally(lambda: {"near-complete": 2, "medium": 1, "low": 0})
        with progress.stage("pooled"), progress.stage("select"):
            progress.tally(lambda: 1 / 0)  # a phase's bins are not the run's: never asked for
        progress.tally(lambda: {"near-complete": 3, "medium": 0, "low": 0})
        progress.warn("look")
        progress.warn("look")
        assert r.warnings == ["look"]
    told = [x for x in (tmp_path / "log").read_text().splitlines() if "bins so far" in x]
    assert [x.split("so far: ")[1] for x in told] == [
        "3 (2 near-complete, 1 medium, 0 low)", "3 (3 near-complete, 0 medium, 0 low)"]  # fmt: skip
    progress.tally(lambda: 1 / 0)  # without a reporter it is not even counted
    progress.warn("nobody hears")


def test_the_time_left_knows_the_steps_that_come_again(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(progress.time, "perf_counter", lambda: now[0])
    r = Reporter("off", eta_from=0.0)
    r.plan({k: progress.WEIGHTS[k] for k in ("genes", "features", "pooled")})
    with r.stage("genes"):
        now[0] += 1000
    with r.stage("features") as st:
        st.total(10)
        now[0] += 60
        st.advance(6)  # by its own pace 40 s more; then the genes again, and the rest by weight
        rest = 11 * (12.8 / 14.8) * 1060 / (4 + 0.6 * 50)
        assert r.seconds_left() == pytest.approx(40 + 700 + rest, rel=0.01)
        now[0] += 40
    pooled = r.stage("pooled").__enter__()
    pooled.phases(progress.POOLED_WEIGHTS)
    with r.stage("genes") as inner:
        inner.total(4)
        now[0] += 200
        inner.advance(1)
        assert 600 < r.seconds_left() < 1100
    assert r.seconds_left() < 500  # a phase that is done takes no more time
    pooled.end()


def test_groupings_run_from_the_fewest_to_the_most():
    lines = groupings({"rows": [("net 1", [60, 91, 122, -1]), ("net 2", [-1] * 4)]}, 70)
    assert lines[0].plain == "net 1  ▁▄█·" and lines[1].plain == "net 2  ····"
    assert "60 to 122 genome-size groups" in lines[2].plain


def test_a_short_command_shows_one_moving_line():
    r = Reporter("off", brief=True)
    r.plan({"join": 1})
    screen = Screen(r, sys.stderr)
    assert screen.frame(80, 24, now=1.0).renderables == []
    with r.stage("join"):
        assert "Join assemblies" in screen.frame(80, 24, now=1.0).renderables[0].plain


def test_sparkline():
    assert sparkline([3, 2, 1]) == "█▄▁" and sparkline([]) == ""


def test_stray_output_goes_to_the_log_not_through_the_display(tmp_path):
    code = (
        "import os, sys, time\n"
        "from cloverbin import progress\n"
        "with progress.Reporter('live', sys.argv[1]):\n"
        "    progress.plan({'read': 1})\n"
        "    with progress.stage('read'):\n"
        "        os.write(2, b'a library warning\\n')\n"
        "        time.sleep(0.3)\n"
        "os.write(2, b'after the run\\n')\n"
    )
    parent, child = pty.openpty()
    proc = subprocess.Popen([sys.executable, "-c", code, str(tmp_path / "log")], stderr=child,
                            env=os.environ | {"TERM": "xterm-256color"})  # fmt: skip
    os.close(child)
    seen = b""
    while True:
        try:
            part = os.read(parent, 65536)
        except OSError:  # Linux: the other end is closed
            break
        if not part:
            break
        seen += part
    os.close(parent)
    assert proc.wait() == 0
    screen = seen.decode()
    assert "Read contigs" in screen and "after the run" in screen
    assert "a library warning" not in screen
    assert "a library warning" in (tmp_path / "log").read_text()


def test_tiers_are_the_benchmarks_limits():
    assert tier(90.1, 4.9) == "near-complete"
    assert tier(90.0, 0.0) == tier(95.0, 5.0) == tier(50.1, 9.9) == "medium"
    assert tier(50.0, 0.0) == tier(99.0, 10.0) == "low"


def test_bin_rows_and_summary():
    binning = {"S1Ca": "S1_bin_00001", "S1Cb": "S1_bin_00001", "S2Cc": "S2_pooled_00001"}
    length_of = {"S1Ca": 700, "S1Cb": 300, "S2Cc": 500}
    counts = sparse.csr_matrix(np.array([[1, 1, 1, 0], [0, 0, 0, 1], [1, 2, 0, 0]]))
    rows = bin_rows(binning, length_of, "C", ids=["S1Ca", "S1Cb", "S2Cc"], counts=counts,
                    recruited={"S1Cb"})  # fmt: skip
    first, second = rows
    assert first["bin_id"] == "S1_bin_00001" and first["completeness"] == 100
    assert (first["quality"], first["origin"]) == ("near-complete", "sample")
    assert (first["size_bp"], first["contigs"], first["recruited_contigs"]) == (1000, 2, 1)
    assert (second["quality"], second["origin"]) == ("low", "co-assembly")
    ids = ["S1Ca", "S1Cb", "S2Cc"]
    assert count_tiers(binning, ids, counts) == {"near-complete": 1, "medium": 0, "low": 1}
    assert count_tiers(binning | {"S9Cx": "S9_bin"}, ids, counts)["low"] == 2  # a short contig
    stats = {"contigs_total": 4, "contigs_binned": 3, "bp_total": 4000, "bp_eligible": 1500,
             "contigs_eligible": 3, "markers": {"copies": 7}, "samples": 2}  # fmt: skip
    kw = dict(outputs={"out/bins/": "bins"}, out_dir="my out", seconds=61.0,
              min_contig_length=1000, min_bin_bp=200_000)  # fmt: skip
    s = summarise(rows, {"S1": 2000, "S2": 1000, "S3": 1000}, stats, **kw)
    assert s["quality"] == {"near-complete": 1, "medium": 0, "low": 1}
    assert [(x["sample"], x["bins"], x["bp_binned"]) for x in s["samples"]] == [
        ("S1", 1, 1000), ("S2", 1, 500), ("S3", 0, 0)]  # fmt: skip
    assert "'my out/bins'" in s["next"]["command"]
    assert any("62%" in n for n in s["notes"]) and "No bins in S3." in s["notes"]
    json.dumps(s)
    empty = summarise([], {"": 10}, stats | {"markers": {"copies": 0}}, **kw)
    assert empty["notes"][0].startswith("No bins: no marker genes") and empty["next"] is None


def test_summary_for_people_is_plain_text_off_a_terminal(capsys):
    row = {"near-complete": 2, "medium": 0, "low": 0}
    samples = [{"sample": f"S{k}", "bins": 2, "bp": 1000, "bp_binned": 998, **row}
               for k in range(30)]  # fmt: skip
    print_summary({"bins": 60, "quality": {"near-complete": 60, "medium": 0, "low": 0},
                   "samples": samples, "seconds": 139, "notes": ["Look here."],
                   "outputs": {"out/bins/": "the bins"}, "next": None})  # fmt: skip
    text = capsys.readouterr().out
    assert "60 bins from 30 samples   in 2m 19s" in text and "\x1b" not in text
    assert "✤ stands for 3 bins" in text and "✤" * 20 + " " in text
    assert ">99%" in text and "+10 more samples" in text and "Look here." in text


def test_names_and_numbers_agree_across_the_output_files(
    multisplit_community, multisplit_panel, tmp_path
):
    c = multisplit_community
    config = Config(**SPLIT, recruit="likelihood")
    quiet = run(c["contigs"], c["depth"], config, tmp_path / "a", refs_dir=c["root"],
                separator="C")  # fmt: skip
    out = tmp_path / "b"
    with Reporter("off", out / "cloverbin.log"):  # reporting changes nothing
        told = run(c["contigs"], c["depth"], config, out, refs_dir=c["root"], separator="C",
                   fastas=True, command="cloverbin run")  # fmt: skip
    assert told.binning == quiet.binning
    bins = set(read_bins(out / "bins.tsv").values())
    info = table(out / "bin_info.tsv")
    assert {r["bin_id"] for r in info} == bins
    assert all((out / r["file"]).is_file() for r in info)
    chosen = table(out / "selection.tsv")
    assert {r["bin_id"] for r in chosen} == bins == {r["final_bins"] for r in chosen}
    record = json.loads((out / "run.json").read_text())
    assert record["status"] == "complete" and record["command"] == "cloverbin run"
    assert record["summary"]["bins"] == len(bins) == record["stats"]["bins"]
    assert record["stats"]["samples"] == 2 == record["stats"]["depth_columns"]
    assert all(os.path.exists(p) for p in [*record["summary"]["outputs"], *record["diagnostics"]])


def test_samples_are_not_depth_columns(multisplit_community, multisplit_panel, tmp_path):
    c = multisplit_community
    lines = c["depth"].read_text().splitlines()
    names = lines[0].split("\t")[1:]
    wide = ["\t".join([lines[0], *(f"{n}_asm_em" for n in names)])]
    wide += ["\t".join([x, *x.split("\t")[1:]]) for x in lines[1:]]
    (tmp_path / "depth.tsv").write_text("\n".join(wide) + "\n")
    stats = run(c["contigs"], tmp_path / "depth.tsv", Config(**SPLIT), tmp_path / "out",
                refs_dir=c["root"], separator="C").stats  # fmt: skip
    assert stats["samples"] == 2 and stats["depth_columns"] == 4


def test_a_failed_run_says_why_and_keeps_the_traceback(community, tmp_path, capsys):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("min_cluster_size: 5\nmin_bin_bp: 0\n")
    (tmp_path / "bad.tsv").write_text("contig_id\ts1\nS1C1\tmany\n")
    out = tmp_path / "out"
    argv = ["run", "--contigs", str(community["contigs"]), "--config", str(cfg), "--out", str(out)]
    assert main([*argv, "--depth", str(tmp_path / "bad.tsv"), "--json"]) == 1
    printed = capsys.readouterr()
    told = json.loads(printed.out)
    assert told["status"] == "failed" and told["step"] == "Profile contigs"
    assert "many" in told["error"] and "Traceback" not in printed.err
    assert "Traceback" in (out / "cloverbin.log").read_text()
    assert not (out / "run.json").exists()
    with pytest.raises(SystemExit) as stop:
        main([*argv, "--depth", "nowhere.tsv"])
    assert stop.value.code == 2 and "no such file: nowhere.tsv" in capsys.readouterr().err


def test_files_that_do_not_go_together_are_told_at_once(
    multisplit_community, multisplit_panel, tmp_path
):
    c = multisplit_community
    lines = c["depth"].read_text().splitlines()
    names = lines[0].split("\t")[1:]
    (tmp_path / "other.tsv").write_text("\n".join([lines[0], *("x" + x for x in lines[1:])]) + "\n")
    ids = [x.split("\t")[0] for x in lines[1:]]
    halves = ["\t".join(["contig_id", "S9_h1", "S9_h2"]), *(f"{x}\t1\t1" for x in ids)]
    (tmp_path / "halves.tsv").write_text("\n".join(halves) + "\n")
    kw = dict(refs_dir=c["root"], separator="C")
    with pytest.raises(ValueError, match="do not go together: the table has contigs like 'xS1C"):
        run(c["contigs"], tmp_path / "other.tsv", Config(**SPLIT), tmp_path / "a", **kw)
    encoder = Config(**SPLIT | {"features": "encoder"})
    with pytest.raises(ValueError, match="samples 'S1' and 1 more have contigs but no reads"):
        run(c["contigs"], c["depth"], encoder, tmp_path / "b",
            split_depth_path=tmp_path / "halves.tsv", **kw)  # fmt: skip
    assert names == ["S1", "S2"]
    single = Config(**{k: v for k, v in SPLIT.items() if k != "multisplit"})
    told = run(c["contigs"], c["depth"], single, tmp_path / "c", refs_dir=c["root"])
    assert "add --separator C" in told.summary["notes"][0]


def test_show_prints_a_finished_run_again(
    multisplit_community, multisplit_panel, tmp_path, capsys
):
    c = multisplit_community
    out = tmp_path / "out"
    run(c["contigs"], c["depth"], Config(**SPLIT), out, refs_dir=c["root"], separator="C")
    assert main(["show", str(out)]) == 0
    text = capsys.readouterr().out
    bins = set(read_bins(out / "bins.tsv").values())
    assert f"{len(bins)} bins from 2 samples" in text and all(b in text for b in bins)
    assert main(["show", str(out), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["bins"] == len(bins)
    (out / "run.json").unlink()
    (out / "cloverbin.log").write_text("2026-12-29 10:00:00 [1/9] Read contigs ...\n")
    assert main(["show", str(out)]) == 1
    assert "Not finished" in capsys.readouterr().out
    (out / "cloverbin.log").write_text("2026-12-29 10:00:00 FAILED: no memory\nTraceback\n")
    assert main(["show", str(out), "--json"]) == 1
    told = json.loads(capsys.readouterr().out)
    assert told["status"] == "failed" and told["error"] == "no memory"
    with pytest.raises(SystemExit):
        main(["show", str(tmp_path)])


def test_a_missing_reference_is_told_before_any_work(community, tmp_path, capsys):
    argv = ["run", "--contigs", str(community["contigs"]), "--depth", str(community["depth"]),
            "--refs", str(tmp_path), "--out", str(tmp_path / "out")]  # fmt: skip
    assert main(argv) == 1
    err = capsys.readouterr().err
    assert "cloverbin refs --refs" in err and "Read contigs" not in err
