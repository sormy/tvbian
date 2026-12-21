#!/usr/bin/env python3
"""Compile a translation into the rules blob dtx applies: a flattened device tree holding the
source base's vocabulary, mainline's SoC tree compiled, and the reference model of the vendor's
dialect. The format is in src/dtx/README.md.

  Usage: rules.py <source base> <target base> <out.rules>
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

from canonical import Blob
from dtxpy import DROP, MESON_AO, MESON_EE, Base, Default, compile_tree
from dts import Node, Source, walk
from mainline import patched_soc, pin_functions
from references import ENTRIES, REFERENCES, Dialect
from vocabulary import Rule, Vocabulary

FORMAT = 5
OMIT_IF_NO_REF = "/omit-if-no-ref/"
# rules whose arguments are DTS value text, compiled ahead so dtx needs no DTS parser
IMPLIES = "implies"
CLOCK_AS = "as"
PWRSEQ = "pwrseq"


@dataclass
class Translation:
    """What a rules blob is compiled from."""

    source: Base  # the factory tree's base: its vocabulary, its reference properties
    target: Base  # the base the translated tree is written against: its headers
    vocabulary: Vocabulary
    mainline: Node  # mainline's SoC tree, as translate.py completes against it
    functions: dict[str, set[str]] = field(default_factory=dict)  # each pin's mux functions

    @staticmethod
    def load(source: str, target: str) -> Translation:
        vocabulary = Vocabulary.load(source)
        base = Base.load(target)
        return Translation(
            Base.load(source),
            base,
            vocabulary,
            patched_soc(vocabulary.soc, vocabulary.soc_patches, base).root,
            pin_functions(vocabulary.pin_functions, base),
        )

    @cached_property
    def defines(self) -> dict[str, int]:
        return self.source.defines()

    @cached_property
    def target_defines(self) -> dict[str, int]:
        return self.target.defines()

    def renumbered(self, prefixes: tuple[str, ...]) -> list[int]:
        """Each number dtxpy writes as its one name under prefixes, which the target's headers
        number apart: vendor value, then target value, as the translated text compiles."""
        pairs: list[int] = []
        for value, found in sorted(named(self.source, self.defines, prefixes).items()):
            moved = self.target_defines.get(found[0]) if len(found) == 1 else None
            if moved is not None and moved != value:
                pairs += [value, moved]
        return pairs

    def clock_cell(self, label: str, value: int) -> int:
        """A clock cell as dtx reads it, renumbered by the cells rules of clocks: those of the
        provider the label names, if one has its name, else all of them, which must agree."""
        rules = [r for r in self.source.cells if "clocks" in r.props]
        rules = rules if "cells" in self.source.renderers else []
        own = [r for r in rules if r.provider.split("@")[0] == label]
        seen: set[int] = set()
        for rule in own or rules:
            pairs = self.renumbered(rule.prefixes)
            seen.add(dict(zip(pairs[::2], pairs[1::2])).get(value, value))
        if len(seen) > 1:
            raise SystemExit(f"clock {label}:{value}: providers renumber it apart")
        return seen.pop() if seen else value


@dataclass
class Value:
    """A DTS value compiled: its bytes, and the label each phandle cell names, by byte offset."""

    data: bytes
    refs: list[tuple[int, str]] = field(default_factory=list)


def quoted(words: list[str]) -> str:
    return ", ".join(json.dumps(w) for w in words)


def bytestring(blob: bytes) -> str:
    return "[" + " ".join(f"{b:02x}" for b in blob) + "]"


def value_lines(value: Value) -> list[str]:
    lines = [f"\t\t\tvalue = {bytestring(value.data)};"]
    if value.refs:
        lines.append(f"\t\t\tvalue-at = <{' '.join(str(at) for at, _ in value.refs)}>;")
        lines.append(f"\t\t\tvalue-labels = {quoted([label for _, label in value.refs])};")
    return lines


def rule_node(name: str, rule: Rule, value: Value | None, pattern: str) -> list[str]:
    lines = [f"\t\t{name} {{", f"\t\t\tpattern = {json.dumps(pattern)};"]
    lines.append(f"\t\t\taction = {json.dumps(rule.action)};")
    if rule.args:
        lines.append(f"\t\t\targs = {quoted(rule.args)};")
    if rule.scope:
        lines.append(f"\t\t\tscope = {json.dumps(rule.scope)};")
    if value is not None:
        lines += value_lines(value)
    return lines + ["\t\t};"]


def value_text(rule: Rule) -> str | None:
    """The DTS value a rule writes, where its arguments are one: an implied property's, a Wi-Fi
    power sequence's clock parent."""
    if rule.action == IMPLIES:
        return " ".join(rule.args[1:])
    if rule.action == PWRSEQ and rule.args:
        return f"<{' '.join(rule.args)}>"
    return None


