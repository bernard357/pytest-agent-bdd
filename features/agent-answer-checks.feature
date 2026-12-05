# Source: specs/002-agent-behavior-dsl/spec.md
@agent_bdd
Feature: Run the agent and check its answer

  # TODO edge case: "called with" compares equality then string equality — needs a
  # numeric-argument fixture the spec does not name. Clarify, then redraft.

  @FR-001 @FR-002
  Scenario: Ask about a refund and get a successful answer
    Given the agent input field "order_id" is "ORD-123"
    When I ask "Please refund order ORD-123"
    Then the agent should respond successfully

  @FR-003
  Scenario: The answer mentions the outcome
    When the agent is run
    Then the response should mention "refunded"
