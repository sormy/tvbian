"""Build-Depends reduced as dpkg reduces it, checked against dpkg's own Dpkg::Deps where it runs."""

from __future__ import annotations

import shutil
import subprocess
import unittest

from tests.repo_fixture import RepoTestCase
from tests.test_rebuild import APP, APP_RECIPE
from tvb_build import recipe

ARCHITECTURE = "arm64"
BUILD_DEPENDS = (
    "always, tests <!nocheck>, docs <!nodoc>, cross <cross>, either <!nocheck> <cross>,"
    " both <!nocheck !nodoc>, twice, twice <!nocheck>, x86 [amd64 i386], not-arm [!arm64 !armhf],"
    " on-arm [linux-arm64], not-x86 [!amd64], x86-tests [amd64] <!nocheck>, first | second,"
    " x86-first [amd64] | fallback, tested <!nocheck> | untested, wild-arm [any-arm64],"
    " wild-linux [linux-any], wild-any [any], wild-x86 [any-amd64], not-linux [!linux-any],"
    " versioned (>= 1.0) [arm64] <!nocheck>"
)
PROFILE_SETS = [[], ["nocheck"], ["nocheck", "cross"], ["nodoc"], ["nocheck", "nodoc"]]
# each group reduced by architecture and profiles, then its first alternative's name
REDUCE = """
use Dpkg::Deps;
my ($arch, $text, @profiles) = @ARGV;
my $deps = deps_parse($text, build_dep => 1, reduce_arch => 1, host_arch => $arch,
                      build_profiles => [@profiles], reduce_profiles => 1);
for my $group ($deps->get_deps()) {
    my @alternatives = $group->can("get_deps") ? $group->get_deps() : ($group);
    print $alternatives[0]->{package}, "\\n";
}
"""


def dpkg_deps_here() -> bool:
    if not shutil.which("perl"):
        return False
    probe = subprocess.run(["perl", "-MDpkg::Deps", "-e", "1"], capture_output=True, check=False)
    return probe.returncode == 0


@unittest.skipUnless(dpkg_deps_here(), "dpkg's Dpkg::Deps is not here")
class DpkgReduction(RepoTestCase):
    def test_what_a_build_installs_is_dpkg_s(self) -> None:
        self.write(f"{APP}/recipe", APP_RECIPE)
        self.write(
            f"{APP}/debian/control",
            f"Source: app\nBuild-Depends: {BUILD_DEPENDS}\n\nPackage: app\nArchitecture: any\n",
        )
        self.write("src/app/Makefile", "VERSION = 1.0\n")
        self.write("src/app/app.c", "int app;\n")
        app = recipe.load(self.root, self.root / APP)
        for profiles in PROFILE_SETS:
            with self.subTest(profiles=profiles):
                reduced = subprocess.run(
                    ["perl", "-e", REDUCE, ARCHITECTURE, BUILD_DEPENDS, *profiles],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                dpkg_s = set(reduced.stdout.split())
                self.assertEqual(app.build_depends_under(profiles, ARCHITECTURE), dpkg_s)
