"""A kernel recipe's debs: its tree's own bindeb-pkg, each out-of-tree module naming it, and the
metapackage that installs them together."""

from __future__ import annotations

import shlex
import shutil
import subprocess
import time
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from tvb_build import linux
from tvb_build.build import deliver, environment
from tvb_build.config import Config
from tvb_build.plan import INPUTS_FIELD
from tvb_build.recipe import MAKE_ARGS, SUBDIRS, TREE_ROOT, Recipe, RecipeError
from tvb_build.source import LINUX_MAKEFILE, GitSource, StubSource, linux_version

ARCHITECTURE = "arm64"
# U-Boot's booti takes the plain Image, not the Image.gz arm64 packages by default
KBUILD_IMAGE = "arch/arm64/boot/Image"
# fixed, so modules come out byte-identical on every host
BUILD_IDENTITY = {"KBUILD_BUILD_USER": "tvbian", "KBUILD_BUILD_HOST": "tvbian"}
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S UTC"
# Debian ships it
UNSHIPPED = "linux-libc-dev_"
MERGE_CONFIG = "scripts/kconfig/merge_config.sh"
MODULE_MODE = 0o644
SCRIPT_MODE = 0o755


def stub_fields(driver: str, krel: str, version: str, reason: str) -> str:
    """An empty driver package's control fields: it holds the slot until an upgrade drops it."""
    return (
        f"Depends: linux-image-{krel} (= {version})\n"
        f"Section: kernel\nPriority: optional\n"
        f"Description: TVBian's {driver} driver for Linux {krel}, now the kernel's own\n"
        f" Empty: {reason}. Safe to remove.\n"
    )


def transitional_fields(replaced: str, family: str, version: str) -> str:
    """A replaced kernel's metapackage's control fields: empty, it installs its replacement."""
    return (
        f"Depends: {linux.META}{family} (= {version})\nSection: oldlibs\nPriority: optional\n"
        f"Description: TVBian's {replaced} kernel, now {family}: transitional package\n"
        f" Installs TVBian's {family} kernel. Safe to remove.\n"
    )


def patch(tree: Path, series: list[tuple[str, Path]]) -> None:
    for folder, file in series:
        command = ["patch", "-s", "-p1", "--forward", "--batch", "-d", str(tree / folder)]
        subprocess.run([*command, "-i", str(file)], check=True)


def dropped(config: str, option: str, wanted: str) -> bool:
    lines = config.splitlines()
    if wanted == linux.NOT_SET.format(option):
        return any(line.startswith(f"{option}=") for line in lines)
    return wanted not in lines


