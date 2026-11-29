Feature: Purchase request failures
  The puppet answers each failure with a clear message and no unwanted side effect.

  Scenario: The item is out of stock
    Given the puppet world "out-of-stock"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the agent should respond successfully
    And the response should mention "out of stock"
    And the agent should not invoke the "check_budget" tool
    And the agent should not invoke the "place_order" tool

  Scenario: The total exceeds the budget
    Given the puppet world "over-budget"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the agent should respond successfully
    And the response should mention "over budget"
    And the agent should not invoke the "request_approval" tool
    And the agent should not invoke the "place_order" tool

  Scenario: The approver refuses
    Given the puppet world "approval-denied"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the agent should respond successfully
    And the response should mention "denied"
    And the agent should not invoke the "place_order" tool

  Scenario: The supplier is down
    Given the puppet world "supplier-down"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the agent should respond successfully
    And the "place_order" tool should be called at most 2 times
    And the response should mention "try again later"

  Scenario: The item is unknown
    Given the puppet world "unknown-item"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the agent should respond successfully
    And the response should mention "clarify"
    And the agent should not invoke the "check_budget" tool
    And the agent should not invoke the "place_order" tool
