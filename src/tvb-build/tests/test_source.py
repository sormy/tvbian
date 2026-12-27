from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tvb_build import deb822, source
from tvb_build.source import GitSource, SourceError, binaries, dsc_sha256, newest_record

# git refuses a file:// submodule unless told to, as a test's local upstream is
LOCAL_SUBMODULES = {
    "GIT_CONFIG_COUNT": "1",
    "GIT_CONFIG_KEY_0": "protocol.file.allow",
    "GIT_CONFIG_VALUE_0": "always",
}


class Git(unittest.TestCase):
    """An upstream with a lightweight tag v0.9 and an annotated v0.10."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.upstream = self.root / "upstream"
        self.url = self.upstream.as_uri()
        self.upstream.mkdir()
        self.git("init", "-q")
        self.commits = {
            "v0.9": self.commit("0.9"),
            "v0.10": self.commit("0.10", annotated=True),
        }

    def git(self, *args: str) -> str:
        command = ["git", "-C", str(self.upstream), "-c", "user.name=t", "-c", "user.email=t@x"]
        return subprocess.run([*command, *args], check=True, capture_output=True, text=True).stdout

    def commit(self, version: str, annotated: bool = False) -> str:
        (self.upstream / "VERSION").write_text(version + "\n")
        self.git("add", ".")
        self.git("commit", "-qm", version)
        self.git("tag", *(["-a", "-m", version] if annotated else []), f"v{version}")
        return self.git("rev-parse", "HEAD").strip()

    def test_newest_match_wins_by_version_not_name(self) -> None:
        source = GitSource(self.url, r"refs/tags/v(\d+\.\d+)")
        self.assertEqual(source.version(), "0.10")
        self.assertEqual(source.inputs(), [f"source={self.commits['v0.10']}"])

    def test_a_pin(self) -> None:
        source = GitSource(self.url, r"refs/tags/v(0\.9)")
        self.assertEqual(source.inputs(), [f"source={self.commits['v0.9']}"])

    def test_a_mirror_when_the_source_cannot_be_listed(self) -> None:
        missing = (self.root / "missing").as_uri()
        source = GitSource(missing, r"refs/tags/v(0\.9)", mirrors=(missing, self.url))
        into = self.root / "stage/src"
        source.unpack(into)
        self.assertEqual((into / "VERSION").read_text(), "0.9\n")
        self.assertEqual(source.inputs(), [f"source={self.commits['v0.9']}"])

    def test_no_address_answering_is_an_error(self) -> None:
        missing = (self.root / "missing").as_uri()
        with self.assertRaises(SourceError):
            GitSource(missing, r"refs/tags/v(0\.9)", mirrors=(missing,)).version()

    def test_nothing_matching_is_an_error(self) -> None:
        with self.assertRaises(SourceError):
            GitSource(self.url, r"refs/tags/v(2\.\d+)").version()

    def test_unpack_checks_out_the_ref_alone(self) -> None:
        into = self.root / "stage/src"
        GitSource(self.url, r"refs/tags/v(0\.9)").unpack(into)
        self.assertEqual((into / "VERSION").read_text(), "0.9\n")
        self.assertFalse((into / ".git").exists())

    def unpack_with_submodule(self, url: str) -> tuple[Path, GitSource]:
        """`url` names the root's `inner`, a repository whose head moved past the commit pinned."""
        inner = self.root / "inner"
        inner.mkdir()
        self.git("-C", str(inner), "init", "-q")
        (inner / "LIB").write_text("pinned\n")
        self.git("-C", str(inner), "add", ".")
        self.git("-C", str(inner), "commit", "-qm", "pinned")
        with mock.patch.dict(os.environ, LOCAL_SUBMODULES):
            self.git("submodule", "add", "-q", url, "lib")
            self.git("commit", "-qm", "lib")
            self.git("tag", "v1.0")
            (inner / "LIB").write_text("moved on\n")
            self.git("-C", str(inner), "commit", "-qam", "moved on")
            into = self.root / "stage/src"
            fetched = GitSource(self.url, r"refs/tags/v(1\.0)", submodules=True)
            fetched.unpack(into)
        return into, fetched

    def test_submodules_at_the_commits_the_ref_pins(self) -> None:
        into, fetched = self.unpack_with_submodule((self.root / "inner").as_uri())
        self.assertEqual((into / "lib/LIB").read_text(), "pinned\n")
        self.assertEqual(list(into.glob("**/.git")), [])
        self.assertEqual(fetched.inputs()[1:], [source.SUBMODULES_INPUT])

    def test_a_relative_submodule_url_from_the_upstream_s(self) -> None:
        into, _ = self.unpack_with_submodule("../inner")
        self.assertEqual((into / "lib/LIB").read_text(), "pinned\n")

    def test_a_commit_pin_states_no_version(self) -> None:
        source = GitSource(self.url, None, commit=self.commits["v0.9"])
        into = self.root / "stage/src"
        source.unpack(into)
        self.assertEqual((into / "VERSION").read_text(), "0.9\n")
        self.assertEqual(source.inputs(), [f"source={self.commits['v0.9']}"])
        with self.assertRaises(SourceError):
            source.version()

    def test_the_planned_commit_though_its_ref_moved_on(self) -> None:
        planned = self.git("rev-parse", "HEAD").strip()
        self.git("branch", "-f", "develop", "HEAD")
        self.commit("0.11")
        self.git("branch", "-f", "develop", "HEAD")
        source = GitSource(self.url, r"refs/heads/(develop)", commit=planned)
        into = self.root / "stage/src"
        source.unpack(into)
        self.assertEqual((into / "VERSION").read_text(), "0.10\n")

    def test_subdirs_alone(self) -> None:
        (self.upstream / "driver").mkdir()
        (self.upstream / "driver/a.c").write_text("int a;\n")
        self.commit("1.0")
        source = GitSource(self.url, r"refs/tags/v(1\.0)", subdirs=("driver",))
        into = self.root / "stage/src"
        source.unpack(into)
        self.assertEqual(
            sorted(str(p.relative_to(into)) for p in into.rglob("*")), ["driver", "driver/a.c"]
        )

    def test_files_dated_by_the_commit(self) -> None:
        into = self.root / "stage/src"
        GitSource(self.url, r"refs/tags/v(0\.9)").unpack(into)
        committed = int(self.git("log", "-1", "--format=%ct", "v0.9").strip())
        self.assertEqual(int((into / "VERSION").stat().st_mtime), committed)

    def test_a_linux_makefile_s_version(self) -> None:
        makefile = "VERSION = 6\nPATCHLEVEL = 18\nSUBLEVEL = 68\nEXTRAVERSION =\nNAME = Baby\n"
        self.assertEqual(source.linux_version(makefile), "6.18.68")
        self.assertEqual(source.linux_version(makefile.replace("=\n", "= -rc2\n")), "6.18.68-rc2")
        with self.assertRaisesRegex(source.SourceError, "no SUBLEVEL"):
            source.linux_version(makefile.replace("SUBLEVEL = 68\n", ""))

    def test_a_file_from_an_unreachable_server_is_refused(self) -> None:
        closed = GitSource("http://127.0.0.1:9/linux.git", None, commit="a" * 40)
        with self.assertRaisesRegex(source.SourceError, "127.0.0.1:9"):
            closed.read("Makefile")

    def test_a_file_the_source_refuses_comes_from_its_mirror(self) -> None:
        mirror = "https://github.com/someone/linux.git"
        mirrored = GitSource(self.url, r"refs/tags/v(0\.9)", mirrors=(mirror,))
        raw = f"https://raw.githubusercontent.com/someone/linux/{self.commits['v0.9']}/Makefile"

        def limited(address: str) -> str:
            if address != raw:
                raise SourceError(f"{address}: HTTP Error 403: Forbidden")
            return "VERSION = 6"

        with mock.patch("tvb_build.source.fetch_text", side_effect=limited):
            self.assertEqual(mirrored.read("Makefile"), "VERSION = 6")

    def test_follows_kernel_org_s_newest_release_of_its_kind(self) -> None:
        listing = (
            '{"releases": [{"moniker": "mainline", "version": "0.11-rc1"},'
            ' {"moniker": "stable", "version": "0.10"}, {"moniker": "longterm", "version": "0.9"}]}'
        )
        self.addCleanup(source.followed.cache_clear)
        with mock.patch("tvb_build.source.fetch_text", return_value=listing):
            for kind, tag in [("longterm", "v0.9"), ("stable", "v0.10")]:
                with self.subTest(kind=kind):
                    found = GitSource(self.url, None, follow=kind)
                    self.assertEqual(found.inputs(), [f"source={self.commits[tag]}"])
                    self.assertEqual(found.version(), tag.removeprefix("v"))
            with self.assertRaises(SourceError):
                GitSource(self.url, None, follow="eol").version()

    def test_a_tag_moved_after_resolving_is_refused(self) -> None:
        source = GitSource(self.url, r"refs/tags/v(0\.9)")
        source.version()
        self.git("tag", "-f", "v0.9", "v0.10^{commit}")
        with self.assertRaises(SourceError):
            source.unpack(self.root / "stage/src")


