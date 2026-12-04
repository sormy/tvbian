"""deb822 paragraphs: the format of debian/control, a recipe and an apt index."""

from __future__ import annotations

Paragraph = dict[str, str]


def parse(text: str) -> list[Paragraph]:
    paragraphs: list[Paragraph] = []
    current: Paragraph = {}
    field = ""
    for line in text.splitlines():
        if line.startswith("#"):
            continue
        if not line.strip():
            if current:
                paragraphs.append(current)
                current = {}
            continue
        if line[0] in " \t":
            current[field] += "\n" + line.strip()
            continue
        field, _, value = line.partition(":")
        field = field.strip()
        current[field] = value.strip()
    if current:
        paragraphs.append(current)
    return paragraphs
