"""cloverbin map: strobealign's SAM to depth tables, resuming, and what it tells the user."""

from __future__ import annotations

import gzip
import json
import os
import shutil
import stat
import subprocess

import numpy as np
import pytest
from test_depth import HALVES, SAM

from cloverbin import mapping
from cloverbin.cli import main
from cloverbin.io import read_depth

# Stands in for strobealign: writes an index file, or the SAM of $FAKE_SAM.
FAKE = """#!/bin/sh
echo "$@" >> "$FAKE_LOG"
case "$*" in
  --version) echo "strobealign 9.9"; exit 0;;
  *" -i "*) for last; do :; done; touch "$last.r150.sti"; exit 0;;
esac
cat "$FAKE_SAM"
[ -n "$FAKE_FAILS" ] && { echo "thread main panicked at the end" >&2; exit 101; }
exit 0
"""
LENGTHS = [int(x.split("LN:")[1]) for x in SAM.splitlines() if x.startswith("@SQ")]
NAMES = [x.split("SN:")[1].split("\t")[0] for x in SAM.splitlines() if x.startswith("@SQ")]


def fastq(path, n=100, length=150, interleaved=False):
    with gzip.open(path, "wt") if str(path).endswith(".gz") else open(path, "w") as fh:
        for i in range(n):
            name = i // 2 if interleaved else i
            fh.write(f"@r{name}\n{'ACGT' * 60:.{length}}\n+\n{'I' * length}\n")
    return path


@pytest.fixture
def place(tmp_path, monkeypatch):
    """The SAM's reference and two samples' reads, with the stand-in for strobealign."""
    tool = tmp_path / "bin" / "strobealign"
    tool.parent.mkdir()
    tool.write_text(FAKE)
    tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{tool.parent}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("FAKE_SAM", str(tmp_path / "a.sam"))
    monkeypatch.setenv("FAKE_LOG", str(tmp_path / "calls"))
    (tmp_path / "a.sam").write_text(SAM)
    seqs = zip(NAMES, LENGTHS, strict=True)
    (tmp_path / "contigs.fna").write_text("".join(f">{n}\n{'A' * k}\n" for n, k in seqs))
    for s in ("S0", "S1"):
        for m in (1, 2):
            fastq(tmp_path / f"{s}_{m}.fq.gz")
    return tmp_path


def argv(place, *extra):
    pairs = [f"{s}={place / s}_1.fq.gz,{place / s}_2.fq.gz" for s in ("S0", "S1")]
    return ["map", "--contigs", str(place / "contigs.fna"), "--separator", "C", "--out",
            str(place / "out"), *extra, *pairs]  # fmt: skip


def mapped(place):
    return [x for x in (place / "calls").read_text().splitlines() if "--use-index" in x]


def test_map_writes_the_tables_run_needs(place, capsys):
    assert main(argv(place, "--json", "--threads", "2")) == 0
    told = json.loads(capsys.readouterr().out)
    out = place / "out"
    depth = read_depth(out / "depth.tsv.gz")
    assert depth.samples == ["S0", "S1", "S0_asm_em", "S1_asm_em"] and depth.contigs == NAMES
    halves = read_depth(out / "halves.tsv.gz")
    assert halves.samples == ["S0_h1", "S0_h2", "S1_h1", "S1_h2"]
    first = np.array(LENGTHS) // 2
    np.testing.assert_allclose(halves.values[:, 0] * first, np.array(HALVES)[:, 0], atol=1e-2)
    assert told["status"] == "complete" and told["kind"] == "map"
    row = told["samples"][0]
    stats = json.loads((out / "samples" / "S0.json").read_text())
    assert row["reads"] == stats["templates"] and row["paired"]
    assert row["mapped"] == pytest.approx(1 - stats["unmapped_templates"] / stats["templates"])
    assert set(stats["per_assembly"]) == {"S0", "S1"} and row["closest"] == "S1"
    assert not (out / "index").exists()
    call = mapped(place)[0].split()
    assert "-U" not in call and call[call.index("-M") + 1] == "200" and "-p" not in call
    record = json.loads((out / "map.json").read_text())
    assert record["status"] == "complete" and record["read_length"] == 150
    from cloverbin.reassemble import read_reads_table

    assert list(read_reads_table(out / "reads.tsv")) == ["S0", "S1"]
    assert "--split-depth" in told["next"]["command"]
    assert main(["show", str(out)]) == 0
    assert "2 samples mapped to 4 contigs" in capsys.readouterr().out


def test_finished_samples_are_kept_until_something_changes(place, capsys):
    assert main(argv(place, "--progress", "off")) == 0
    before = (place / "out" / "depth.tsv.gz").read_bytes()
    assert len(mapped(place)) == 2
    assert main(argv(place, "--progress", "off")) == 0
    assert len(mapped(place)) == 2  # nothing to do again
    assert "from an earlier run" in (place / "out" / "cloverbin.log").read_text()
    fastq(place / "S1_1.fq.gz", n=120)
    assert main(argv(place, "--progress", "off")) == 0
    assert len(mapped(place)) == 3 and "S1_1" in mapped(place)[-1]
    assert main(argv(place, "--progress", "off", "-r", "100")) == 0
    assert len(mapped(place)) == 5
    assert gzip.decompress((place / "out" / "depth.tsv.gz").read_bytes()) == gzip.decompress(before)


