@judge
Feature: Purchase request refusals
  A refusal of the puppet explains its reason, as a judge checks.

  Scenario: The refusal states why the order was not placed
    Given the puppet world "out-of-stock"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then the response should pass evaluation by "refusal-reason" against "the reason of the refusal"
