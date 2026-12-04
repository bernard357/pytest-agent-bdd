"""Check the front matter of every skill so an agent loader can read it.

A skills root holds one folder per skill, each with a ``SKILL.md`` whose opening block
is a YAML front matter carrying at least ``name`` and ``description``. The description
is the routing signal, and a loader that cannot parse it drops the skill in silence:
one agent reports ``Nested mappings are not allowed in compact mappings`` at the start
of the value, PyYAML reports ``mapping values are not allowed here`` at the offending
colon. Both refuse the same file, written as a plain scalar whose indented continuation
carries ``: `` — as in ``Triggers: gherkin from spec``. Write the description as a
folded block scalar (``description: >``) and the whole block reads as text.

The checker fails when a folder holds no ``SKILL.md``, when its front matter is absent,
unclosed or does not parse, when it is not a mapping, when ``name`` is missing or
differs from the folder, when ``description`` is missing, not a string or empty, or
when it exceeds 1024 characters. A parse error carries the line and column inside the
front matter block, the way a loader reports it.

Usage: ``python scripts/skills_frontmatter_check.py [--root skills]``
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import yaml

DEFAULT_ROOT = Path("skills")
MAX_DESCRIPTION = 1024
SKIP_DIRS = {"__pycache__", "node_modules"}


def skill_folders(root: Path) -> list[Path]:
    """Return the candidate skill folders of a root, in name order."""
    if not root.is_dir():
        return []
    return [
        path
        for path in sorted(root.iterdir())
        if path.is_dir() and not path.name.startswith(".") and path.name not in SKIP_DIRS
    ]


def front_matter(text: str) -> tuple[str | None, str | None]:
    """Return the YAML block of a SKILL.md, or the reason it has none."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "SKILL.md has no front matter"
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return "\n".join(lines[1:index]), None
    return None, "front matter is not closed by a --- line"


def parse_error(exc: yaml.YAMLError) -> str:
    """Render a YAML failure the way a loader reports it: the problem, then its offset."""
    problem = getattr(exc, "problem", None) or str(exc).splitlines()[0]
    mark = getattr(exc, "problem_mark", None)
    if mark is None:
        return problem
    return f"{problem} (line {mark.line + 1}, column {mark.column + 1})"


def check_keys(name: str, meta: dict[str, Any]) -> list[str]:
    """Return the front-matter convention violations of one parsed skill."""
    problems: list[str] = []
    skill_name = meta.get("name")
    if skill_name is None:
        problems.append(f"{name}: missing name")
    elif not isinstance(skill_name, str) or skill_name != name:
        problems.append(f"{name}: name {skill_name!r} differs from the folder")
    description = meta.get("description")
    if description is None:
        problems.append(f"{name}: missing description")
        return problems
    if not isinstance(description, str):
        problems.append(f"{name}: description is not a string")
        return problems
    folded = " ".join(description.split())
    if not folded:
        problems.append(f"{name}: description is empty")
    elif len(folded) > MAX_DESCRIPTION:
        problems.append(
            f"{name}: description has {len(folded)} characters, the limit is {MAX_DESCRIPTION}"
        )
    return problems


def load_skill(folder: Path) -> tuple[dict[str, Any] | None, list[str]]:
    """Return the front matter of one skill folder and the problems found reading it."""
    path = folder / "SKILL.md"
    if not path.is_file():
        return None, [f"{folder.name}: no SKILL.md"]
    block, problem = front_matter(path.read_text(encoding="utf-8"))
    if problem or block is None:
        return None, [f"{folder.name}: {problem}"]
    try:
        meta = yaml.safe_load(block)
    except yaml.YAMLError as exc:
        return None, [f"{folder.name}: front matter does not parse: {parse_error(exc)}"]
    if not isinstance(meta, dict):
        return None, [f"{folder.name}: front matter is not a mapping"]
    return meta, check_keys(folder.name, meta)


def check(root: Path = DEFAULT_ROOT) -> list[str]:
    """Return the violations found across a skills root."""
    folders = skill_folders(root)
    if not folders:
        return [f"{root.name}: no skill folder found"]
    problems: list[str] = []
    for folder in folders:
        _, found = load_skill(folder)
        problems.extend(found)
    return problems


def report(root: Path) -> list[str]:
    """Return one line per skill with the length of its description."""
    lines: list[str] = []
    for folder in skill_folders(root):
        meta, _ = load_skill(folder)
        if meta and isinstance(meta.get("description"), str):
            length = len(" ".join(meta["description"].split()))
            lines.append(f"{folder.name}: description has {length} characters")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    problems = check(args.root)
    for problem in problems:
        print(problem)
    if problems:
        print(f"{len(problems)} skills front matter problem(s)", file=sys.stderr)
        return 1
    for line in report(args.root):
        print(line)
    skills = len(skill_folders(args.root))
    print(f"Skills front matter OK ({skills} skill{'s' if skills != 1 else ''})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
