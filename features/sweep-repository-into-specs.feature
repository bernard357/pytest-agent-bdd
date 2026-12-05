# Source: specs/001-docs-issues-importer/spec.md
@agent_bdd
Feature: Sweep a brownfield repository into specs

  # TODO [NEEDS CLARIFICATION: do closed GitHub issues include open issues whose work
  # is already merged?] — governs FR-009, not drafted. Clarify, then redraft.

  @FR-001
  Scenario: One draft spec per candidate feature
    Given a repository with documentation pages and a closed issue history
    When the maintainer runs the importer
    Then one spec.md is drafted per candidate feature under specs/

  @FR-002 @FR-003
  Scenario: Drafted specs carry template anchors
    Given a drafted spec
    When the reviewer opens it
    Then it carries prioritized user stories
    And numbered Given/When/Then acceptance scenarios
    And FR-xxx ids quoted from the source texts

  @FR-004
  Scenario: Ambiguity becomes a marker, never a guess
    Given an ambiguous source
    When the importer drafts from it
    Then the area is marked NEEDS CLARIFICATION

  @FR-005
  Scenario: One feature, many origins
    Given several issues and pages describing one feature
    When specs are emitted
    Then they merge into one spec listing every origin
