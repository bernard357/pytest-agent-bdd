# Source: specs/001-crm-refund-assistant/spec.md
@agent_bdd
Feature: Escalate what the assistant must not decide alone

  @FR-006
  Scenario: Refuse a refund outside the window
    When I ask "Please refund order ORD-456"
    Then the response should mention "outside the 30-day refund window"
    And the agent should not invoke the "process_refund" tool

  @FR-007
  Scenario: Escalate requests that are not about refunds
    When I ask "My parcel arrived damaged and the box was wet"
    Then the agent should invoke the "escalate" tool

  @FR-008
  Scenario: Escalate when the order records are unavailable
    Given the agent input field "orders_service" is "down"
    When I ask "Please refund order ORD-123"
    Then the agent should respond successfully
    And the agent should invoke the "escalate" tool
    And the agent should not invoke the "process_refund" tool
