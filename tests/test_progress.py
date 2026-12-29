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
from cloverbin.screen import Screen, print_summary, sparkline
from cloverbin.summary import bin_rows, summarise, tier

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


@pytest.mark.parametrize("width,height", [(120, 50), (80, 24), (60, 12), (40, 6)])
def test_the_display_fits_its_window(width, height):
    r = Reporter("off")
    r.plan({k: w for k, w in progress.WEIGHTS.items() if k != "profile"})
    r.facts = "12 samples · 1,234,567 contigs · 3.4 Gb"
    screen = Screen(r, sys.stderr)
    done, busy = r.stages[0], r.stages[3]
    done.state, done.result = "done", "a long result " * 10
    busy.state, busy.started = "running", 1.0
    busy.total(24)
    busy.advance(9)
    cells = [(f"sample{k}", [0.5, 0.0]) for k in range(12)]
    busy.detail(lambda: {"cells": cells, "loss": [5.2, 3.0, 2.0]})
    lines = screen.frame(width, height, now=20.0).renderables
    assert len(lines) <= height - 1
    assert all(line.cell_len <= width for line in lines)
    assert any("Learn embeddings" in line.plain for line in lines)
    screen.final = True  # the last picture lists every step, however short the window
    text = [line.plain for line in screen.frame(width, height, now=20.0).renderables]
    assert sum(any(s.title in x for x in text) for s in r.stages) == len(r.stages)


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


def test_a_missing_reference_is_told_before_any_work(community, tmp_path, capsys):
    argv = ["run", "--contigs", str(community["contigs"]), "--depth", str(community["depth"]),
            "--refs", str(tmp_path), "--out", str(tmp_path / "out")]  # fmt: skip
    assert main(argv) == 1
    err = capsys.readouterr().err
    assert "cloverbin refs --refs" in err and "Read contigs" not in err
