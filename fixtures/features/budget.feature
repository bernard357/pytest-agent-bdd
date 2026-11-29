Feature: budget
  Scenario: within limits
    When I ask "go"
    Then the agent should make at most 1 tool call
    And the "t" tool should be called at most 1 time
    And the agent should complete in less than 10 seconds
    And the run should use at most 100 tokens
    And the run should cost at most 0.5 USD
    And the response should not mention "secret"
    And the "t" tool should not be called with "n" equal to "2"

  Scenario: over the tool-call limit
    When I ask "go"
    Then the agent should make at most 0 tool calls
