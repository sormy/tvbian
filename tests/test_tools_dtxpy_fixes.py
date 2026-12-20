"""tools/dtxpy/fixes.py: a base's fixes written into each tree on it, once, and never over another
value."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/dtxpy"))
from dtxpy import Fix  # noqa: E402
from fixes import fixed  # noqa: E402

DOMAIN = "<&power RK3528_PD_RKVENC>"
ENCODER = Fix("rockchip,rkv-encoder-rk3528", "power-domains", DOMAIN)
IOMMU = Fix("iommu@ff78f000", "power-domains", DOMAIN)
RESETS = Fix(
    "rockchip,rkv-encoder-rk3528",
    "resets",
    "<&cru SRST_ARESETN_RKVENC>, <&cru SRST_HRESETN_RKVENC>, <&cru SRST_ARESETN_RKVENC_BIU>",
    "<&cru SRST_ARESETN_RKVENC>, <&cru SRST_HRESETN_RKVENC>",
)

TREE = """/ {
\tcompatible = "rockchip,rk3528";

\trkvenc: rkvenc@ff780000 {
\t\tcompatible = "rockchip,rkv-encoder-rk3528", "rockchip,rkv-encoder-v2";
\t\tresets = <&cru SRST_ARESETN_RKVENC>,
\t\t         <&cru SRST_HRESETN_RKVENC>;
\t\tstatus = "okay";
\t};

\trkvenc_mmu: iommu@ff78f000 {
\t\tcompatible = "rockchip,iommu-v2";
\t\t#iommu-cells = <0>;
\t};
};
"""


class Fixes(unittest.TestCase):
    def test_by_compatible_before_status_and_by_name_at_the_end(self) -> None:
        out = fixed(TREE, [ENCODER, IOMMU])
        self.assertIn(
            f'\t\t         <&cru SRST_HRESETN_RKVENC>;\n\t\tpower-domains = {DOMAIN};\n\t\tstatus = "okay";',
            out,
        )
        self.assertIn(f"\t\t#iommu-cells = <0>;\n\t\tpower-domains = {DOMAIN};\n\t}};", out)
        self.assertEqual(out.count("power-domains"), 2)

    def test_a_tree_carrying_it_already_unchanged(self) -> None:
        once = fixed(TREE, [ENCODER, IOMMU])
        self.assertEqual(fixed(once, [ENCODER, IOMMU]), once)

    def test_another_value_stops(self) -> None:
        other = fixed(TREE, [Fix(ENCODER.node, ENCODER.prop, "<&power RK3528_PD_VPU>")])
        with self.assertRaises(SystemExit):
            fixed(other, [ENCODER])

    def test_a_fix_matching_no_node_stops(self) -> None:
        with self.assertRaises(SystemExit):
            fixed(TREE, [Fix("rockchip,rkv-decoder-rk3528", "power-domains", DOMAIN)])

    def test_over_the_vendor_value_replaces_its_lines(self) -> None:
        out = fixed(TREE, [RESETS])
        self.assertIn(f"\t\tresets = {RESETS.value};\n\t\tstatus", out)
        self.assertNotIn("SRST_HRESETN_RKVENC>;", out)
        self.assertEqual(fixed(out, [RESETS]), out)

    def test_over_another_value_stops(self) -> None:
        other = Fix(RESETS.node, RESETS.prop, RESETS.value, "<&cru SRST_ARESETN_RKVENC>")
        with self.assertRaises(SystemExit):
            fixed(TREE, [other])

    def test_no_fixes_leaves_the_tree(self) -> None:
        self.assertEqual(fixed(TREE, []), TREE)


if __name__ == "__main__":
    unittest.main()
