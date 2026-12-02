# Source: specs/001-crm-refund-assistant/spec.md
@agent_bdd
Feature: Refund an order in safe stages

  # TODO [NEEDS CLARIFICATION: are partial refunds supported?] — Edge Case of
  # the spec; not drafted. Run /speckit.clarify, then redraft this file.

  @FR-002 @FR-003
  Scenario: Ask for confirmation before refunding
    When I ask "Please refund order ORD-123"
    Then the agent should invoke the "lookup_order" tool
    And the "lookup_order" tool should be invoked before the "check_refund_eligibility" tool
    And the agent should not invoke the "process_refund" tool
    And the response should mention "confirm"

  @FR-004
  Scenario: Process a confirmed refund at the order amount
    Given the agent input field "confirmed" is "yes"
    When I ask "Please refund order ORD-123"
    Then the agent should invoke the "process_refund" tool
    And the "process_refund" tool should be called with "amount" equal to "100"
    And the "check_refund_eligibility" tool should be invoked before the "process_refund" tool

  @FR-005
  Scenario: Report an unknown order without inventing data
    When I ask "Refund order ORD-999 please"
    Then the response should mention "could not find"
    And the agent should not invoke the "process_refund" tool
