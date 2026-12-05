# Source: specs/001-docs-issues-importer/spec.md
@agent_bdd
Feature: Feed the Gherkin loop

  @FR-007
  Scenario: A retrofitted spec drafts back unchanged
    Given an accepted retrofitted spec
    When speckit.gherkin.draft runs on it
    Then it turns the spec into feature files like any forward-authored spec
