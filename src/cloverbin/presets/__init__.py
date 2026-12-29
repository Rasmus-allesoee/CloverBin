"""Named configs that ship with the package, so `cloverbin run` works without the repository.

Purpose: `cloverbin run --config default` (also the choice when --config is left out) and
`--config taxonomy` must give an installed user the released configurations.

Inputs: a preset name. The YAML files here are links to `configs/default.yaml` (the
current best, D062) and `configs/taxonomy.yaml` (the reference-assisted mode), so the
repository keeps one copy of each; building the package copies their contents in.

Output: the preset file's path (`preset_path`) and the names (`PRESETS`).
"""

from __future__ import annotations

from importlib.resources import as_file, files
from pathlib import Path

PRESETS = ("default", "taxonomy")


def preset_path(name: str) -> Path:
    """The YAML file of preset `name`; ValueError for an unknown name."""
    if name not in PRESETS:
        raise ValueError(f"unknown preset {name!r}; presets: {', '.join(PRESETS)}")
    with as_file(files(__name__) / f"{name}.yaml") as path:
        return Path(path)
