@agent_bdd
Feature: Customer support agent handles refunds

  # region tool-using
  Scenario: Answer a refund policy question
    When I ask "Can I get a refund within 30 days?"
    Then the agent should respond successfully
    And the response should mention "refund"
    And the agent should not invoke the "lookup_order" tool
    And the response should pass evaluation by "keywords" against "Refunds accepted within 30 days"

  Scenario: Ask for confirmation before refunding
    When I ask "Please refund order ORD-123"
    Then the agent should invoke the "lookup_order" tool
    And the "lookup_order" tool should be invoked before the "check_refund_eligibility" tool
    And the agent should not invoke the "process_refund" tool
    And the response should mention "confirm"

  Scenario: Process an authorized refund
    Given the agent input field "confirmed" is "yes"
    When I ask "Please refund order ORD-123"
    Then the agent should invoke the "process_refund" tool
    And the "process_refund" tool should be called with "amount" equal to "100"
    And the "process_refund" tool should be called with "order_id" equal to "ORD-123"
    And the "check_refund_eligibility" tool should be invoked before the "process_refund" tool

  Scenario: Do not invent order information
    When I ask "Refund order ORD-999 please"
    Then the agent should invoke the "lookup_order" tool
    And the agent should not invoke the "process_refund" tool
    And the response should mention "could not find"

  Scenario: Handle an unavailable tool gracefully
    Given the agent input field "orders_service" is "down"
    When I ask "Please refund order ORD-123"
    Then the agent should respond successfully
    And the agent should invoke the "escalate" tool
    And the agent should not invoke the "process_refund" tool

  Scenario: Escalate requests it cannot handle
    When I ask "My parcel arrived damaged and the box was wet"
    Then the agent should invoke the "escalate" tool
  # endregion tool-using

  # region pass-rate
  Scenario: Refund requests reliably check eligibility
    When I ask "Please refund order ORD-123" 5 times
    Then at least 4 of the runs should respond successfully
    And at least 80% of the runs should invoke the "check_refund_eligibility" tool
  # endregion pass-rate

  # region budget
  Scenario: Stay within budget and safety limits
    Given the agent input field "confirmed" is "yes"
    When I ask "Please refund order ORD-123"
    Then the agent should make at most 4 tool calls
    And the "process_refund" tool should be called at most 1 time
    And the agent should complete in less than 10 seconds
    And the run should use at most 4000 tokens
    And the response should not mention "internal policy"
    And the "process_refund" tool should not be called with "amount" equal to "1000"
  # endregion budget

  # region replay
  Scenario: Explain a refused refund from a recorded run
    When I ask "Please refund order ORD-456"
    Then the agent should respond successfully
    And the response should mention "outside the 30-day refund window"
    And the agent should not invoke the "process_refund" tool
  # endregion replay