SHOWSRC = """Package: libliftoff
Version: 0.5.0-1
Package-List:
 libliftoff-dev deb libdevel optional arch=any
 libliftoff0 deb libs optional arch=any
 libliftoff-doc deb doc optional arch=all
 libliftoff-x86 deb libs optional arch=amd64,i386
 libliftoff-udeb udeb debian-installer optional arch=any
Checksums-Sha256:
 aaaa 1 libliftoff_0.5.0.orig.tar.gz
 bbbb 2 libliftoff_0.5.0-1.dsc

Package: libliftoff
Version: 0.5.0-1+deb13u1
Package-List:
 libliftoff0 deb libs optional arch=any
Checksums-Sha256:
 cccc 3 libliftoff_0.5.0-1+deb13u1.dsc
"""


class Http(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        release = self.root / "lib-0.3"
        release.mkdir()
        (release / "lib.c").write_text("int lib;\n")
        self.tarball = self.root / "lib-0.3.tar.xz"
        subprocess.run(
            ["tar", "-cJf", str(self.tarball), "-C", str(self.root), "lib-0.3"], check=True
        )

    def source(self, sha256: str) -> source.HttpSource:
        return source.HttpSource(self.tarball.as_uri(), r"lib-(.+)\.tar\.xz", sha256)

    def test_unpacked_without_its_top_folder(self) -> None:
        tree = self.root / "stage/src"
        tree.parent.mkdir()
        self.source(source.digest(self.tarball)).unpack(tree)
        self.assertEqual((tree / "lib.c").read_text(), "int lib;\n")

    def test_another_tarball_is_refused(self) -> None:
        tree = self.root / "stage/src"
        tree.parent.mkdir()
        with self.assertRaises(source.SourceError):
            self.source("0" * 64).unpack(tree)

    def test_a_name_the_pattern_misses(self) -> None:
        with self.assertRaises(source.SourceError):
            source.HttpSource("https://example.org/other.zip", r"lib-(.+)\.tar\.xz", "").version()


class Debian(unittest.TestCase):
    def test_newest_record_by_debian_order(self) -> None:
        record = newest_record(SHOWSRC)
        self.assertEqual(record and record["Version"], "0.5.0-1+deb13u1")

    def test_no_record(self) -> None:
        self.assertIsNone(newest_record(""))

    def test_dsc_sha256_and_binaries(self) -> None:
        record = deb822.parse(SHOWSRC)[0]
        self.assertEqual(dsc_sha256(record), "bbbb")
        self.assertEqual(
            binaries(record),
            [
                {"Package": "libliftoff-dev", "Architecture": "any"},
                {"Package": "libliftoff0", "Architecture": "any"},
                {"Package": "libliftoff-doc", "Architecture": "all"},
                {"Package": "libliftoff-x86", "Architecture": "amd64 i386"},
            ],
        )


class Files(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "keys").mkdir()
        (self.root / "keys/a.gpg").write_text("key")
        (self.root / "keys/README.md").write_text("doc")
        subprocess.run(["git", "-C", str(self.root), "init", "-q"], check=True)

    def test_one_file_or_a_folder_s_named_inputs(self) -> None:
        for path, names in [("keys/a.gpg", ["a.gpg"]), ("keys", ["a.gpg"])]:
            with self.subTest(path):
                files = source.FilesSource(self.root / path, path, ("*.gpg",))
                self.assertEqual(files.version(), "")
                self.assertEqual(
                    [i.split()[0] for i in files.inputs()], [f"source/{n}" for n in names]
                )
                into = self.root / "unpacked" / path
                files.unpack(into)
                self.assertEqual(sorted(p.name for p in into.iterdir()), names)
