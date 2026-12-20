from __future__ import annotations

from dataclasses import replace

from tests.repo_fixture import RECIPE, SETTINGS, RepoTestCase
from tvb_build import plan


def published(package: str, version: str, inputs: str, source: str = "lib") -> plan.Published:
    return plan.Published(package, version, source, f"./{package}_{version}_arm64.deb", inputs)


class InputsKey(RepoTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.write("patches/lib/0001-a.patch", "a")
        self.write("packages/media/lib/series", "lib/0001-a.patch\n")

    def test_recipe_comments_and_field_order_move_nothing(self) -> None:
        before = self.key()
        self.write(
            "packages/media/lib/recipe",
            "# ours\nKind: own\nMode: path\nSource: src/lib\n",
        )
        self.assertEqual(self.key(), before)

    def test_moved_by(self) -> None:
        for name, text in [
            ("src/lib/lib.c", "int lib2;\n"),
            ("packages/media/lib/debian/rules", "%:\n\tdh $@\n"),
            ("packages/media/lib/recipe", RECIPE + "Epoch: 1\n"),
            ("patches/lib/0001-a.patch", "b"),
        ]:
            with self.subTest(name=name):
                before = self.key()
                self.write(name, text)
                self.assertNotEqual(self.key(), before)

    def test_moved_by_a_file_its_inputs_name(self) -> None:
        self.write("src/shared/shared.c", "int shared;\n")
        self.write("packages/media/lib/recipe", RECIPE + "Inputs: src/shared/*.c\n")
        before = self.key()
        self.write("src/shared/shared.c", "int shared2;\n")
        self.assertNotEqual(self.key(), before)

    def test_moved_by_a_setting(self) -> None:
        for changed in [
            replace(SETTINGS, suite="forky"),
            replace(SETTINGS, architecture="armhf"),
            replace(SETTINGS, debug=True),
            replace(SETTINGS, maintainer="Them <them@example.org>"),
        ]:
            with self.subTest(changed=changed):
                self.assertNotEqual(self.key(changed), self.key())

    def test_ignored_build_output_moves_nothing(self) -> None:
        self.write("src/lib/.gitignore", "build/\n")
        before = self.key()
        self.write("src/lib/build/lib.o", "object")
        self.assertEqual(self.key(), before)


class Decide(RepoTestCase):
    def test_cases(self) -> None:
        cases: list[tuple[str, list[plan.Published], plan.Decision]] = [
            ("nothing published", [], plan.Decision("0.3-1", "new")),
            (
                "inputs match",
                [
                    published("liblib-dev", "0.3-1", "aaaa"),
                    published("liblib-dev", "0.3-2", "bbbb"),
                ],
                plan.Decision("0.3-1", "published"),
            ),
            (
                "inputs moved",
                [
                    published("liblib-dev", "0.3-1", "cccc"),
                    published("liblib-dev", "0.3-2", "dddd"),
                ],
                plan.Decision("0.3-3", "new"),
            ),
            (
                "another upstream",
                [published("liblib-dev", "0.2-7", "cccc")],
                plan.Decision("0.3-1", "new"),
            ),
            (
                "another package",
                [published("other", "0.3-4", "aaaa", "other")],
                plan.Decision("0.3-1", "new"),
            ),
        ]
        for name, index, expected in cases:
            with self.subTest(name):
                self.assertEqual(plan.decide(self.load(), "aaaa", index), expected)

    def test_files_continue_the_published_count(self) -> None:
        self.write("packages/media/lib/recipe", "Source: src/lib/lib.c\nMode: files\nKind: own\n")
        index = [published("liblib-dev", "7", "cccc"), published("liblib-dev", "8", "dddd")]
        self.assertEqual(plan.decide(self.load(), "aaaa", index), plan.Decision("9", "new"))

    def test_parse_index_reads_source_and_inputs(self) -> None:
        text = (
            "Package: liblib-dev\nSource: lib (0.3-1)\nVersion: 0.3-1\nFilename: ./a.deb\n"
            "X-Tvb-Inputs: aaaa\n\nPackage: lib-tools\nVersion: 0.3-1\nFilename: ./b.deb\n"
        )
        self.assertEqual(
            plan.parse_index(text),
            [
                plan.Published("liblib-dev", "0.3-1", "lib", "./a.deb", "aaaa"),
                plan.Published("lib-tools", "0.3-1", "lib-tools", "./b.deb", ""),
            ],
        )
