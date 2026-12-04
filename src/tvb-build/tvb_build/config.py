"""The repo's settings: packages/tvb-build.toml, each key overridden by TVB_BUILD_<KEY>."""

from __future__ import annotations

import os
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

FILE = Path("packages/tvb-build.toml")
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
    """A key's value: its environment variable's, else the file's."""

    def __init__(self, file: Mapping[str, object], environ: Mapping[str, str]) -> None:
        self.file = file
        self.environ = environ

    def text(self, key: str) -> str:
        variable = ENV_PREFIX + key.upper()
        if variable in self.environ:
            return self.environ[variable]
        if key not in self.file:
            raise ConfigError(f"{FILE}: no {key}, nor {variable}")
        value = self.file[key]
        return str(value).lower() if isinstance(value, bool) else str(value)

    def flag(self, key: str) -> bool:
        value = self.text(key).lower()
        if value not in TRUE | FALSE:
            raise ConfigError(f"{key}: {value!r} is not a boolean")
        return value in TRUE

    def cpus(self, key: str) -> int:
        value = self.text(key)
        if value == ALL_CPUS:
            return os.cpu_count() or 1
        if not value.isdigit() or int(value) < 1:
            raise ConfigError(f"{key}: {value!r} is not {ALL_CPUS!r} or a count")
        return int(value)

    def path(self, key: str) -> Path:
        return Path(self.text(key))


def load(repo: Path, environ: Mapping[str, str]) -> Config:
    layers = Layers(tomllib.loads((repo / FILE).read_text()), environ)
    return Config(
        suite=layers.text("suite"),
        debug=layers.flag("debug"),
        revision=layers.text("revision"),
        cpus=layers.cpus("cpus"),
        cache=layers.flag("cache"),
        ci=layers.flag("ci"),
        ccache_dir=layers.path("ccache_dir"),
        ccache_size=layers.text("ccache_size"),
        stage=layers.path("stage"),
        debs=layers.path("debs"),
        index=layers.path("index"),
        apt_url=layers.text("apt_url"),
        maintainer=layers.text("maintainer"),
    )