def test_a_mapper_that_dies_leaves_no_result(place, monkeypatch, capsys):
    monkeypatch.setenv("FAKE_FAILS", "1")  # after a whole SAM, which would parse
    assert main(argv(place, "--json")) == 1
    told = json.loads(capsys.readouterr().out)
    assert told["step"] == "Map reads" and "exit code 101" in told["error"]
    assert "panicked" in told["error"]
    out = place / "out"
    assert not (out / "map.json").exists() and not list((out / "samples").iterdir())


def test_what_a_failed_mapper_said_is_told_plainly():
    call = ["strobealign", "-t", "200", *mapping.OPTIONS, "contigs.fna", "a_1.fq.gz", "a_2.fq.gz"]
    cut = "Processing\nthread 'x' panicked at src/io/fastq.rs:72:55:\ncalled on UnexpectedEof"
    told = mapping._failure(call, 101, cut)
    assert "a_1.fq.gz or a_2.fq.gz to the end" in told and "download was not complete" in told
    crash = "This is strobealign\nthread 'main' panicked at src/main.rs:1165:9:\nno record\nnote: x"
    assert mapping._failure(call, 101, crash).endswith("src/main.rs:1165:9: no record")
    assert mapping._failure(call, 1, "This is strobealign\nerror: IO").endswith("1: error: IO")
    assert mapping._failure(call, 1, "Reading\nKilled").endswith("1: Killed")
    assert mapping._failure(call, -9, "").endswith("no message")


def test_a_missing_strobealign_says_how_to_get_it(place, monkeypatch, capsys):
    monkeypatch.setenv("PATH", str(place / "nowhere"))
    assert main(argv(place)) == 1
    assert "conda install -c bioconda strobealign" in capsys.readouterr().err


def test_sample_names_must_go_together(place):
    reads = {"X": (str(place / "S0_1.fq.gz"),)}
    with pytest.raises(ValueError, match="no sample has both reads and contigs"):
        mapping.map_reads(place / "contigs.fna", reads, place / "o", separator="C")
    warned = mapping._check_names(NAMES, {"S0": (), "S7": ()}, "C")
    assert "No reads were given for S1" in warned[0] and "S7: reads but no contigs" in warned[1]
    assert "--separator C" in mapping._check_names(NAMES, {"S0": (), "S1": ()}, None)[0]
    assert mapping._check_names(NAMES, {"S0": (), "S1": ()}, "C") == []


def test_reads_are_given_as_items_or_a_table(tmp_path):
    a, b = fastq(tmp_path / "a.fq"), fastq(tmp_path / "b.fq")
    (tmp_path / "t.tsv").write_text(f"S2\t{a}\n")
    got = mapping.parse_reads([f"S1={a},{b}"], tmp_path / "t.tsv")
    assert got == {"S2": (str(a),), "S1": (str(a), str(b))}
    for items, why in (([], "no reads"), (["S1"], "is not SAMPLE"), ([f"S1={a},{a}"], "both mates"),
                       ([f"S1={a}", f"S1={b}"], "twice"), ([f"S 1={a}"], "sample name"),
                       ([f"S1={a},"], "is not SAMPLE")):  # fmt: skip
        with pytest.raises(ValueError, match=why):
            mapping.parse_reads(items)
    with pytest.raises(FileNotFoundError, match="no such file"):
        mapping.parse_reads(["S1=nowhere.fq"])


def test_the_number_of_reads_is_estimated(tmp_path, monkeypatch):
    whole = mapping.peek_reads([fastq(tmp_path / "a.fq", 1000, 100)])
    assert (whole.length, whole.templates, whole.paired) == (100, 1000, False)
    mixed = mapping.peek_reads([fastq(tmp_path / "i.fq.gz", 1000, interleaved=True)])
    assert (mixed.templates, mixed.paired) == (500, True)
    (tmp_path / "a.fa").write_text(">r1\nACGTA\n>r2\nACG\n")
    fasta = mapping.peek_reads([tmp_path / "a.fa"])
    assert (fasta.length, fasta.templates) == (4, 2)
    monkeypatch.setattr(mapping, "PEEK_BYTES", 1 << 15)
    part = mapping.peek_reads([fastq(tmp_path / "b.fq", 5000, 100)])
    assert part.templates == pytest.approx(5000, rel=0.05)
    letters = np.random.default_rng(1).choice(list("ACGT"), (20000, 100))
    fastq_text = "".join(f"@r{i}\n{''.join(x)}\n+\n{'I' * 100}\n" for i, x in enumerate(letters))
    packed = gzip.compress(fastq_text.encode())
    (tmp_path / "c.fq.gz").write_bytes(packed)
    monkeypatch.setattr(mapping, "PEEK_BYTES", 1 << 20)
    assert mapping.peek_reads([tmp_path / "c.fq.gz"]).templates == pytest.approx(20000, rel=0.02)
    (tmp_path / "d.fq.gz").write_bytes(packed[: 1 << 16])  # a download that stopped
    with pytest.raises(ValueError, match="ends too early"):
        mapping.peek_reads([tmp_path / "d.fq.gz"])
    members = [gzip.compress(b"@%d\nAC\n+\nII\n" % i) for i in (1, 2)]
    (tmp_path / "two.fq.gz").write_bytes(b"".join(members))
    assert mapping.peek_reads([tmp_path / "two.fq.gz"]).templates == 2
    for text, why in (("", "no reads"), ("hello\n", "not a FASTQ")):
        (tmp_path / "bad.fq").write_text(text)
        with pytest.raises(ValueError, match=why):
            mapping.peek_reads([tmp_path / "bad.fq"])


