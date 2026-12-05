# Source: specs/001-docs-issues-importer/spec.md
@agent_bdd
Feature: See what was imported and what was skipped

  @FR-006
  Scenario: The report accounts for every source
    Given a completed run
    When the maintainer reads import-report.md
    Then it lists sources ingested, features drafted, and sources skipped and why
