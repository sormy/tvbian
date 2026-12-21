#!/usr/bin/env python3
"""dtx against translate.py on every board's factory tree: the same tree, by canonical.py, and
the same report. An integration test: it needs our dtc (./build.sh tool dtc), each base's headers
and mainline dtsi, fetched or cached, and a C compiler with libfdt.

  Usage: tests/dtx_boards.py [board...]
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools/dtxpy"))
from canonical import Blob  # noqa: E402
from dtxpy import Base, Default, compile_tree, facts  # noqa: E402
from dts import Source  # noqa: E402
from fixes import fixed  # noqa: E402
from mainline import Mainline, patched_soc, pin_functions  # noqa: E402
from rules import Translation, compile_rules  # noqa: E402
from sys_config import merge  # noqa: E402
from translate import translate  # noqa: E402
from vocabulary import Vocabulary  # noqa: E402

DTX = REPO / "src/dtx"
# the generic image boots mainline only: a board kept on its vendor kernel is tried on this one
MAINLINE_FOR = {"kernel-rk3528-vendor-6.1": "kernel-rk3528-mainline-7.3"}
# the unified card's blob carries a defaults conf beside its target's, as build.sh image unified
# builds it: the card's stopgaps, which no board's base carries
CARD_DEFAULTS = {"kernel-rk3528-mainline-7.3": REPO / "image/unified.dtx.defaults.conf"}
VALUE = " = "  # a report entry's value, dtxpy's text of it, which a blob cannot give
Entry = tuple[str, str, str]


def card_defaults(target: str) -> list[Default]:
    conf = CARD_DEFAULTS.get(target)
    return Default.parse(conf.read_text()) if conf else []


def board_conf(board: str) -> dict[str, str]:
    lines = (REPO / "boards" / board.split("/")[0] / "board.conf").read_text().splitlines()
    pairs = [line.split("=", 1) for line in lines if line.startswith("BOARD_")]
    return {key: value.strip('"') for key, value in pairs}


def bases(board: str) -> tuple[str, str] | None:
    conf = board_conf(board)
    source = conf.get("BOARD_KERNEL_DTB_SOURCE", "")
    target = MAINLINE_FOR.get(source, conf.get("BOARD_KERNEL_DTB_TARGET", ""))
    translated = (REPO / "tools/dtxpy/bases" / f"{source}.translate.conf").is_file()
    return (source, target) if translated and source != target else None


def config(board: str) -> Path | None:
    """sys_config's tree, where the board's boot package keeps it apart."""
    path = REPO / "boards" / board / "factory_config.dtb"
    return path if path.is_file() else None


def known(board: str) -> list[str]:
    """The board's BOARD_FACTS, as build-dtb.sh reads them."""
    return facts(board_conf(board).get("BOARD_FACTS", ""))


