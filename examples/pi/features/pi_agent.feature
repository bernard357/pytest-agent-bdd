@agent_bdd
Feature: A Pi agent is checked through the tool calls of its event stream
  Scenario: Read a file before answering
    Given a model that reads "notes.txt" and then answers "The launch is on Friday."
    When I ask "When is the launch? Look in notes.txt"
    Then the agent should respond successfully
    And the agent should invoke the "read" tool
    And the "read" tool should be called with "path" equal to "notes.txt"
    And no tool call should report an error
    And the response should mention "Friday"
  Scenario: Answer without any tool
    Given a model that answers "Hello!"
    When I ask "Hello"
    Then the agent should respond successfully
    And the agent should not invoke the "read" tool
