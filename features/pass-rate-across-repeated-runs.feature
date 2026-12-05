# Source: specs/002-agent-behavior-dsl/spec.md
@agent_bdd
Feature: Judge a probabilistic agent by its pass rate

  @FR-017 @FR-018
  Scenario: Four of five runs succeed
    When I ask "Please refund order ORD-123" 5 times
    Then at least 4 of the runs should respond successfully

  @FR-019
  Scenario: Four fifths of the runs check eligibility
    When the agent is run 5 times
    Then at least 80% of the runs should invoke the "check_refund_eligibility" tool

  @FR-020
  Scenario: A crashed run counts as not passing
    When I ask "Please refund order ORD-123" 5 times
    Then at least 4 of the runs should respond successfully

  Scenario: Single-run steps still judge the last run
    When I ask "Please refund order ORD-123" 3 times
    Then the agent should respond successfully
