"""Contract of the gherkin-from-spec-kit extraction, pinned on the crm fixture.

The drafted feature files in `fixtures/spec-kit/crm/expected/` are what the skill
produces from `spec.md`. These tests do not run an agent: they pin the artefact
contract the skill must honour — parseable Gherkin, `FR-xxx` coverage, the
`# Source:` header, and no guessing on `[NEEDS CLARIFICATION]` areas.
"""

import re
from pathlib import Path

from pytest_bdd.gherkin_parser import get_gherkin_document

CRM = Path(__file__).parent.parent / "fixtures" / "spec-kit" / "crm"
SPEC = CRM / "spec.md"
EXPECTED = sorted((CRM / "expected").glob("*.feature"))
SPEC_SOURCE = "# Source: specs/001-crm-refund-assistant/spec.md"


def fr_ids(text: str) -> set[str]:
    return set(re.findall(r"\bFR-\d{3}\b", text))


def scenario_tags(path: Path) -> set[str]:
    document = get_gherkin_document(str(path))
    tags = set()
    for child in document.feature.children:
        if child.scenario is not None:
            tags.update(tag.name.lstrip("@") for tag in child.scenario.tags)
    return tags


def step_texts(path: Path) -> list[str]:
    document = get_gherkin_document(str(path))
    return [
        step.text
        for child in document.feature.children
        if child.scenario is not None
        for step in child.scenario.steps
    ]


def test_expected_drafts_exist() -> None:
    assert len(EXPECTED) == 3, "one feature file per user story of the spec"


def test_expected_drafts_parse_as_gherkin() -> None:
    for path in EXPECTED:
        document = get_gherkin_document(str(path))
        assert document.feature is not None


def test_every_draft_carries_the_source_header() -> None:
    for path in EXPECTED:
        first_line = path.read_text(encoding="utf-8").splitlines()[0]
        assert first_line == SPEC_SOURCE


def test_every_requirement_has_a_tagged_scenario() -> None:
    defined = fr_ids(SPEC.read_text(encoding="utf-8"))
    assert defined, "the fixture spec must define functional requirements"
    drafted: set[str] = set()
    for path in EXPECTED:
        drafted |= scenario_tags(path)
    assert defined <= drafted


def test_clarification_is_never_guessed() -> None:
    spec = SPEC.read_text(encoding="utf-8")
    markers = re.findall(r"\[NEEDS CLARIFICATION: ([^\]]+)\]", spec)
    assert len(markers) == 1
    question = markers[0]
    drafts = "\n".join(path.read_text(encoding="utf-8") for path in EXPECTED)
    assert f"# TODO [NEEDS CLARIFICATION: {question}]" in drafts
    steps = " ".join(text for path in EXPECTED for text in step_texts(path))
    assert "partial" not in steps.lower()
