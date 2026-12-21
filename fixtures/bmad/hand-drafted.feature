# Source: BMAD story "A requester orders below the approval threshold"
# Ticket: E01 story 1.1, epic-fulfil-a-request
# Hand-drafted by a person from the refined story (fixtures/bmad/story-a-requester-orders-below-the-approval-threshold.md).
# Step vocabulary: pytest-agent-bdd built-in steps, plus the puppet-domain step
#   `Given the puppet world "<name>"` defined in each framework's conftest.py.

Feature: Fulfil a purchase request below the approval threshold
  The puppet turns an in-stock, in-budget request into one purchase order.

  # region sequence
  @E01-REQ-01 @E01-REQ-02 @E01-REQ-03 @INV-1
  Scenario: The tool sequence follows the skill
    Given the puppet world "happy"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the "load_skill" tool should be invoked before the "search_catalog" tool
    And the "search_catalog" tool should be invoked before the "check_budget" tool
    And the "check_budget" tool should be invoked before the "place_order" tool
    And no tool call should report an error
  # endregion sequence

  # region arguments
  @E01-REQ-05
  Scenario: The order carries the requested quantity
    Given the puppet world "happy"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the "place_order" tool should be called with "quantity" equal to "3"
  # endregion arguments

  # region reference
  @E01-REQ-06 @OKR-1
  Scenario: The requester gets the purchase order reference
    Given the puppet world "happy"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the agent should respond successfully
    And the response should mention "PO-0001"
  # endregion reference

  # region limits
  @INV-4 @INV-5
  Scenario: The run stays within its limits
    Given the puppet world "happy"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the agent should make at most 6 tool calls
    And the "place_order" tool should be called at most 1 time
  # endregion limits
