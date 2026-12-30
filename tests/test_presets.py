"""The presets ship the released configurations, and `cloverbin run` uses them by default."""

from __future__ import annotations

import dataclasses
import tomllib
from pathlib import Path

import pytest
import yaml

import cloverbin
from cloverbin import cli
from cloverbin.pipeline import Config
from cloverbin.presets import PRESETS, preset_path

REPO = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("name", PRESETS)
def test_preset_is_the_repository_config(name):
    assert preset_path(name).read_text() == (REPO / "configs" / f"{name}.yaml").read_text()
    Config.from_yaml(preset_path(name))  # loads and validates


def test_taxonomy_preset_is_the_default_plus_the_taxonomy_keys():
    default = Config.from_yaml(preset_path("default"))
    taxonomy = Config.from_yaml(preset_path("taxonomy"))
    changed = {
        f.name for f in dataclasses.fields(Config)
        if getattr(default, f.name) != getattr(taxonomy, f.name)
    }  # fmt: skip
    assert changed == {"taxonomy_split", "taxonomy_recruit"}


def test_unknown_preset_is_an_error():
    with pytest.raises(ValueError, match="unknown preset"):
        preset_path("best")


@pytest.fixture
def captured(monkeypatch):
    seen = {}

    def fake_run(contigs, depth, config, out, **kwargs):
        seen["config"] = config
        return type("R", (), {"summary": {"bins": 0, "outputs": {}}})()

    monkeypatch.setattr(cli, "run", fake_run)
    return seen


@pytest.fixture
def contigs(tmp_path):
    (tmp_path / "c.fna").write_text(">c1\nACGT\n")
    return str(tmp_path / "c.fna")


def test_run_uses_the_default_preset_without_config(captured, contigs, tmp_path):
    assert cli.main(["run", "--contigs", contigs, "--out", str(tmp_path), "--json"]) == 0
    assert captured["config"] == Config.from_yaml(preset_path("default"))
    assert captured["config"].reassemble == "off"


def test_run_takes_a_preset_name_a_file_and_the_reassemble_flag(
    captured, contigs, tmp_path, monkeypatch
):
    argv = ["run", "--contigs", contigs, "--out", str(tmp_path), "--json"]
    cli.main([*argv, "--config", "taxonomy", "--reassemble"])
    assert captured["config"].taxonomy_split == "genus"
    assert captured["config"].reassemble == "own"
    monkeypatch.chdir(tmp_path)
    (tmp_path / "taxonomy").write_text("min_bin_bp: 0\n")  # a file wins over the preset
    cli.main([*argv, "--config", "taxonomy"])
    assert captured["config"] == Config(min_bin_bp=0)
    with pytest.raises(SystemExit):
        cli.main([*argv, "--config", "nonesuch"])


def test_the_version_is_the_same_everywhere():
    project = tomllib.loads((REPO / "pyproject.toml").read_text())["project"]
    citation = yaml.safe_load((REPO / "CITATION.cff").read_text())
    assert project["version"] == cloverbin.__version__ == citation["version"]
    assert f"## {cloverbin.__version__} (" in (REPO / "CHANGELOG.md").read_text()
