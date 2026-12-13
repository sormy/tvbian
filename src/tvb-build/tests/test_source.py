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