def clock_value(rule: Rule) -> str:
    if any("{" in a for a in rule.args):
        raise SystemExit(f"clock {rule.text}: a clock spec with captures cannot be compiled")
    return f"<{' '.join(rule.args)}>"


def compiled_values(texts: list[str], base: Base) -> list[Value]:
    """Each DTS value as bytes, compiled as one plugin whose __fixups__ name each label's place."""
    lines = ["/dts-v1/;", "/plugin/;", *[f"#include <{h}>" for h in base.headers], "/ {"]
    for index, text in enumerate(texts):
        lines.append(f"\tvalue-{index} {{ value{' = ' + text if text else ''}; }};")
    blob = Blob.read(compile_tree("\n".join(lines + ["};"]) + "\n", base.root, symbols=True))
    values = [Value(blob.nodes[f"/value-{i}"].props["value"]) for i in range(len(texts))]
    fixups = blob.nodes.get("/__fixups__")
    for label, places in fixups.props.items() if fixups else []:
        for place in places.decode().rstrip("\0").split("\0"):
            node, _, offset = place.rsplit(":", 2)
            values[int(node.removeprefix("/value-"))].refs.append((int(offset), label))
    for value in values:
        value.refs.sort()
    return values


def clock_pattern(rule: Rule, translation: Translation) -> str:
    """A clock's <label>:<cell> with the cell as the number dtx reads."""
    label, colon, cell = rule.pattern.text.partition(":")
    if not colon or "{" in cell:
        return rule.pattern.text
    defines = translation.defines
    value = defines[cell] if cell in defines else int(cell, 0)
    return f"{label}:{translation.clock_cell(label, value)}"


def rule_lists(translation: Translation) -> list[str]:
    vocabulary = translation.vocabulary
    valued = [r for r in vocabulary.props + vocabulary.nodes if value_text(r) is not None]
    clocks = [r for r in vocabulary.clocks if r.action == CLOCK_AS]
    texts = [value_text(r) or "" for r in valued] + [clock_value(r) for r in clocks]
    compiled = compiled_values(texts, translation.target) if texts else []
    values = {id(r): v for r, v in zip(valued + clocks, compiled)}
    patterns = {id(r): clock_pattern(r, translation) for r in vocabulary.clocks}
    lists: dict[str, list[Rule]] = {
        "names": vocabulary.names,
        "labels": vocabulary.labels,
        "values": vocabulary.values,
        "nodes": vocabulary.nodes,
        "props": vocabulary.props,
        "clocks": vocabulary.clocks,
        "states": vocabulary.states,
        "also": vocabulary.also,
    }
    lines: list[str] = []
    for name, rules in lists.items():
        lines.append(f"\t{name} {{")
        for index, rule in enumerate(rules):
            pattern = patterns.get(id(rule), rule.pattern.text)
            lines += rule_node(f"rule-{index}", rule, values.get(id(rule)), pattern)
        lines.append("\t};")
    return lines


