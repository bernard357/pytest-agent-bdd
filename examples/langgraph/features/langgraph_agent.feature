@agent_bdd
Feature: A LangGraph agent is checked through its node-level trace and tool results
  Scenario: Answer without any tool
    Given the "answer" graph
    When I ask "Hello"
    Then the agent should respond successfully
    And the response should mention "how can I help"
    And the agent should not invoke the "lookup_order" tool

  Scenario: Look up an order
    Given the "lookup" graph
    When I ask "Where is order ORD-1?"
    Then the agent should respond successfully
    And the agent should invoke the "lookup_order" tool
    And the "lookup_order" tool should be called with "order_id" equal to "ORD-1"
    And no tool call should report an error
    And the response should mention "Order found"

  Scenario: Look up an order before refunding it
    Given the "ordered_tools" graph
    When I ask "Refund order ORD-1"
    Then the "lookup_order" tool should be invoked before the "process_refund" tool
    And the "process_refund" tool should be called with "order_id" equal to "ORD-1"
    And no tool call should report an error
