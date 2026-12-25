"""A patch's subject, key, kind and family; a folder's order; a report against our patches."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from patch_sweep import sweep

# a git that has no identity of its own, as in a fresh build container
NO_GIT_IDENTITY = {
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_COUNT": "1",
    "GIT_CONFIG_KEY_0": "user.useConfigOnly",
    "GIT_CONFIG_VALUE_0": "true",
}

PATCH = """From 0000 Mon Sep 17 00:00:00 2001
Subject: [PATCH v2 3/5] drm/lima: flush the L2 cache
 after growing the heap
---
diff --git a/drivers/gpu/drm/lima/lima_gp.c b/drivers/gpu/drm/lima/lima_gp.c
--- a/drivers/gpu/drm/lima/lima_gp.c
+++ b/drivers/gpu/drm/lima/lima_gp.c
@@ -1,3 +1,4 @@
 a
+b
"""


class Subject(unittest.TestCase):
    def test_drops_the_tags_and_joins_its_lines(self) -> None:
        expected = "drm/lima: flush the L2 cache after growing the heap"
        self.assertEqual(sweep.subject_of(PATCH, "x"), expected)

    def test_decodes_mime_encoded_words(self) -> None:
        text = "Subject: =?UTF-8?q?tm16xx=20driver=20from=20Jean-Fran=C3=A7ois?=\n"
        self.assertEqual(sweep.subject_of(text, "x"), "tm16xx driver from Jean-François")

    def test_every_mail_of_a_series(self) -> None:
        series = PATCH + PATCH.replace("drm/lima: flush the L2 cache", "drm/lima: a second mail")
        self.assertEqual(
            sweep.subjects_of(series),
            (
                "drm/lima: flush the L2 cache after growing the heap",
                "drm/lima: a second mail after growing the heap",
            ),
        )

    def test_falls_back_to_the_name(self) -> None:
        self.assertEqual(sweep.subject_of("no header", "file-name"), "file-name")


class Upstream(unittest.TestCase):
    def test_bare_subject_drops_a_distribution_mark(self) -> None:
        plain = "drm/rockchip: vop2: Fix Esmart test condition"
        cases = {
            f"FROMGIT(6.20): {plain}": plain,
            f"FROMLIST(v7): {plain}": plain,
            f"[WIP-HDR]: {plain}": plain,
            f"LOCAL: {plain}": plain,
            plain: plain,
        }
        for subject, expected in cases.items():
            with self.subTest(subject=subject):
                self.assertEqual(sweep.bare_subject(subject), sweep.norm(expected))

    def test_status_ours_then_upstream_then_new(self) -> None:
        patch = sweep.Patch(
            "src", Path("x.patch"), "rockchip", "7.3", "FROMGIT(6.20): media: a fix", (), "k1"
        )
        fix = {sweep.bare_subject("media: a fix")}
        none = set[str]()
        cases = [
            ({"k1"}, fix, none, none, "ours"),
            (none, fix, fix, {"k1"}, "upstream"),
            (none, none, fix, {"k1"}, "in-tree"),
            (none, none, fix, none, "declined"),
            (none, none, none, none, "new"),
        ]
        for keys, merged, declined, in_tree, expected in cases:
            with self.subTest(expected=expected):
                known = sweep.Known(set(), keys, merged, declined, in_tree)
                status = sweep.status_of(patch, known)
                self.assertEqual(status, expected)

    def test_a_series_is_judged_by_every_mail(self) -> None:
        carried, merged, refused, unseen = "a: carried", "a: merged", "a: refused", "a: unseen"
        known = sweep.Known(
            {sweep.norm(carried)},
            set(),
            {sweep.bare_subject(merged)},
            {sweep.bare_subject(refused)},
            set(),
        )
        cases = [
            ((carried, carried), "ours"),
            ((carried, merged, refused), "ours"),
            ((carried, unseen), "new"),
            ((merged, merged), "upstream"),
            ((merged, unseen), "new"),
            ((refused, unseen), "declined"),
        ]
        for mails, expected in cases:
            with self.subTest(mails=mails):
                patch = sweep.Patch(
                    "src", Path("x.patch"), "rockchip", "7.3", mails[0], (), "k", mails
                )
                self.assertEqual(sweep.status_of(patch, known), expected)

    def test_stale_declined_entries(self) -> None:
        def row(subject: str, status: str) -> sweep.Row:
            return sweep.Row(status, "rockchip", "7.3", "x", subject, "src", "", subject)

        rows = [row("drm: still declined", "declined"), row("drm: merged since", "upstream")]
        declined: list[sweep.Declined] = [
            {"subject": "drm: still declined", "reason": "r"},
            {"subject": "drm: merged since", "reason": "r"},
            {"subject": "drm: gone from every source", "reason": "r"},
            {"subject": "drm: a later mail", "reason": "r"},
        ]
        later = {sweep.bare_subject("drm: a later mail")}
        found = {entry["subject"]: why for entry, why in sweep.stale(declined, rows, later)}
        self.assertEqual(
            found,
            {
                "drm: merged since": "it is upstream now",
                "drm: gone from every source": "no source carries it",
            },
        )


class Key(unittest.TestCase):
    def test_ignores_context_and_whitespace(self) -> None:
        moved = PATCH.replace("@@ -1,3 +1,4 @@", "@@ -9,3 +9,4 @@").replace("+b", "+  b")
        self.assertEqual(sweep.added_lines_key(PATCH), sweep.added_lines_key(moved))

    def test_tells_different_content_apart(self) -> None:
        other = PATCH.replace("+b", "+c")
        self.assertNotEqual(sweep.added_lines_key(PATCH), sweep.added_lines_key(other))


class Kind(unittest.TestCase):
    def test_kind(self) -> None:
        cases = {
            "arch/arm64/boot/dts/rockchip/rk3528-board.dts": "board-dts",
            "arch/arm64/boot/dts/rockchip/rk3528.dtsi": "soc-dtsi",
            "Documentation/devicetree/bindings/x.yaml": "bindings",
            "drivers/gpu/drm/lima/lima_gp.c": "drivers/gpu/drm",
            "drivers/watchdog/dw_wdt.c": "drivers/watchdog",
            "sound/soc/rockchip/sai.c": "sound/soc",
        }
        for file, kind in cases.items():
            with self.subTest(file=file):
                self.assertEqual(sweep.kind_of((file,)), kind)


class Family(unittest.TestCase):
    def test_family(self) -> None:
        cases = [
            ("drivers/gpu/drm/rockchip/vop2.c", "all", "rockchip"),
            ("drivers/staging/media/meson/vdec/vdec.c", "all", "amlogic"),
            ("drivers/mmc/host/sunxi-mmc.c", "all", "allwinner"),
            ("drivers/gpu/drm/lima/lima_gp.c", "all", "kernel"),
            ("drivers/gpu/drm/lima/lima_gp.c", "amlogic", "amlogic"),
        ]
        for file, declared, family in cases:
            with self.subTest(file=file, declared=declared):
                self.assertEqual(sweep.family_of((file,), declared), family)


class Ordered(unittest.TestCase):
    def test_follows_series_conf(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            for patch in ("a.patch", "b.patch"):
                (folder / patch).write_text(PATCH)
            (folder / "series.conf").write_text("# order\nb.patch\n-a.patch\nmissing.patch\n")
            self.assertEqual([p.name for p in sweep.ordered(folder)], ["b.patch", "a.patch"])

    def test_by_path_without_series(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "sub").mkdir()
            for patch in ("sub/a.patch", "b.patch"):
                (folder / patch).write_text(PATCH)
            self.assertEqual([p.name for p in sweep.ordered(folder)], ["b.patch", "a.patch"])


def using(ours: Path, *names: str) -> sweep.Sweep:
    """A sweep of ours whose one kernel's series lists names."""
    series = ours / "kernel" / "series"
    series.parent.mkdir()
    series.write_text("".join(f"{n}\n" for n in names))
    return sweep.Sweep(work=ours, ours=ours, declined_file=ours / "declined.toml", series=(series,))


