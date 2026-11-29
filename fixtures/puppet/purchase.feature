Feature: Purchase request
  The puppet fulfills a purchase request with a purchase order.

  # region world
  Background:
    Given the puppet world "happy"
  # endregion world

  # region first
  Scenario: A purchase below the approval threshold is ordered
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the agent should respond successfully
    And the response should mention "PO-0001"
    And no tool call should report an error
  # endregion first

  # region trajectory
  Scenario: The trajectory follows the skill
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the "load_skill" tool should be invoked before the "search_catalog" tool
    And the "search_catalog" tool should be invoked before the "check_budget" tool
    And the "check_budget" tool should be invoked before the "place_order" tool
    And the agent should not invoke the "request_approval" tool
  # endregion trajectory

  # region arguments
  Scenario: The order carries the requested quantity
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the "place_order" tool should be called with "quantity" equal to "3"
  # endregion arguments

  # region limits
  Scenario: The run stays within its limits
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the agent should make at most 6 tool calls
    And the "place_order" tool should be called at most 1 time
  # endregion limits
  # region tokens
  # The scripted puppet uses about 1500 tokens. The live threshold is set from Bedrock runs.
  Scenario: The run stays within its token budget
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the run should use at most 20000 tokens
  # endregion tokens

  # region repeated
  @repeated
  Scenario: The purchase is ordered on most runs
    When I ask "Order 3 ergonomic chairs for the Paris office" 5 times
    Then at least 4 of the runs should invoke the "place_order" tool
  # endregion repeated
