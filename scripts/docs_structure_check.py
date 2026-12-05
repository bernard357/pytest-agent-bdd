"""Check the structure of the documentation source against the page taxonomy.

A page is a ``*.md`` file of ``documentation/`` whose name does not start with
an underscore. ``reference.md`` is generated and excluded. The checker fails
when a sidebar group has no ``collapsed`` key (so it cannot be folded), when a
page is missing from ``.vitepress/sidebar.json``, when its H1 differs
from its sidebar label, when a step heading of a guide/procedure uses a dash,
when the last section of a reading page is not ``Next steps``, when a stub
"Moved to" section is left in place of a redirect, when a section is empty (a
heading with no content before the next same-or-higher heading), when code
fences are unbalanced (an odd number of ``` markers), or when its body exceeds
its word budget.

A page whose front matter sets ``layout: home`` is a landing page: it is exempt
from the H1 and closing-section rules, because its title and call to action come
from the ``hero`` block instead of Markdown headings.

Budgets: 600 words for ``index.md``, 1,200 for ``*-tutorial.md`` and 2,500 for
other pages, unless the front matter sets ``budget:``. Words are counted on the
body, with fenced code left out. Genres are read from the name: ``-workbook``
is a Q&A page, ``-guide`` a user guide, ``-procedure`` a structured procedure,
``-design`` a design document and ``-reference`` a reference.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEFAULT_ROOT = Path("documentation")
FENCE = re.compile(r"^```.*?^```", re.DOTALL | re.MULTILINE)
DASHED_STEP = re.compile(r"^Step \d+\s*[\u2014\u2013-]")
STUB_BODY = re.compile(r"^Moved to\b[^\n]*\]\([^)\n]*\)[^\n]*$")
STEP_GENRES = ("-guide", "-procedure")
READING_GENRES = (*STEP_GENRES, "-workbook", "-design", "-tutorial")
BUDGET_INDEX = 600
BUDGET_TUTORIAL = 1200
BUDGET_DEFAULT = 2500


def split_front_matter(text: str) -> tuple[dict[str, str], str]:
    """Return the simple front matter mapping and the body of a Markdown file."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end == -1:
        return {}, text
    meta = {}
    for line in text[4:end].splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    return meta, text[end + 4 :].lstrip("\n")


def headings(body: str, level: int) -> list[str]:
    """Return the headings of one level, ignoring fenced code and anchors."""
    prefix = "#" * level + " "
    texts = [
        line[len(prefix) :].strip()
        for line in FENCE.sub("", body).splitlines()
        if line.startswith(prefix)
    ]
    return [re.sub(r"\s*\{#[^}]*\}$", "", text) for text in texts]


def count_words(body: str) -> int:
    """Count words of a body, leaving out fenced code."""
    return len(FENCE.sub("", body).split())


def stub_sections(body: str) -> list[str]:
    """Return the H2 titles whose body is only a 'Moved to' link."""
    found = []
    for chunk in re.split(r"^## ", FENCE.sub("", body), flags=re.MULTILINE)[1:]:
        title, _, rest = chunk.partition("\n")
        if STUB_BODY.match(rest.strip()):
            found.append(title.strip())
    return found


def empty_sections(body: str) -> list[str]:
    """Return the H2/H3 titles whose section has no content of its own.

    A heading counts as empty when the next non-blank line is another heading of
    the same or higher level, or the end of the page. A heading that introduces
    deeper subsections (a parent) is not empty. Fenced code is masked so a
    section made only of a code block reads as non-empty.
    """
    lines = FENCE.sub("``CODE``", body).splitlines()
    found = []
    for i, line in enumerate(lines):
        match = re.match(r"^(#{2,3}) (.*)$", line)
        if not match:
            continue
        level = len(match.group(1))
        j = i + 1
        while j < len(lines) and not lines[j].strip():
            j += 1
        if j >= len(lines):
            found.append(match.group(2).strip())
            continue
        nxt = re.match(r"^(#+) ", lines[j])
        if nxt and len(nxt.group(1)) <= level:
            found.append(match.group(2).strip())
    return found


