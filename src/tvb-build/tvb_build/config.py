"""The repo's settings: packages/settings, a deb822 paragraph, each field overridden by
TVB_BUILD_<FIELD>, Ccache-Dir by TVB_BUILD_CCACHE_DIR."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from tvb_build import deb822

FILE = Path("packages/settings")
ENV_PREFIX = "TVB_BUILD_"
TRUE, FALSE = {"1", "true"}, {"0", "false"}
ALL_CPUS = "all"


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Config:
    suite: str
    debug: bool
    revision: str
    cpus: int
    cache: bool
    ci: bool
    ccache_dir: Path
    ccache_size: str
    stage: Path
    debs: Path
    index: Path
    apt_url: str
    maintainer: str


class Layers:
    """A field's value: its environment variable's, else the file's."""

    def __init__(self, file: deb822.Paragraph, environ: Mapping[str, str]) -> None:
        self.file = file
        self.environ = environ

    def text(self, field: str) -> str:
        variable = ENV_PREFIX + field.upper().replace("-", "_")
        if variable in self.environ:
            return self.environ[variable]
        if field not in self.file:
            raise ConfigError(f"{FILE}: no {field}, nor {variable}")
        return self.file[field]

    def flag(self, field: str) -> bool:
        value = self.text(field).lower()
        if value not in TRUE | FALSE:
            raise ConfigError(f"{field}: {value!r} is not a boolean")
        return value in TRUE

    def cpus(self, field: str) -> int:
        value = self.text(field)
        if value == ALL_CPUS:
            return os.cpu_count() or 1
        if not value.isdigit() or int(value) < 1:
            raise ConfigError(f"{field}: {value!r} is not {ALL_CPUS!r} or a count")
        return int(value)

    def path(self, field: str) -> Path:
        return Path(self.text(field))


def load(repo: Path, environ: Mapping[str, str]) -> Config:
    paragraphs = deb822.parse((repo / FILE).read_text())
    if len(paragraphs) != 1:
        raise ConfigError(f"{FILE}: not one paragraph")
    layers = Layers(paragraphs[0], environ)
    return Config(
        suite=layers.text("Suite"),
        debug=layers.flag("Debug"),
        revision=layers.text("Revision"),
        cpus=layers.cpus("Cpus"),
        cache=layers.flag("Cache"),
        ci=layers.flag("Ci"),
        ccache_dir=layers.path("Ccache-Dir"),
        ccache_size=layers.text("Ccache-Size"),
        stage=layers.path("Stage"),
        debs=layers.path("Debs"),
        index=layers.path("Index"),
        apt_url=layers.text("Apt-Url"),
        maintainer=layers.text("Maintainer"),
    )