def decompiled(source: str, blob: Path) -> Source:
    return Source.parse(
        subprocess.run(
            [sys.executable, str(REPO / "tools/dtxpy/dtxpy.py"), "-n", source, str(blob)],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    )


def expected(board: str, source: str, target: str, work: Path) -> tuple[Path, Counter[Entry]]:
    """translate.py's tree, its target's fixes written as build-dtb.sh writes them, compiled, and
    its report."""
    factory = decompiled(source, REPO / "boards" / board / "factory_board.dtb")
    base = Base.load(target)
    base.defaults += card_defaults(target)
    vocabulary = Vocabulary.load(source)
    sys_config = config(board)
    if sys_config:
        merge(
            factory.root,
            decompiled(source, sys_config).root,
            vocabulary.config_pins,
            Base.load(source).gpio,
        )
    mainline = Mainline(patched_soc(vocabulary.soc, vocabulary.soc_patches, base))
    functions = pin_functions(vocabulary.pin_functions, base)
    tree, report = translate(factory, vocabulary, mainline, base, functions, known(board))
    out = work / f"{board}.expected.dtb"
    out.write_bytes(compile_tree(fixed(tree.render(), base.fixes), base.root, symbols=False))
    entries: Counter[Entry] = Counter(
        (kind, what.split(VALUE)[0], place.split(VALUE)[0] or "/")
        for (kind, what), places in report.entries.items()
        for place in places
    )
    return out, entries


def actual(rules: Path, board: str, work: Path) -> tuple[Path | None, Counter[Entry], str]:
    """dtx's tree and report, from the binary main() built into work."""
    out = work / f"{board}.dtx.dtb"
    blob = REPO / "boards" / board / "factory_board.dtb"
    sys_config = config(board)
    options = ["--config", str(sys_config)] if sys_config else []
    options += [word for fact in known(board) for word in ("--fact", fact)]
    run = subprocess.run(
        [str(work / "dtx"), "translate", *options, str(rules), str(blob), str(out)],
        capture_output=True,
        text=True,
    )
    entries: Counter[Entry] = Counter(
        (kind, what, where)
        for kind, what, where in (line.split("\t") for line in run.stdout.splitlines())
    )
    return (out if run.returncode == 0 else None), entries, run.stderr.strip()


def differences(board: str, source: str, target: str, rules: Path, work: Path) -> list[str]:
    want_tree, want_report = expected(board, source, target, work)
    have_tree, have_report, error = actual(rules, board, work)
    found = [f"report, dtx only: {e}" for e in sorted((have_report - want_report).elements())]
    found += [
        f"report, translate.py only: {e}" for e in sorted((want_report - have_report).elements())
    ]
    if have_tree is None:
        return found + [f"dtx failed: {error}"]
    compared = subprocess.run(
        [
            sys.executable,
            str(REPO / "tools/dtxpy/canonical.py"),
            "--base",
            target,
            str(want_tree),
            str(have_tree),
        ],
        capture_output=True,
        text=True,
    )
    if compared.returncode:
        found += [f"tree: {line}" for line in (compared.stdout + compared.stderr).splitlines()]
    return found


def detected(blob: Path, every: list[Path], work: Path) -> str:
    """The rules dtx picks for the blob, or its refusal."""
    run = subprocess.run(
        [str(work / "dtx"), "detect", str(blob), *map(str, every)], capture_output=True, text=True
    )
    return Path(run.stdout.strip()).stem if run.returncode == 0 else run.stderr.strip()


def misdetected(boards: list[str], compiled: dict[tuple[str, str], Path], work: Path) -> list[str]:
    """Each board read by its own base's rules, and each mainline tree by none."""
    every = list(compiled.values())
    found: list[str] = []
    for board in boards:
        pair = bases(board)
        have = detected(REPO / "boards" / board / "factory_board.dtb", every, work)
        if pair is not None and have != pair[0]:
            found.append(f"{board}: detected as {have}, not {pair[0]}")
    for pair, rules in compiled.items():
        mainline = work / f"{pair[1]}.dtb"
        mainline.write_bytes(Blob.read(rules.read_bytes()).nodes["/mainline"].props["tree"])
        have = detected(mainline, every, work)
        if have in {source for source, _ in compiled}:
            found.append(f"{pair[1]}: detected as {have}")
    return found


def main() -> None:
    every = sorted(
        d.name for d in (REPO / "boards").iterdir() if (d / "factory_board.dtb").is_file()
    )
    boards = sys.argv[1:] or every
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        subprocess.run(["make", "-s", "-C", str(DTX), f"OUT={work}"], check=True)
        compiled: dict[tuple[str, str], Path] = {}
        for pair in sorted({p for p in map(bases, every) if p is not None}):
            translation = Translation.load(*pair)
            translation.target.defaults += card_defaults(pair[1])
            compiled[pair] = work / f"{pair[0]}.rules"
            compiled[pair].write_bytes(compile_rules(translation))
        wrong = misdetected(boards, compiled, work)
        failed += bool(wrong)
        print("detection: " + ("right" if not wrong else f"{len(wrong)} wrong"))
        for line in wrong:
            print(f"  {line}")
        for board in boards:
            pair = bases(board)
            if pair is None:
                print(f"{board}: no translation, skipped")
                continue
            found = differences(board, *pair, compiled[pair], work)
            failed += bool(found)
            print(f"{board}: {'same' if not found else f'{len(found)} differences'}")
            for line in found:
                print(f"  {line}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
