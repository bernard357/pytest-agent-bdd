"""The skills front-matter checker keeps every SKILL.md loadable by an agent."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "skills_frontmatter_check.py"
REPO_SKILLS = Path(__file__).resolve().parent.parent / "skills"

CLEAN = """---
name: {name}
description: >
  Draft Gherkin feature files from a specification. Triggers: gherkin from spec.
---

# {title}

Body.
"""


def _load():
    spec = importlib.util.spec_from_file_location("skills_frontmatter_check", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def checker():
    return _load()


@pytest.fixture
def skills(tmp_path: Path) -> Path:
    """A skills root holding one valid skill."""
    root = tmp_path / "skills"
    alpha = root / "alpha"
    alpha.mkdir(parents=True)
    (alpha / "SKILL.md").write_text(CLEAN.format(name="alpha", title="Alpha"), encoding="utf-8")
    return root


def write(root: Path, name: str, front_matter: str) -> Path:
    """Add a skill folder whose front matter is given verbatim."""
    folder = root / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(f"{front_matter}\n# {name}\n\nBody.\n", encoding="utf-8")
    return folder


def test_a_valid_root_has_no_problems(checker, skills: Path) -> None:
    assert checker.check(skills) == []


def test_the_shipped_skills_load(checker) -> None:
    assert checker.check(REPO_SKILLS) == []


def test_a_folded_description_may_carry_a_colon(checker, skills: Path) -> None:
    write(
        skills,
        "folded",
        "---\nname: folded\ndescription: >\n  Use when asked. Triggers: draft, bind steps.\n---",
    )
    assert checker.check(skills) == []


def test_a_plain_multiline_description_with_a_colon_is_rejected(checker, skills: Path) -> None:
    # Regression for #43: the value starts on the key line, so the indented
    # "Triggers: " below reads as a nested mapping and the file does not parse.
    write(
        skills,
        "broken",
        "---\nname: broken\ndescription: Draft feature files from a spec\n"
        "  with stories. Triggers: gherkin from spec.\n---",
    )
    problems = checker.check(skills)
    assert len(problems) == 1
    assert problems[0].startswith("broken: front matter does not parse:")
    assert "mapping values are not allowed here" in problems[0]
    assert "line 3, column 25" in problems[0]


def test_a_missing_front_matter_is_rejected(checker, skills: Path) -> None:
    write(skills, "bare", "# bare\n")
    assert "bare: SKILL.md has no front matter" in checker.check(skills)


def test_an_unterminated_front_matter_is_rejected(checker, skills: Path) -> None:
    write(skills, "open", "---\nname: open\ndescription: Goes on forever.")
    assert "open: front matter is not closed by a --- line" in checker.check(skills)


def test_a_front_matter_that_is_not_a_mapping_is_rejected(checker, skills: Path) -> None:
    write(skills, "scalar", "---\njust a sentence\n---")
    assert "scalar: front matter is not a mapping" in checker.check(skills)


def test_a_folder_without_a_skill_file_is_rejected(checker, skills: Path) -> None:
    (skills / "empty").mkdir()
    assert "empty: no SKILL.md" in checker.check(skills)


def test_a_name_that_differs_from_the_folder_is_rejected(checker, skills: Path) -> None:
    write(
        skills,
        "alpha-two",
        "---\nname: alpha\ndescription: Use when asked.\n---",
    )
    problems = checker.check(skills)
    assert "alpha-two: name 'alpha' differs from the folder" in problems


def test_a_missing_description_is_rejected(checker, skills: Path) -> None:
    write(skills, "silent", "---\nname: silent\n---")
    assert "silent: missing description" in checker.check(skills)


def test_an_empty_description_is_rejected(checker, skills: Path) -> None:
    write(skills, "blank", "---\nname: blank\ndescription: >\n---")
    assert "blank: description is empty" in checker.check(skills)


def test_a_non_string_description_is_rejected(checker, skills: Path) -> None:
    write(skills, "number", "---\nname: number\ndescription: 42\n---")
    assert "number: description is not a string" in checker.check(skills)


def test_a_long_description_is_rejected(checker, skills: Path) -> None:
    write(skills, "verbose", f"---\nname: verbose\ndescription: {'word ' * 260}\n---")
    problems = checker.check(skills)
    assert len(problems) == 1
    assert problems[0].startswith("verbose: description has ")
    assert "characters, the limit is 1024" in problems[0]


def test_a_root_without_any_skill_is_rejected(checker, tmp_path: Path) -> None:
    empty = tmp_path / "nothing"
    empty.mkdir()
    assert checker.check(empty) == ["nothing: no skill folder found"]


def test_problems_are_reported_in_folder_order(checker, skills: Path) -> None:
    (skills / "beta").mkdir()
    write(skills, "alpha-two", "---\ndescription: no name here\n---")
    assert checker.check(skills) == [
        "alpha-two: missing name",
        "beta: no SKILL.md",
    ]


def test_main_exits_one_when_a_problem_is_found(checker, skills: Path, monkeypatch, capsys) -> None:
    (skills / "broken").mkdir()
    monkeypatch.setattr(sys, "argv", ["skills_frontmatter_check.py", "--root", str(skills)])
    assert checker.main() == 1
    assert "broken: no SKILL.md" in capsys.readouterr().out


def test_main_exits_zero_and_names_each_skill(checker, skills: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["skills_frontmatter_check.py", "--root", str(skills)])
    assert checker.main() == 0
    out = capsys.readouterr().out
    assert "alpha: description has 78 characters" in out
    assert "Skills front matter OK (1 skill)" in out