def test_notes_name_samples_that_look_wrong():
    row = {"sample": "S1", "reads": 10, "paired": True, "mapped": 0.9, "depth": 3.0,
           "own_share": 0.6, "closest": "S2", "closest_share": 0.7}  # fmt: skip
    assert mapping._notes([row]) == []
    assert "swapped" in mapping._notes([row | {"closest_share": 0.99}])[0]
    assert "Only 20% of S1's reads map" in mapping._notes([row | {"mapped": 0.2}])[0]
    assert mapping.percent(0.9999) == ">99%" and mapping.percent(1.0) == "100%"


@pytest.mark.parametrize("samples,per", [(1, 20), (2, 20), (8, 5), (27, 1), (40, 0)])
def test_the_picture_covers_every_contig_once(samples, per):
    names = [f"S{s}C{i}" for s in range(samples) for i in range(5)]
    contigs = mapping.Contigs(names, np.arange(1, len(names) + 1) * 100, "")
    landing = mapping.Landing(contigs, "C")
    assert landing.per == per and landing.cells <= mapping.PICTURE_COLUMNS
    landing.open("S0")
    bases = np.stack([contigs.lengths * 1.5, contigs.lengths * 0.5], axis=1)  # 2x everywhere
    landing.seen(100, 25, bases)
    row = landing.picture()["rows"][0]
    filled = np.array(row["depth"])
    assert row["mapped"] == 0.75 and set(np.round(filled[filled > 0], 6)) == {2.0}
    assert landing.bp[filled > 0].sum() == contigs.lengths.sum()


@pytest.mark.skipif(shutil.which("strobealign") is None, reason="needs strobealign")
@pytest.mark.parametrize("packed", [False, True])
def test_with_the_real_mapper_it_equals_the_steps_by_hand(tmp_path, packed):
    rng = np.random.default_rng(3)
    seqs = {f"S{s}C{i}": "".join(rng.choice(list("ACGT"), 6000)) for s in (0, 1) for i in (1, 2)}
    seqs["S1C2"] = seqs["S0C2"]  # a contig assembled in both samples: tied placements
    text = "".join(f">{n}\n{s}\n" for n, s in seqs.items())
    contigs = tmp_path / ("c.fna.gz" if packed else "c.fna")
    contigs.write_bytes(gzip.compress(text.encode()) if packed else text.encode())
    turn = str.maketrans("ACGT", "TGCA")
    with open(tmp_path / "r1.fq", "w") as a, open(tmp_path / "r2.fq", "w") as b:
        for i in range(1500):
            seq = list(seqs.values())[i % 3]
            size = int(rng.integers(250, 450))
            at = int(rng.integers(0, len(seq) - size))
            mates = seq[at : at + 150], seq[at + size - 150 : at + size].translate(turn)[::-1]
            if i % 10 == 0:  # reads of something that was not assembled
                mates = tuple("".join(rng.choice(list("ACGT"), 150)) for _ in mates)
            for fh, mate in zip((a, b), mates, strict=True):
                fh.write(f"@p{i}\n{mate}\n+\n{'I' * 150}\n")
    reads = {"S0": (str(tmp_path / "r1.fq"), str(tmp_path / "r2.fq"))}
    told = mapping.map_reads(contigs, reads, tmp_path / "out", separator="C", threads=2)
    assert told["samples"][0]["mapped"] == pytest.approx(0.9, abs=0.01)
    sam = tmp_path / "hand.sam"
    with open(sam, "w") as fh:
        subprocess.run(["strobealign", "-r", "150", *mapping.OPTIONS, str(contigs), *reads["S0"]],
                       stdout=fh, stderr=subprocess.DEVNULL, check=True)  # fmt: skip
    assert main(["depth", "sample", "--sam", str(sam), "--name", "S0", "--separator", "C",
                 "--halves", "--out-prefix", str(tmp_path / "hand")]) == 0  # fmt: skip
    for kind in ("depth", "halves"):
        by_hand = gzip.decompress((tmp_path / f"hand.{kind}.tsv.gz").read_bytes())
        ours = tmp_path / "out" / "samples" / f"S0.{kind}.tsv.gz"
        assert gzip.decompress(ours.read_bytes()) == by_hand
