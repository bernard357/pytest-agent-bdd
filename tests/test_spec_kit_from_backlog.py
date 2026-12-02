"""Contract of the source→spec importer, pinned on the backlog fixture.

The drafted spec and import report in `fixtures/spec-kit/backlog/expected/` are what
`skills/spec-kit-from-backlog` must produce. No agent runs here: the tests pin the artefact
contract — the anchors `gherkin-from-spec-kit` reads, full source accounting and the
non-guessing rule.
"""

import re
from pathlib import Path

BACKLOG = Path(__file__).parent.parent / "fixtures" / "spec-kit" / "backlog"
SOURCES = (
    "issues/41-closed.md",
    "issues/42-open-shipped.md",
    "documentation-page.md",
)
SPEC = BACKLOG / "expected" / "spec.md"
REPORT = BACKLOG / "expected" / "import-report.md"

STORY = re.compile(r"^### User Story \d+ - .+ \(Priority: P\d+\)$", re.MULTILINE)
SCENARIO = re.compile(r"^\d+\. \*\*Given\*\* .+\*\*When\*\* .+\*\*Then\*\* .+", re.MULTILINE)
FR_DEFINITION = re.compile(r"^- \*\*(FR-\d{3})\*\*:", re.MULTILINE)
FR_ID = re.compile(r"\bFR-\d{3}\b")


def section(text: str, heading: str) -> str:
    start = text.index(f"## {heading}")
    end = text.find("\n## ", start + 1)
    return text[start:] if end == -1 else text[start:end]


def rows(text: str) -> list[list[str]]:
    tables = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if all(set(cell) <= {"-", ":", " "} for cell in cells):
            continue
        tables.append(cells)
    return tables[1:]


def test_spec_uses_the_recorded_template_anchors() -> None:
    spec = SPEC.read_text(encoding="utf-8")
    assert spec.startswith("# Feature Specification: ")
    assert len(STORY.findall(spec)) >= 1, "one prioritized user story at least"
    assert len(SCENARIO.findall(spec)) >= 2, "numbered Given/When/Then items"
    assert len(FR_DEFINITION.findall(spec)) >= 2, "FR ids defined in Requirements"


def test_every_inline_fr_id_is_defined() -> None:
    spec = SPEC.read_text(encoding="utf-8")
    defined = set(FR_DEFINITION.findall(spec))
    clarification = {
        match.group(1)
        for line in spec.splitlines()
        if (match := FR_DEFINITION.match(line)) and "[NEEDS CLARIFICATION:" in line
    }
    body = "\n".join(line for line in spec.splitlines() if not FR_DEFINITION.match(line))
    inline = set(FR_ID.findall(body))
    assert defined - clarification <= inline, "draftable ids must be used in scenarios"
    assert inline <= defined, "no id may appear without a definition"
    assert not inline & clarification, "an unclear id must never be drafted into a step"


def test_sources_line_names_every_origin() -> None:
    spec = SPEC.read_text(encoding="utf-8")
    sources = next(line for line in spec.splitlines() if line.startswith("**Sources**:"))
    assert "#41" in sources
    assert "#42" in sources
    assert "documentation-page.md" in sources


def test_clarification_is_never_answered() -> None:
    spec = SPEC.read_text(encoding="utf-8")
    assert "[NEEDS CLARIFICATION:" in spec
    assert "should the digest link to the failing cassette" in spec
    steps = "\n".join(SCENARIO.findall(spec))
    assert "cassette link" not in steps.lower()


def test_report_accounts_for_every_source() -> None:
    report = REPORT.read_text(encoding="utf-8")
    ingested = section(report, "Sources ingested")
    for source in SOURCES:
        assert any(source in cell for row in rows(ingested) for cell in row), source
    skipped = section(report, "Skipped sources")
    skipped_rows = rows(skipped)
    assert skipped_rows, "a skipped area must be recorded with its reason"
    for row in skipped_rows:
        assert len(row) == 2 and row[1], f"missing reason for {row}"


def test_report_names_the_drafted_spec() -> None:
    report = REPORT.read_text(encoding="utf-8")
    drafted = section(report, "Features drafted")
    assert any(
        "specs/012-nightly-replay-digest/spec.md" in cell for row in rows(drafted) for cell in row
    )
