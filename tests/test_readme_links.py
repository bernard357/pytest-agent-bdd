"""The README is the PyPI page: a relative link breaks there, so every target is absolute."""

from __future__ import annotations

import re
from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"
LINK = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)")


def relative_links(text: str) -> list[tuple[int, str]]:
    """Line number and target of every Markdown link that is neither absolute nor an anchor."""
    found = []
    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for target in LINK.findall(line):
            if not target.startswith(("http://", "https://", "#")):
                found.append((number, target))
    return found


def test_readme_has_only_absolute_links_and_anchors():
    offenders = relative_links(README.read_text(encoding="utf-8"))
    assert not offenders, "relative links in README.md break on PyPI: " + ", ".join(
        f"line {number}: {target}" for number, target in offenders
    )


def test_checker_flags_relative_links_and_skips_code_fences():
    text = (
        "[a](docs/x.md)\n![i](img.png)\n[ok](https://x.org)\n[top](#top)\n```\n[c](code.md)\n```\n"
    )
    assert relative_links(text) == [(1, "docs/x.md"), (2, "img.png")]
