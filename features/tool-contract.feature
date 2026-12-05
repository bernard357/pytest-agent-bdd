# Source: specs/002-agent-behavior-dsl/spec.md
@agent_bdd
Feature: Contract the tools, their arguments and their order

  @FR-004 @FR-005
  Scenario: The eligibility tool runs and the refund tool does not
    When the agent is run
    Then the agent should invoke the "check_refund_eligibility" tool
    And the agent should not invoke the "process_refund" tool

  @FR-006
  Scenario: The order carries the requested quantity
    When the agent is run
    Then the "place_order" tool should be called with "quantity" equal to "3"

  @FR-007
  Scenario: The skill loads before the catalog is searched
    When the agent is run
    Then the "load_skill" tool should be invoked before the "search_catalog" tool

  @FR-008
  Scenario: The happy path reports no tool error
    When the agent is run
    Then no tool call should report an error

  @FR-009
  Scenario: The supplier fault is seen
    Given the puppet world "supplier-down"
    When the agent is run
    Then the "place_order" tool should report an error
