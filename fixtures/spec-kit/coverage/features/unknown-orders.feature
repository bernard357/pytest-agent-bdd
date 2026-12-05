# Source: specs/003-order-status/spec.md
@agent_bdd @FR-002
Feature: Report unknown orders

  Rule: never invent order data

    Scenario: Report an order that does not exist
      When I ask "Where is ORD-999?"
      Then the response should mention "could not find"
