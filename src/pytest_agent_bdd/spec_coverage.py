"""Check that the `FR-xxx` requirements of a Spec Kit spec are covered by `@FR-xxx` tags.

Coverage is a set difference, not a judgement: the requirements a `spec.md` defines on
the one hand, the `@FR-xxx` tags of feature files on the other. A tag on a `Feature:`,
a `Rule:` or an `Examples:` block covers every scenario below it.

A requirement that needs no agent is checked by a unit test instead of a scenario. With
`--tests <folder>`, a test covers the requirements it names with
`@pytest.mark.requirement("<spec folder>", "FR-xxx")`. The mark names the folder of the
spec, because every spec numbers its requirements from 1.

Run it from a project: `python -m pytest_agent_bdd.spec_coverage <spec.md> <features>`.
It prints a report and exits with 0 when every requirement is covered, every tag
points at a requirement and every feature file parses, with 1 when there is a gap, and
with 2 on a missing input.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from pytest_bdd.exceptions import GherkinParseError
from pytest_bdd.gherkin_parser import get_gherkin_document

FR_ID = re.compile(r"\bFR-\d{3,}\b")
DEFINITION = re.compile(r"^\s*[-*]\s+\*\*(FR-\d{3,}(?:\s*/\s*(?:FR-)?\d{3,})*)\*\*")
CLARIFICATION = "[NEEDS CLARIFICATION"


@dataclass(frozen=True)
class CoverageReport:
    """What a spec requires and what its feature files and unit tests cover.

    `covered` and `orphans` map an id to the scenarios and the unit tests that cite it, each
    named `<file>: <scenario or test>`. `uncovered` lists the requirements nothing cites;
    `awaiting_clarification` lists those nothing cites because their definition
    still carries `[NEEDS CLARIFICATION]`, so no scenario may be drafted for them yet.
    `unreadable` maps each feature file or test file that does not parse to the reason:
    its tags are unknown, so the coverage it would bring is not counted.
    """

    spec: Path
    requirements: list[str]
    feature_files: list[Path]
    covered: dict[str, list[str]] = field(default_factory=dict)
    uncovered: list[str] = field(default_factory=list)
    awaiting_clarification: list[str] = field(default_factory=list)
    orphans: dict[str, list[str]] = field(default_factory=dict)
    unreadable: dict[str, str] = field(default_factory=dict)
    test_files: list[Path] | None = None

    @property
    def ok(self) -> bool:
        """True when no requirement is uncovered, no tag is orphaned, no file is unreadable."""
        return not self.uncovered and not self.orphans and not self.unreadable


def _sort_key(identifier: str) -> int:
    return int(identifier.split("-", 1)[1])


def _expand(part: str) -> str:
    part = part.strip()
    return part if part.startswith("FR-") else f"FR-{part}"


def read_requirements(spec: Path) -> dict[str, str]:
    """Map each `FR-xxx` id a spec defines to the text of its definition.

    A definition is a bullet that starts with the bold id, as in the Spec Kit template
    (`- **FR-001**: ...`), followed by its indented continuation lines. A bullet may define
    several ids at once (`- **FR-010/011**: ...` or `- **FR-004/FR-005**: ...`): each of them
    gets the whole text. A free-form spec without such bullets falls back to every id it
    mentions, with an empty text.
    """
    definitions: dict[str, str] = {}
    current: list[str] = []
    for line in spec.read_text(encoding="utf-8").splitlines():
        match = DEFINITION.match(line)
        if match:
            current = [_expand(part) for part in match.group(1).split("/")]
            for identifier in current:
                definitions[identifier] = line.strip()
        elif current and line.startswith((" ", "\t")) and line.strip():
            for identifier in current:
                definitions[identifier] += " " + line.strip()
        else:
            current = []
    if definitions:
        return definitions
    return {identifier: "" for identifier in FR_ID.findall(spec.read_text(encoding="utf-8"))}


def _fr_tags(tags: list) -> set[str]:
    return {tag.name.lstrip("@") for tag in tags if FR_ID.fullmatch(tag.name.lstrip("@"))}


def read_tags(path: Path, label: str) -> dict[str, list[str]]:
    """Map each `FR-xxx` tag of a feature file to the scenarios it covers.

    Raises `pytest_bdd.exceptions.GherkinParseError` when the file is not valid Gherkin.
    """
    document = get_gherkin_document(str(path))
    found: dict[str, list[str]] = {}
    if document.feature is None:
        return found

    def visit(children: list, inherited: set[str]) -> None:
        for child in children:
            if child.rule is not None:
                visit(child.rule.children, inherited | _fr_tags(child.rule.tags))
            elif child.scenario is not None:
                scenario = child.scenario
                tags = inherited | _fr_tags(scenario.tags)
                for examples in scenario.examples:
                    tags |= _fr_tags(examples.tags)
                for tag in tags:
                    found.setdefault(tag, []).append(f"{label}: {scenario.name}")

    visit(document.feature.children, _fr_tags(document.feature.tags))
    return found


def read_marks(path: Path, label: str, spec_name: str) -> dict[str, list[str]]:
    """Map each `FR-xxx` id that the tests of a file cite for a spec to these tests.

    A test cites them with `@pytest.mark.requirement("<spec folder>", "FR-xxx")`, alone or
    on its class. The file is parsed, never imported. Raises `SyntaxError` when it is not
    valid Python.
    """
    found: dict[str, list[str]] = {}
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        for mark in node.decorator_list:
            if not (
                isinstance(mark, ast.Call)
                and isinstance(mark.func, ast.Attribute)
                and mark.func.attr == "requirement"
            ):
                continue
            values = [item.value for item in mark.args if isinstance(item, ast.Constant)]
            if not values or values[0] != spec_name:
                continue
            for value in values[1:]:
                if isinstance(value, str) and FR_ID.fullmatch(value):
                    found.setdefault(value, []).append(f"{label}: {node.name}")
    return found


def check_coverage(spec: Path, features: Path, tests: Path | None = None) -> CoverageReport:
    """Compare the requirements of `spec` with what feature files and unit tests cite.

    `features` is a folder, searched recursively, or a single `.feature` file. `tests` is a
    folder of `test_*.py` files, searched recursively, or one file; without it, only the
    tags of the feature files count.
    """
    definitions = read_requirements(spec)
    if features.is_file():
        root, files = features.parent, [features]
    else:
        root, files = features, sorted(features.rglob("*.feature"))
    tagged: dict[str, list[str]] = {}
    unreadable: dict[str, str] = {}
    for path in files:
        label = path.relative_to(root).as_posix()
        try:
            found = read_tags(path, label)
        except GherkinParseError as error:
            unreadable[label] = f"line {error.line}: {error.message}"
            continue
        for tag, scenarios in found.items():
            tagged.setdefault(tag, []).extend(scenarios)

    test_files: list[Path] | None = None
    if tests is not None:
        base = tests.parent if tests.is_file() else tests
        test_files = [tests] if tests.is_file() else sorted(tests.rglob("test_*.py"))
        for path in test_files:
            label = path.relative_to(base).as_posix()
            try:
                marked = read_marks(path, label, spec.resolve().parent.name)
            except SyntaxError as error:
                unreadable[label] = f"line {error.lineno}: {error.msg}"
                continue
            for identifier, names in marked.items():
                tagged.setdefault(identifier, []).extend(names)

    requirements = sorted(definitions, key=_sort_key)
    untagged = [identifier for identifier in requirements if identifier not in tagged]
    return CoverageReport(
        spec=spec,
        requirements=requirements,
        feature_files=files,
        covered={i: tagged[i] for i in requirements if i in tagged},
        uncovered=[i for i in untagged if CLARIFICATION not in definitions[i]],
        awaiting_clarification=[i for i in untagged if CLARIFICATION in definitions[i]],
        orphans={i: tagged[i] for i in sorted(set(tagged) - set(definitions), key=_sort_key)},
        unreadable=unreadable,
        test_files=test_files,
    )


def render_report(report: CoverageReport) -> str:
    """Render a report as plain text, one block per verdict."""
    lines = [
        f"{report.spec} — {len(report.requirements)} requirements, "
        f"{len(report.feature_files)} feature files"
        + (f", {len(report.test_files)} test files" if report.test_files is not None else ""),
        f"covered: {len(report.covered)}",
    ]
    for identifier, scenarios in report.covered.items():
        lines += [f"  {identifier}  {scenario}" for scenario in scenarios]
    lines.append(f"uncovered: {len(report.uncovered)}")
    lines += [f"  {identifier}" for identifier in report.uncovered]
    lines.append(f"awaiting clarification: {len(report.awaiting_clarification)}")
    lines += [f"  {identifier}" for identifier in report.awaiting_clarification]
    lines.append(f"orphan tags: {len(report.orphans)}")
    for identifier, scenarios in report.orphans.items():
        lines += [f"  @{identifier}  {scenario}" for scenario in scenarios]
    if report.unreadable:
        lines.append(f"unreadable files: {len(report.unreadable)}")
        lines += [f"  {label}  {reason}" for label, reason in report.unreadable.items()]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Print the coverage report of a spec and return the exit code."""
    parser = argparse.ArgumentParser(
        prog="python -m pytest_agent_bdd.spec_coverage",
        description="Check that scenarios or unit tests cite the FR-xxx requirements of a spec.",
    )
    parser.add_argument("spec", type=Path, help="the spec.md file")
    parser.add_argument("features", type=Path, help="a folder of feature files, or one file")
    parser.add_argument(
        "--tests",
        type=Path,
        help="a folder of unit tests, or one file, whose requirement marks count too",
    )
    arguments = parser.parse_args(argv)
    # A spec that needs no agent may be checked by unit tests alone, without feature files.
    needed = arguments.features if arguments.tests is None else arguments.tests
    for path in (arguments.spec, needed):
        if not path.exists():
            print(f"not found: {path}", file=sys.stderr)
            return 2
    report = check_coverage(arguments.spec, arguments.features, arguments.tests)
    print(render_report(report))
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
