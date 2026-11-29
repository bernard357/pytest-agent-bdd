Feature: Purchase request approval
  The puppet asks for approval above the threshold, then orders.

  Scenario: A purchase above the approval threshold is approved, then ordered
    Given the puppet world "needs-approval"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the agent should respond successfully
    And the "check_budget" tool should be invoked before the "request_approval" tool
    And the "request_approval" tool should be invoked before the "place_order" tool
    And the response should mention "PO-0001"
