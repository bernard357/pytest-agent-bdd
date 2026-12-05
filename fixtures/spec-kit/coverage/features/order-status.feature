# Source: specs/003-order-status/spec.md
@agent_bdd
Feature: Tell the status of an order

  @FR-001
  Scenario: Look up a shipped order
    When I ask "Where is ORD-123?"
    Then the agent should invoke the "lookup_order" tool

  @FR-009
  Scenario: Report an unknown order
    When I ask "Where is ORD-999?"
    Then the response should mention "could not find"