def unbalanced_fences(body: str) -> bool:
    """Return True when the page has an odd number of fence markers."""
    return len(re.findall(r"^```", body, re.MULTILINE)) % 2 != 0


def sidebar_entries(root: Path) -> dict[str, str]:
    """Return the label of each page linked from the sidebar, by stem."""
    sidebar = json.loads((root / ".vitepress" / "sidebar.json").read_text(encoding="utf-8"))
    entries = {}
    for group in sidebar:
        for item in group["items"]:
            link = item["link"].strip("/")
            if not link:
                continue
            label = re.sub(r"<[^>]+>", "", item["text"]).strip()
            entries[link] = label
    return entries


def unfoldable_groups(root: Path) -> list[str]:
    """Return the labels of the sidebar groups that set no ``collapsed`` key.

    VitePress shows the fold toggle of a group only when ``collapsed`` is set,
    to ``false`` (open by default) or ``true`` (folded by default).
    """
    sidebar = json.loads((root / ".vitepress" / "sidebar.json").read_text(encoding="utf-8"))
    return [group["text"] for group in sidebar if "collapsed" not in group]


def check(root: Path = DEFAULT_ROOT) -> list[str]:
    """Return the violations found in the documentation source."""
    problems: list[str] = []
    for text in unfoldable_groups(root):
        problems.append(f"sidebar.json: group '{text}' is not foldable (no 'collapsed' key)")
    labels = sidebar_entries(root)
    for path in sorted(root.glob("[!_]*.md")):
        if path.name == "reference.md":
            continue
        name, stem = path.name, path.stem
        meta, body = split_front_matter(path.read_text(encoding="utf-8"))
        label = labels.get(stem)
        if label is None and stem != "index":  # Home is linked as "/" in the sidebar.
            problems.append(f"{name}: missing from .vitepress/sidebar.json")
        h1s = headings(body, 1)
        h2s = headings(body, 2)
        home = meta.get("layout") == "home"  # Landing page: title from front matter.
        if not home:
            if not h1s:
                problems.append(f"{name}: no H1")
            elif label is not None and h1s[0] != label and meta.get("sidebar_label") != label:
                problems.append(f"{name}: H1 '{h1s[0]}' differs from sidebar label '{label}'")
        if stem.endswith(STEP_GENRES):
            for text in h2s:
                if DASHED_STEP.match(text):
                    problems.append(
                        f"{name}: step heading '{text}' should read 'Step N: <verb> <object>'"
                    )
        if not home and stem.endswith((*READING_GENRES, "-reference")) and h2s:
            expected = "See also" if stem.endswith("-reference") else "Next steps"
            if h2s[-1] != expected:
                problems.append(f"{name}: last section is '{h2s[-1]}', expected '{expected}'")
        for title in stub_sections(body):
            problems.append(f"{name}: stub section '{title}' belongs in redirects.json")
        for title in empty_sections(body):
            problems.append(f"{name}: empty section '{title}'")
        if unbalanced_fences(body):
            problems.append(f"{name}: unbalanced code fences (odd number of ``` markers)")
        budget = meta.get("budget")
        budget = (
            int(budget)
            if budget
            else (
                BUDGET_INDEX
                if stem == "index"
                else BUDGET_TUTORIAL
                if stem.endswith("-tutorial")
                else BUDGET_DEFAULT
            )
        )
        words = count_words(body)
        if words > budget:
            problems.append(f"{name}: {words} words exceeds budget of {budget}")
    for stem in labels:
        if (
            stem
            and stem != ""
            and not any(p.stem == stem for p in root.glob("[!_]*.md"))
            and stem != "reference"
        ):
            problems.append(f"sidebar.json: '{stem}' has no page in documentation/")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    problems = check(args.root)
    for problem in problems:
        print(problem)
    if problems:
        print(f"{len(problems)} documentation structure problem(s)", file=sys.stderr)
        return 1
    print("Documentation structure OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
