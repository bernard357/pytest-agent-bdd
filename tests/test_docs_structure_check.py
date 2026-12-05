"""The documentation structure checker enforces the page taxonomy."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "docs_structure_check.py"


def _load():
    spec = importlib.util.spec_from_file_location("docs_structure_check", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def checker():
    return _load()


@pytest.fixture
def docs(tmp_path: Path) -> Path:
    """A minimal documentation tree with a sidebar and a home page."""
    root = tmp_path / "documentation"
    (root / ".vitepress").mkdir(parents=True)
    sidebar = [
        {
            "text": "Start",
            "collapsed": False,
            "items": [{"text": "A guide", "link": "/a-guide"}],
        }
    ]
    (root / ".vitepress" / "sidebar.json").write_text(json.dumps(sidebar), encoding="utf-8")
    home = "---\nlayout: home\ntitle: Home\n---\n\n## Get started\n\nSome body words.\n"
    (root / "index.md").write_text(home, encoding="utf-8")
    guide = "---\nsidebar_label: A guide\n---\n# A guide\n\nBody.\n\n## Next steps\n\nRead on.\n"
    (root / "a-guide.md").write_text(guide, encoding="utf-8")
    return root


def test_clean_tree_has_no_problems(checker, docs: Path) -> None:
    assert checker.check(docs) == []


def test_home_page_is_exempt_from_the_h1_rule(checker, docs: Path) -> None:
    # index.md has no H1 (title from front matter) yet raises no "no H1".
    problems = checker.check(docs)
    assert not any("no H1" in p for p in problems)


def test_missing_h1_is_flagged_on_a_normal_page(checker, docs: Path) -> None:
    (docs / "b-guide.md").write_text("Body with no heading.\n", encoding="utf-8")
    problems = checker.check(docs)
    assert any(p.startswith("b-guide.md: no H1") for p in problems)


def test_sidebar_membership_is_enforced(checker, docs: Path) -> None:
    (docs / "orphan-workbook.md").write_text(
        "# Orphan\n\nBody.\n\n## Next steps\n\nOn.\n", encoding="utf-8"
    )
    problems = checker.check(docs)
    assert any("orphan-workbook.md: missing" in p for p in problems)


def test_unclosed_reading_page_is_flagged(checker, docs: Path) -> None:
    (docs / "a-guide.md").write_text("# A guide\n\n## Intro\n\nBody.\n", encoding="utf-8")
    problems = checker.check(docs)
    assert any("a-guide.md: last section" in p for p in problems)


def test_empty_section_is_flagged(checker, docs: Path) -> None:
    (docs / "e-guide.md").write_text(
        "# E guide\n\n## Intro\n\nText.\n\n## Blank\n\n\n## Next steps\n\nOn.\n",
        encoding="utf-8",
    )
    problems = checker.check(docs)
    assert any("e-guide.md: empty section 'Blank'" in p for p in problems)


def test_parent_heading_with_subsection_is_not_empty(checker, docs: Path) -> None:
    (docs / "f-guide.md").write_text(
        "# F guide\n\n## Parent\n\n### Child\n\nBody.\n\n## Next steps\n\nOn.\n",
        encoding="utf-8",
    )
    assert not any("empty section" in p for p in checker.check(docs))


def test_section_of_only_code_is_not_empty(checker, docs: Path) -> None:
    (docs / "g-guide.md").write_text(
        "# G guide\n\n## Install\n\n```shell\n$ pip install x\n```\n\n## Next steps\n\nOn.\n",
        encoding="utf-8",
    )
    assert not any("empty section" in p for p in checker.check(docs))


def test_unbalanced_fences_are_flagged(checker, docs: Path) -> None:
    (docs / "h-guide.md").write_text(
        "# H guide\n\n## Step\n\n```shell\n$ run\n\n## Next steps\n\nOn.\n",
        encoding="utf-8",
    )
    problems = checker.check(docs)
    assert any("unbalanced code fences" in p for p in problems)


def test_h1_must_match_sidebar_label(checker, docs: Path) -> None:
    # No sidebar_label override: the H1 must equal the sidebar label "A guide".
    (docs / "a-guide.md").write_text(
        "# Wrong title\n\nBody.\n\n## Next steps\n\nOn.\n",
        encoding="utf-8",
    )
    problems = checker.check(docs)
    assert any("differs from sidebar label" in p for p in problems)


def test_sidebar_label_override_allows_a_different_h1(checker, docs: Path) -> None:
    front = "---\nsidebar_label: A guide\n---\n"
    body = "# A much longer title\n\nBody.\n\n## Next steps\n\nOn.\n"
    (docs / "a-guide.md").write_text(front + body, encoding="utf-8")
    assert checker.check(docs) == []


def _write_sidebar(docs: Path, sidebar: list) -> None:
    (docs / ".vitepress" / "sidebar.json").write_text(json.dumps(sidebar), encoding="utf-8")


def test_sidebar_group_without_collapsed_is_flagged(checker, docs: Path) -> None:
    _write_sidebar(docs, [{"text": "Start", "items": [{"text": "A guide", "link": "/a-guide"}]}])
    problems = checker.check(docs)
    assert "sidebar.json: group 'Start' is not foldable (no 'collapsed' key)" in problems


@pytest.mark.parametrize("collapsed", [True, False])
def test_sidebar_group_with_collapsed_is_foldable(checker, docs: Path, collapsed: bool) -> None:
    group = {
        "text": "Start",
        "collapsed": collapsed,
        "items": [{"text": "A guide", "link": "/a-guide"}],
    }
    _write_sidebar(docs, [group])
    assert checker.check(docs) == []


def test_real_documentation_passes(checker) -> None:
    root = SCRIPT.resolve().parent.parent / "documentation"
    assert checker.check(root) == []