@dataclass(frozen=True)
class KernelBuild:
    """One kernel's build; in a debug build, its debug series too, under a release of its own and
    without the metapackage."""

    kernel: Recipe
    drivers: list[Recipe]
    version: str
    key: str
    config: Config

    @property
    def stage(self) -> Path:
        return self.config.stage / self.kernel.name

    @property
    def tree(self) -> Path:
        return self.stage / "src"

    def run(self) -> None:
        """The debs, into config.debs."""
        shutil.rmtree(self.stage, ignore_errors=True)
        self.kernel.upstream.unpack(self.tree)
        found = linux_version((self.tree / LINUX_MAKEFILE).read_text())
        if found != self.version.rpartition("-")[0]:
            raise RecipeError(f"{self.kernel.relative}: the tree is {found}, not {self.version}'s")
        patch(self.tree, self.kernel.series(debug=self.config.debug))
        self.configure()
        self.make(f"KBUILD_IMAGE={KBUILD_IMAGE}", "bindeb-pkg")
        for unshipped in self.stage.glob(f"{UNSHIPPED}*.deb"):
            unshipped.unlink()
        for driver in self.drivers:
            self.module_deb(driver)
        if not self.config.debug:
            self.meta_deb()
        deliver(self.stage, self.config.debs)

    @cached_property
    def env(self) -> dict[str, str]:
        """Through ccache as any recipe's build, dated by the tree's commit, as its files are."""
        epoch = int((self.tree / LINUX_MAKEFILE).stat().st_mtime)
        env = environment(self.kernel, self.config, [])
        env.update(
            BUILD_IDENTITY,
            SOURCE_DATE_EPOCH=str(epoch),
            KBUILD_BUILD_TIMESTAMP=time.strftime(TIMESTAMP_FORMAT, time.gmtime(epoch)),
            KDEB_PKGVERSION=self.version,
            KDEB_CHANGELOG_DIST=self.config.suite,
        )
        if self.config.debug:
            env["LOCALVERSION"] = linux.DEBUG_SUFFIX
        return env

    @cached_property
    def krel(self) -> str:
        done = subprocess.run(
            ["make", "-s", "kernelrelease"],
            cwd=self.tree,
            env=self.env,
            check=True,
            capture_output=True,
            text=True,
        )
        return done.stdout.strip()

    def make(self, *targets: str) -> None:
        command = ["make", "-s", f"-j{self.config.cpus}", *targets]
        subprocess.run(command, cwd=self.tree, env=self.env, check=True)

    def configure(self) -> None:
        """The defconfig, the fragments on top, olddefconfig; refused where olddefconfig silently
        dropped a fragment's line, which a dependency forbids."""
        fragments = linux.fragments(self.kernel.chain)
        shutil.copy(linux.defconfig(self.kernel.chain), self.tree / ".config")
        merge = [MERGE_CONFIG, "-m", ".config", *map(str, fragments)]
        subprocess.run(merge, cwd=self.tree, env=self.env, check=True)
        self.make("olddefconfig")
        config = (self.tree / ".config").read_text()
        for option, wanted in linux.wanted_options(fragments).items():
            if dropped(config, option, wanted):
                raise RecipeError(f"config: {wanted!r} did not survive olddefconfig")
        print("✓ config matches the fragments")

    def module_deb(self, driver: Recipe) -> None:
        """A vendor driver with no road upstream, built against the kernel's tree, not imported
        into it; its package depends on that kernel's exact build."""
        name = f"tvb-{driver.name}-modules-{self.krel}"
        if isinstance(driver.upstream, StubSource):
            root = self.stage / "packages" / name
            (root / "DEBIAN").mkdir(parents=True)
            reason = driver.upstream.why
            self.package(root, name, stub_fields(driver.name, self.krel, self.version, reason))
            print(f"✓ {name}: stub, empty")
            return
        source = self.stage / "modules" / driver.name
        driver.upstream.unpack(source)
        patch(source, driver.series())
        root = self.stage / "packages" / name
        installed = root / "usr/lib/modules" / self.krel / "updates" / f"tvb-{driver.name}"
        installed.mkdir(parents=True)
        arguments = shlex.split(driver.fields.get(MAKE_ARGS, ""))
        for folder in driver.fields.get(SUBDIRS, TREE_ROOT).split():
            self.make(f"M={source / folder}", *arguments, "modules")
            for module in sorted((source / folder).rglob("*.ko")):
                shutil.copyfile(module, installed / module.name)
                (installed / module.name).chmod(MODULE_MODE)
        debian = root / "DEBIAN"
        debian.mkdir()
        # the kernel may be gone when its drivers are removed: then there is nothing to depmod
        depmod = f"[ ! -d /usr/lib/modules/{self.krel}/kernel ] || depmod -a {self.krel}"
        for script in ("postinst", "postrm"):
            (debian / script).write_text(f"#!/bin/sh\nset -e\n{depmod}\n")
            (debian / script).chmod(SCRIPT_MODE)
        # the kernel ships a modules.dep without these drivers: reindex whenever it is rewritten
        triggers = f"interest-noawait /lib/modules/{self.krel}/modules.dep\n"
        (debian / "triggers").write_text(triggers)
        assert isinstance(driver.upstream, GitSource)
        origin = driver.upstream.url.rsplit("/", 1)[-1]
        commit = driver.upstream.ref.commit[:12]
        self.package(
            root,
            name,
            f"Depends: linux-image-{self.krel} (= {self.version})\n"
            f"Section: kernel\nPriority: optional\n"
            f"Description: TVBian's {driver.name} driver for Linux {self.krel}\n"
            f" Built from {origin} at {commit} against the kernel it depends on.\n",
        )
        print(f"✓ {name}: {len(list(installed.iterdir()))} modules")

    def meta_deb(self) -> None:
        """Installs the kernel's newest build and its drivers; its inputs stand for the set."""
        family = self.kernel.name
        depends = [f"linux-image-{self.krel} (= {self.version})"]
        depends += [f"tvb-{d.name}-modules-{self.krel} (= {self.version})" for d in self.drivers]
        root = self.stage / "meta"
        (root / "DEBIAN").mkdir(parents=True)
        self.package(
            root,
            linux.META + family,
            f"Depends: {', '.join(depends)}\nSection: kernel\nPriority: optional\n"
            f"{INPUTS_FIELD}: {self.key}\n"
            f"Description: TVBian's {family} kernel\n"
            f" Depends on the newest {family} kernel TVBian builds.\n",
        )
        for replaced in self.kernel.replaced:
            self.transitional_deb(replaced)

    def transitional_deb(self, replaced: str) -> None:
        """The replaced kernel's metapackage: an upgrade moves its boxes onto this one."""
        root = self.stage / f"meta-{replaced}"
        (root / "DEBIAN").mkdir(parents=True)
        fields = transitional_fields(replaced, self.kernel.name, self.version)
        self.package(root, linux.META + replaced, fields)

    def package(self, root: Path, name: str, fields: str) -> None:
        """A deb beside bindeb-pkg's, its control's first fields as every package's."""
        (root / "DEBIAN/control").write_text(
            f"Package: {name}\nVersion: {self.version}\nArchitecture: {ARCHITECTURE}\n"
            f"Maintainer: {self.config.maintainer}\n{fields}"
        )
        deb = self.stage / f"{name}_{self.version}_{ARCHITECTURE}.deb"
        command = ["dpkg-deb", "--root-owner-group", "-Zxz", "-b", str(root), str(deb)]
        subprocess.run(command, env=self.env, check=True, stdout=subprocess.DEVNULL)
