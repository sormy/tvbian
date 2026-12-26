"""A source's whole-dts folders, from its patching config."""

import hashlib
import tempfile
import unittest
from pathlib import Path

from patch_sweep import sweep

YAML = """config:
  # just info stuff
  name: meson64-6.18
  dts-directories:
    - { source: "dt", target: "arch/arm64/boot/dts/amlogic" }
    - { source: "dt_32", target: "arch/arm/boot/dts/allwinner" }
"""

ENTRY: sweep.PathEntry = {
    "path": "patch/kernel/archive/meson64-6.18",
    "family": "amlogic",
    "line": "6.18",
}


def folder_of(root: Path, yaml: str | None, files: dict[str, str]) -> Path:
    folder = root / "archive"
    folder.mkdir(parents=True, exist_ok=True)
    if yaml is not None:
        (folder / "0000.patching_config.yaml").write_text(yaml)
    for name, content in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    return folder


class Dts(unittest.TestCase):
    def test_only_arm64_targets_survive(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            folder = folder_of(root, YAML, {})
            directories = sweep.dts_directories(folder)
        self.assertEqual(directories, [("dt", "arch/arm64/boot/dts/amlogic")])

    def test_a_folder_without_the_config_has_none(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            without = folder_of(root, None, {})
            empty = folder_of(root, "", {})
            no_key = folder_of(root, "config:\n  name: x\n", {})
        self.assertEqual([sweep.dts_directories(f) for f in (without, empty, no_key)], [[], [], []])

    def test_dts_files_at_their_target_with_their_place_kept(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            folder = folder_of(
                root,
                YAML,
                {
                    "dt/x.dts": "/dts/x;\n",
                    "dt/sub/y.dtsi": "/dts/y;\n",
                    "dt/z.dts.disabled": "/dts/z;\n",
                },
            )
            patches = sweep.dts_files("armbian", folder, ENTRY)
            found = [(p.subject, p.files, p.family, p.line) for p in patches]
            keys = [p.key for p in patches]
        self.assertEqual(
            found,
            [
                # sorted by path, so the subfolder's file comes first
                ("add y.dtsi", ("arch/arm64/boot/dts/amlogic/sub/y.dtsi",), "amlogic", "6.18"),
                ("add x.dts", ("arch/arm64/boot/dts/amlogic/x.dts",), "amlogic", "6.18"),
            ],
        )
        self.assertEqual(keys[0], hashlib.sha1(b"/dts/y;\n").hexdigest()[:16])


if __name__ == "__main__":
    unittest.main()