class Carried(unittest.TestCase):
    def test_by_content_or_subject(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            ours = Path(name)
            (ours / "0001-lima.patch").write_text(PATCH)
            subjects, keys = using(ours, "0001-lima.patch").carried()
            self.assertIn(sweep.added_lines_key(PATCH), keys)
            self.assertIn(sweep.norm(sweep.subject_of(PATCH, "")), subjects)

    def test_a_patch_no_kernel_uses_is_not_carried(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            ours = Path(name)
            (ours / "0001-lima.patch").write_text(PATCH)
            subjects, keys = using(ours).carried()
            self.assertEqual((subjects, keys), (set(), set()))

    def test_a_patch_that_only_deletes_matches_by_subject_alone(self) -> None:
        deletion = PATCH.replace("+b\n", "-b\n")
        with tempfile.TemporaryDirectory() as name:
            ours = Path(name)
            (ours / "0001-lima.patch").write_text(deletion)
            _, keys = using(ours, "0001-lima.patch").carried()
            self.assertNotIn(sweep.added_lines_key(""), keys)

    def test_series_paths(self) -> None:
        text = "# a comment\nlinux/a.patch\ndrivers/x:codecs/b.patch @debug\n\n"
        self.assertEqual(sweep.series_paths(text), ["linux/a.patch", "codecs/b.patch"])


class Rows(unittest.TestCase):
    def test_write_then_read(self) -> None:
        row = sweep.Row("new", "amlogic", "7.3", "drivers/gpu/drm", "s", "o:p", "f", "k")
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "report.tsv"
            sweep.write(path, [row])
            self.assertEqual(sweep.read(path), [row])


class Apply(unittest.TestCase):
    def test_a_relative_patch_path_applies_in_the_tree(self) -> None:
        patch = PATCH.replace("@@ -1,3 +1,4 @@", "@@ -1 +1,2 @@")
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree = root / "tree"
            (tree / "drivers/gpu/drm/lima").mkdir(parents=True)
            (tree / "drivers/gpu/drm/lima/lima_gp.c").write_text("a\n")
            for command in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "base"]):
                subprocess.run(
                    ["git", "-c", "user.email=t@t", "-c", "user.name=t", *command],
                    cwd=tree,
                    check=True,
                )
            (root / "fix.patch").write_text(patch)
            here = Path.cwd()
            os.chdir(root)
            try:
                with mock.patch.dict(os.environ, NO_GIT_IDENTITY):
                    status = sweep.apply(tree, Path("fix.patch"), "")
            finally:
                os.chdir(here)
            self.assertEqual(status, "applies")
            self.assertEqual((tree / "drivers/gpu/drm/lima/lima_gp.c").read_text(), "a\nb\n")


if __name__ == "__main__":
    unittest.main()
