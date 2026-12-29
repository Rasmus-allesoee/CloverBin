"""End to end: bin the synthetic community and score it."""

import json

import pytest

from binbench.metrics import evaluate
from binbench.truth import load_truth
from cloverbin.cli import main as cloverbin_main
from cloverbin.io import read_bins, read_depth, read_fasta, write_bin_fastas, write_bins
from cloverbin.pipeline import Config, run

SMALL = Config(min_cluster_size=5, min_bin_bp=0)


def test_io_round_trip(community, tmp_path):
    records = list(read_fasta(community["contigs"]))
    assert len(records) == 120 and records[0][0] == "S1C1"
    depth = read_depth(community["depth"])
    assert depth.values.shape == (120, 3)
    write_bins(tmp_path / "b.tsv", {"x": "bin_1", "y": "bin_2"})
    assert read_bins(tmp_path / "b.tsv") == {"x": "bin_1", "y": "bin_2"}


def test_fasta_rejects_duplicates(tmp_path):
    bad = tmp_path / "dup.fna"
    bad.write_text(">a\nACGT\n>a\nACGT\n")
    with pytest.raises(ValueError, match="duplicate"):
        list(read_fasta(bad))


def test_config_rejects_unknown_keys(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("method: baseline-hdbscan\nmin_contig_lenght: 10\n")
    with pytest.raises(ValueError, match="unknown config keys"):
        Config.from_yaml(cfg)


def test_baseline_recovers_the_easy_community(community, tmp_path):
    result = run(community["contigs"], community["depth"], SMALL, tmp_path / "out")
    assert (tmp_path / "out" / "bins.tsv").exists()
    record = json.loads((tmp_path / "out" / "run.json").read_text())
    assert record["config_digest"] == SMALL.digest()
    report = evaluate(result.binning, load_truth(community["truth"]))
    assert report["nc"] >= 2
    assert report["bp_weighted_purity"] > 0.95


def test_binner_cli(community, tmp_path, capsys):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("min_cluster_size: 5\nmin_bin_bp: 0\n")
    code = cloverbin_main(
        [
            "run",
            "--contigs",
            str(community["contigs"]),
            "--depth",
            str(community["depth"]),
            "--config",
            str(cfg),
            "--out",
            str(tmp_path / "cli"),
            "--no-fasta",
        ]
    )
    assert code == 0
    assert json.loads(capsys.readouterr().out)["bins"] >= 2
    assert not (tmp_path / "cli" / "bins").exists()  # --no-fasta: bins.tsv only


def test_write_bin_fastas_one_file_per_bin(tmp_path):
    contigs = tmp_path / "contigs.fna"
    contigs.write_text(">a\nACGT\n>b\nGGGG\n>c\nTTTT\n>d\nAAAA\n")
    rebuilt = tmp_path / "reassembled.fna"
    rebuilt.write_text(">r1\nCCCC\n")
    out = tmp_path / "bins"
    out.mkdir()
    (out / "stale.fa").write_text(">x\nA\n")  # an earlier run's bin: removed
    binning = {"a": "S1/bin 1", "b": "b2", "c": "S1/bin 1", "r1": "b2"}
    # One open file at a time: bin 1 is closed for b and reopened (appended to) for c.
    assert write_bin_fastas(binning, [contigs, rebuilt], out, max_open=1) == 2
    assert sorted(p.name for p in out.glob("*.fa")) == ["S1_bin_1.fa", "b2.fa"]
    assert (out / "S1_bin_1.fa").read_text() == ">a\nACGT\n>c\nTTTT\n"
    assert (out / "b2.fa").read_text() == ">b\nGGGG\n>r1\nCCCC\n"
    long = tmp_path / "long.fna"
    long.write_text(">e\n" + "A" * 170 + "\n")
    write_bin_fastas({"e": "x"}, [long], tmp_path / "wrapped")
    assert [len(x) for x in (tmp_path / "wrapped" / "x.fa").read_text().split()] == [2, 80, 80, 10]
    with pytest.raises(ValueError, match="in no FASTA"):
        write_bin_fastas({"zz": "b"}, [contigs], tmp_path / "missing")
    with pytest.raises(ValueError, match="share the file name"):
        write_bin_fastas({"a": "x/1", "b": "x_1"}, [contigs], tmp_path / "clash")


def test_write_bin_fastas_splits_bins_by_sample(tmp_path):
    contigs = tmp_path / "contigs.fna"
    contigs.write_text(">S1Ca\nACGTACGT\n>S2Ca\nACGTACGT\n>S2Cb\nGG\n>S1Cc\nTTTTTTTT\n")
    # A pooled bin holding one genome's contigs from two samples gives one file per sample;
    # S2's part of bin p (10 bp) and S1's bin q (8 bp) are kept, a part under min_bp is not.
    binning = {"S1Ca": "p", "S2Ca": "p", "S2Cb": "p", "S1Cc": "q"}
    out = tmp_path / "bins"
    assert write_bin_fastas(binning, [contigs], out, separator="C", min_bp=8) == 3
    assert sorted(f.name for f in out.glob("*.fa")) == ["S1_p.fa", "S1_q.fa", "S2_p.fa"]
    assert (out / "S2_p.fa").read_text() == ">S2Ca\nACGTACGT\n>S2Cb\nGG\n"
    assert write_bin_fastas(binning, [contigs], out, separator="C", min_bp=9) == 1  # S2_p only
    assert [f.name for f in out.glob("*.fa")] == ["S2_p.fa"]
    with pytest.raises(ValueError, match="no sample separator"):
        write_bin_fastas({"a": "p"}, [contigs], out, separator="C")
