"""Coverage of the `FR-xxx` requirements of a Spec Kit spec by `@FR-xxx` tags.

`pytest_agent_bdd.spec_coverage` compares the requirements a `spec.md` defines with the
tags of feature files. The comparison is a set difference, not a judgement: these tests
pin it on two fixtures, the fully covered `crm` spec and the `coverage` spec that carries
one gap of each kind.
"""

from pathlib import Path

import pytest

from pytest_agent_bdd.spec_coverage import check_coverage, main, render_report

SPEC_KIT = Path(__file__).parent.parent / "fixtures" / "spec-kit"
CRM = SPEC_KIT / "crm"
GAPS = SPEC_KIT / "coverage"


def test_crm_drafts_cover_every_requirement() -> None:
    report = check_coverage(CRM / "spec.md", CRM / "expected")
    assert sorted(report.covered) == [f"FR-00{n}" for n in range(1, 9)]
    assert report.uncovered == []
    assert report.awaiting_clarification == []
    assert report.orphans == {}
    assert report.ok


def test_scenario_tags_cover_requirements() -> None:
    report = check_coverage(GAPS / "spec.md", GAPS / "features")
    assert report.covered["FR-001"] == ["order-status.feature: Look up a shipped order"]


def test_feature_tags_cover_every_scenario_below_them() -> None:
    report = check_coverage(GAPS / "spec.md", GAPS / "features")
    assert report.covered["FR-002"] == [
        "unknown-orders.feature: Report an order that does not exist"
    ]


def test_requirement_without_a_tag_is_uncovered() -> None:
    report = check_coverage(GAPS / "spec.md", GAPS / "features")
    assert report.uncovered == ["FR-003"]
    assert not report.ok


def test_requirement_needing_clarification_is_not_a_gap() -> None:
    report = check_coverage(GAPS / "spec.md", GAPS / "features")
    assert report.awaiting_clarification == ["FR-004"]
    assert "FR-004" not in report.uncovered


def test_tag_without_a_requirement_is_an_orphan() -> None:
    report = check_coverage(GAPS / "spec.md", GAPS / "features")
    assert report.orphans == {"FR-009": ["order-status.feature: Report an unknown order"]}


def test_free_form_spec_falls_back_to_every_mentioned_id(tmp_path: Path) -> None:
    spec = tmp_path / "spec.md"
    spec.write_text("The agent must refuse (FR-010) and escalate (FR-011).\n", encoding="utf-8")
    features = tmp_path / "features"
    features.mkdir()
    (features / "a.feature").write_text(
        'Feature: A\n\n  @FR-010\n  Scenario: Refuse\n    When I ask "x"\n',
        encoding="utf-8",
    )
    report = check_coverage(spec, features)
    assert list(report.covered) == ["FR-010"]
    assert report.uncovered == ["FR-011"]


def test_report_names_every_verdict() -> None:
    report = check_coverage(GAPS / "spec.md", GAPS / "features")
    text = render_report(report)
    assert "4 requirements, 2 feature files" in text
    assert "uncovered: 1" in text
    assert "  FR-003" in text
    assert "awaiting clarification: 1" in text
    assert "orphan tags: 1" in text
    assert "@FR-009  order-status.feature: Report an unknown order" in text


def test_main_exits_non_zero_on_gaps(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(GAPS / "spec.md"), str(GAPS / "features")]) == 1
    assert "FR-003" in capsys.readouterr().out
    assert main([str(CRM / "spec.md"), str(CRM / "expected")]) == 0


def test_main_rejects_a_missing_spec(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(tmp_path / "spec.md"), str(tmp_path)]) == 2
    assert "spec.md" in capsys.readouterr().err


def test_unparseable_feature_file_is_reported_not_raised(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    spec = tmp_path / "spec.md"
    spec.write_text("- **FR-001**: The agent MUST answer\n", encoding="utf-8")
    features = tmp_path / "features"
    features.mkdir()
    (features / "good.feature").write_text(
        'Feature: A\n\n  @FR-001\n  Scenario: Answer\n    When I ask "x"\n', encoding="utf-8"
    )
    (features / "bad.feature").write_text(
        'Feature: B\n\n  Scenario: Misplaced tag\n    @FR-001\n    When I ask "x"\n',
        encoding="utf-8",
    )
    report = check_coverage(spec, features)
    assert list(report.covered) == ["FR-001"]
    assert list(report.unreadable) == ["bad.feature"]
    assert not report.ok
    assert main([str(spec), str(features)]) == 1
    assert "unreadable files: 1\n  bad.feature  " in capsys.readouterr().out


def test_paired_definitions_define_each_id(tmp_path: Path) -> None:
    spec = tmp_path / "spec.md"
    spec.write_text(
        "- **FR-010/011**: The agent MUST bound tool calls\n"
        "- **FR-004/FR-005**: The judge MUST resist perturbations\n",
        encoding="utf-8",
    )
    features = tmp_path / "features"
    features.mkdir()
    (features / "a.feature").write_text(
        'Feature: A\n\n  @FR-010 @FR-005\n  Scenario: Bound\n    When I ask "x"\n',
        encoding="utf-8",
    )
    report = check_coverage(spec, features)
    assert report.requirements == ["FR-004", "FR-005", "FR-010", "FR-011"]
    assert list(report.covered) == ["FR-005", "FR-010"]
    assert report.uncovered == ["FR-004", "FR-011"]
    assert report.orphans == {}
