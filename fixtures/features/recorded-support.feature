Feature: Recorded support
  Scenario: Ask once
    When I ask "hi"
    Then the response should mention "answer 1"
    And the agent should invoke the "lookup" tool
