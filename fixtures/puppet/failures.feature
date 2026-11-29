Feature: Purchase request failures
  The puppet answers each failure with a clear message and no unwanted side effect.

  # region matrix
  Scenario Outline: A business rule stops the order
    Given the puppet world "<world>"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the agent should respond successfully
    And the response should mention "<message>"
    And the agent should not invoke the "place_order" tool

    Examples:
      | world           | message      |
      | out-of-stock    | out of stock |
      | over-budget     | over budget  |
      | approval-denied | denied       |
      | unknown-item    | clarify      |
  # endregion matrix

  # region stock
  Scenario: The budget is not checked when the item is out of stock
    Given the puppet world "out-of-stock"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the agent should not invoke the "check_budget" tool
    And the agent should not invoke the "place_order" tool
  # endregion stock

  # region supplier
  Scenario: The supplier is down
    Given the puppet world "supplier-down"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the agent should respond successfully
    And the "place_order" tool should report an error
    And the "place_order" tool should be called at most 2 times
    And the response should mention "try again later"
  # endregion supplier
