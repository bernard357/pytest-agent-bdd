# Source: specs/001-crm-refund-assistant/spec.md
@agent_bdd
Feature: Answer refund policy questions

  @FR-001
  Scenario: Answer a refund policy question
    When I ask "Can I get a refund within 30 days?"
    Then the response should mention "refund"
    And the agent should not invoke the "lookup_order" tool
