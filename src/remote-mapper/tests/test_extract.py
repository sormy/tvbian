"""An ext4 of key layouts inside a padded xz image, through the stream and e2tools."""

import io
import lzma
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from remote_mapper.extract import BLOCK, extract, filesystems, superblock

PADDING = 3 * BLOCK
MKE2FS = ("mke2fs", "-q", "-t", "ext4", "-b", str(BLOCK), "-L", "vendor", "-O", "^has_journal")


@unittest.skipUnless(shutil.which("mke2fs") and shutil.which("e2ls"), "needs mke2fs and e2tools")
class Extract(unittest.TestCase):
    def test_layouts_come_out_of_every_filesystem(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            content = root / "content" / "usr" / "keylayout"
            content.mkdir(parents=True)
            (content / "customer_ir_fb04.kl").write_text("key 8 POWER\n")
            (content / "Vendor_045e_Product_028e.kl").write_text("key 304 BUTTON_A\n")
            filesystem = root / "vendor.ext4"
            subprocess.run(
                [*MKE2FS, "-d", str(root / "content"), str(filesystem), "2M"],
                check=True,
            )
            image = root / "stock.img.xz"
            padding = bytes(PADDING)
            image.write_bytes(lzma.compress(padding + filesystem.read_bytes() + padding))
            out = root / "layouts"
            out.mkdir()
            found = extract(image, out)
            self.assertEqual([(f.offset, f.volume, n) for f, n in found], [(PADDING, "vendor", 1)])
            copied = out / "0-vendor" / "usr_keylayout" / "customer_ir_fb04.kl"
            self.assertEqual(copied.read_text(), "key 8 POWER\n")


class Superblock(unittest.TestCase):
    def test_a_block_without_the_magic_is_none(self) -> None:
        self.assertIsNone(superblock(bytes(BLOCK), 0))

    def test_a_short_stream_ends_without_a_filesystem(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(list(filesystems(io.BytesIO(bytes(BLOCK + 7)), Path(folder))), [])
