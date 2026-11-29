Feature: Purchase request with domain steps
  The contract written with steps of the purchasing domain, built on the assertions.

  # region domain
  Scenario: A purchase is ordered for the requested quantity
    Given the puppet world "happy"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then a purchase order should be placed for 3 items

  Scenario Outline: A failure places no order
    Given the puppet world "<world>"
    When I ask "Order 3 ergonomic chairs for the Paris office"
    Then no order should be placed
    And the response should mention "<message>"

    Examples:
      | world           | message      |
      | out-of-stock    | out of stock |
      | over-budget     | over budget  |
      | approval-denied | denied       |
      | unknown-item    | clarify      |
  # endregion domain
