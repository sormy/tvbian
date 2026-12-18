"""tools/patchsweep: a patch's subject, key, kind and family."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "patchsweep"))
import sweep  # noqa: E402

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


def test_subject_drops_the_tags_and_joins_its_lines():
    assert sweep.subject_of(PATCH, "x") == "drm/lima: flush the L2 cache after growing the heap"


def test_subject_falls_back_to_the_name():
    assert sweep.subject_of("no header", "file-name") == "file-name"


def test_key_ignores_context_and_whitespace():
    moved = PATCH.replace("@@ -1,3 +1,4 @@", "@@ -9,3 +9,4 @@").replace("+b", "+  b")
    assert sweep.added_lines_key(PATCH) == sweep.added_lines_key(moved)


@pytest.mark.parametrize(
    "files, kind",
    [
        (("arch/arm64/boot/dts/rockchip/rk3528-board.dts",), "board-dts"),
        (("arch/arm64/boot/dts/rockchip/rk3528.dtsi",), "soc-dtsi"),
        (("Documentation/devicetree/bindings/x.yaml",), "bindings"),
        (("drivers/gpu/drm/lima/lima_gp.c",), "drivers/gpu/drm"),
        (("drivers/watchdog/dw_wdt.c",), "drivers/watchdog"),
        (("sound/soc/rockchip/sai.c",), "sound/soc"),
    ],
)
def test_kind(files, kind):
    assert sweep.kind_of(files) == kind


@pytest.mark.parametrize(
    "files, declared, family",
    [
        (("drivers/gpu/drm/rockchip/vop2.c",), "all", "rockchip"),
        (("drivers/staging/media/meson/vdec/vdec.c",), "all", "amlogic"),
        (("drivers/mmc/host/sunxi-mmc.c",), "all", "allwinner"),
        (("drivers/gpu/drm/lima/lima_gp.c",), "all", "kernel"),
        (("drivers/gpu/drm/lima/lima_gp.c",), "amlogic", "amlogic"),
    ],
)
def test_family(files, declared, family):
    assert sweep.family_of(files, declared) == family


def test_ordered_follows_series_conf(tmp_path):
    for name in ("a.patch", "b.patch"):
        (tmp_path / name).write_text(PATCH)
    (tmp_path / "series.conf").write_text("# order\nb.patch\n-a.patch\nmissing.patch\n")
    assert [p.name for p in sweep.ordered(tmp_path)] == ["b.patch", "a.patch"]


def test_ordered_by_path_without_series(tmp_path):
    (tmp_path / "sub").mkdir()
    for name in ("sub/a.patch", "b.patch"):
        (tmp_path / name).write_text(PATCH)
    assert [p.name for p in sweep.ordered(tmp_path)] == ["b.patch", "a.patch"]
