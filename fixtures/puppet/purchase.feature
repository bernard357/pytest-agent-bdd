Feature: Purchase request
  The puppet fulfills a purchase request with a purchase order.

  Scenario: A purchase below the approval threshold is ordered
    Given the puppet world "happy"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the agent should respond successfully
    And the "load_skill" tool should be invoked before the "search_catalog" tool
    And the "search_catalog" tool should be invoked before the "check_budget" tool
    And the "check_budget" tool should be invoked before the "place_order" tool
    And the agent should not invoke the "request_approval" tool
    And the "place_order" tool should be called with "quantity" equal to "3"
    And the response should mention "PO-0001"
    And no tool call should report an error
    And the agent should make at most 6 tool calls

  Scenario: A purchase above the approval threshold is approved, then ordered
    Given the puppet world "needs-approval"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the agent should respond successfully
    And the "check_budget" tool should be invoked before the "request_approval" tool
    And the "request_approval" tool should be invoked before the "place_order" tool
    And the response should mention "PO-0001"