def vocabulary_node(translation: Translation) -> list[str]:
    vocabulary = translation.vocabulary
    lines = ["\tvocabulary {"]
    if vocabulary.pin_group:
        lines.append(f"\t\tpin-group = {quoted(vocabulary.pin_group)};")
    if vocabulary.config_pins:
        lines.append(f"\t\tconfig-pins = {quoted(vocabulary.config_pins)};")
    # translate.py reads a vendor OPP row's rate only where dtxpy wrote it as one 64-bit number
    if "opp-hz" in translation.source.renderers:
        lines.append("\t\topp-hz-rendered;")
    lines.append("\t\tcompatibles {")
    for index, (vendor, mainline) in enumerate(vocabulary.compatibles.items()):
        names = f" mainline = {quoted(mainline)};" if mainline else ""
        lines.append(f"\t\t\tmap-{index} {{ vendor = {json.dumps(vendor)};{names} }};")
    lines += ["\t\t};", "\t\tcells {"]
    for index, (node, (address, size)) in enumerate(vocabulary.cells.items()):
        cells = f"node = {json.dumps(node)}; cells = <{address} {size}>;"
        lines.append(f"\t\t\tcells-{index} {{ {cells} }};")
    return lines + ["\t\t};", "\t};"]


def mainline_node(translation: Translation) -> list[str]:
    """Mainline's SoC tree compiled with every node kept, and the paths of those dtc would drop
    unless referenced: dtx drops them itself once it knows what references them. Compiled as a
    plugin, so dtc lists every reference the dtsi wrote in __local_fixups__."""
    omitted: list[str] = []
    for path, node in walk(translation.mainline):
        if OMIT_IF_NO_REF in node.lead:
            omitted.append(path)
            node.lead = [line for line in node.lead if line != OMIT_IF_NO_REF]
    head = [f"#include <{h}>" for h in translation.target.headers]
    text = Source(["/dts-v1/;", "/plugin/;", *head, ""], translation.mainline).render()
    tree = compile_tree(text, translation.target.root, symbols=False)
    lines = ["\tmainline {", f"\t\ttree = {bytestring(tree)};"]
    if omitted:
        lines.append(f"\t\tomit-if-no-ref = {quoted(omitted)};")
    return lines + ["\t};"]


def dialect_node(name: str, dialect: Dialect) -> list[str]:
    lines = [f"\t\t{name} {{"]
    for key, words in (("gpio", sorted(dialect.gpio)), ("bare", list(dialect.bare))):
        if words:
            lines.append(f"\t\t\t{key} = {quoted(words)};")
    return lines + ["\t\t};"]


def references_node(translation: Translation) -> list[str]:
    """The binding knowledge references.py holds, and the vendor dialect's own reference
    properties: mainline's references dtx reads from __local_fixups__."""
    lines = ["\treferences {"]
    for name, layout in REFERENCES.items():
        kind = f"fixed = <{layout}>" if isinstance(layout, int) else f"cells = {json.dumps(layout)}"
        lines.append(f"\t\t{name} {{ {kind}; }};")
    for name, (size, at) in ENTRIES.items():
        lines.append(f"\t\t{name} {{ entries = <{size} {at}>; }};")
    return lines + dialect_node("vendor", translation.source.dialect) + ["\t};"]


def named(base: Base, defines: dict[str, int], prefixes: tuple[str, ...]) -> dict[int, list[str]]:
    """Each number and the names dtxpy can write it as under prefixes, as its Renderer looks one up:
    a prefix ending in .h limits the names to those that header declares."""
    headers = tuple(p for p in prefixes if p.endswith(".h"))
    starts = tuple(p for p in prefixes if not p.endswith(".h"))
    table: dict[int, list[str]] = {}
    for name, value in defines.items():
        if (not starts or name.startswith(starts)) and (
            not headers or base.declared.get(name) in headers
        ):
            table.setdefault(value, []).append(name)
    return table


def cells(numbers: list[int]) -> str:
    return f"<{' '.join(str(n) for n in numbers)}>"


def renumber_node(translation: Translation) -> list[str]:
    """The cells dtxpy names that mainline's headers number apart: a base's cells rules, after a
    reference to their provider, and Meson's pins by bank."""
    source = translation.source
    lines = ["\trenumber {"]
    for index, rule in enumerate(source.cells if "cells" in source.renderers else []):
        pairs = translation.renumbered(rule.prefixes)
        if pairs:
            lines.append(
                f"\t\tcells-{index} {{ provider = {json.dumps(rule.provider)}; "
                f"props = {quoted(rule.props)}; table = {cells(pairs)}; }};"
            )
    if {"meson-gpio", "gpio-flags"} <= source.renderers:
        ee, ao = translation.renumbered(MESON_EE), translation.renumbered(MESON_AO)
        lines.append(f"\t\tmeson-gpio {{ ee = {cells(ee)}; ao = {cells(ao)}; }};")
    return lines + ["\t};"]


def defaults_node(target: Base) -> list[str]:
    """The target's defaults, then its fixes, in order: a value compiled, an alias's label, or a
    drop. A fix's value is written whatever the vendor's: fixes.py checks that on known boards."""
    defaults = target.defaults + [Default(f.node, f.prop, f.value) for f in target.fixes]
    valued = [d for d in defaults if d.value != DROP and not d.value.startswith("&")]
    compiled = compiled_values([d.value for d in valued], target) if valued else []
    values = {id(d): v for d, v in zip(valued, compiled)}
    lines = ["\tdefaults {"]
    for index, default in enumerate(defaults):
        lines.append(f"\t\tdefault-{index} {{")
        lines.append(f"\t\t\tnode = {json.dumps(default.node)};")
        lines.append(f"\t\t\tprop = {json.dumps(default.prop)};")
        if default.fact:
            lines.append(f"\t\t\tfact = {json.dumps(default.fact)};")
        if default.value == DROP:
            lines.append("\t\t\tdrop;")
        elif id(default) in values:
            lines += value_lines(values[id(default)])
        else:
            lines.append(f"\t\t\tpath-label = {json.dumps(default.value[1:])};")
        lines.append("\t\t};")
    return lines + ["\t};"]


def pins_node(functions: dict[str, set[str]]) -> list[str]:
    lines = ["\tpin-functions {"]
    for pin, names in sorted(functions.items()):
        lines.append(f"\t\t{pin} = {quoted(sorted(names))};")
    return lines + ["\t};"]


def compile_rules(translation: Translation) -> bytes:
    lines = ["/dts-v1/;", "", "/ {", f"\tdtx-rules = <{FORMAT}>;"]
    lines.append(f"\tsource = {json.dumps(translation.source.name)};")
    lines.append(f"\ttarget = {json.dumps(translation.target.name)};")
    lines.append("\tdetect {")
    for index, (kind, words) in enumerate(translation.vocabulary.detect):
        lines.append(f"\t\tdetect-{index} {{ {kind} = {quoted(words)}; }};")
    lines.append("\t};")
    lines += vocabulary_node(translation)
    lines += rule_lists(translation)
    lines += mainline_node(translation)
    lines += references_node(translation)
    lines += renumber_node(translation)
    lines += pins_node(translation.functions)
    lines += defaults_node(translation.target)
    lines.append("};")
    return compile_tree("\n".join(lines) + "\n", translation.target.root, symbols=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", help="the factory tree's base, whose translate.conf to compile")
    parser.add_argument("target", help="the base the translated tree is written against")
    parser.add_argument("out", help="the rules blob to write")
    parser.add_argument(
        "--defaults",
        action="append",
        default=[],
        help="a defaults conf this blob alone adds to the target's, as its tree's last lines",
    )
    args = parser.parse_args()
    translation = Translation.load(args.source, args.target)
    for path in args.defaults:
        translation.target.defaults += Default.parse(Path(path).read_text())
    rules = compile_rules(translation)
    Path(args.out).write_bytes(rules)


if __name__ == "__main__":
    main()
