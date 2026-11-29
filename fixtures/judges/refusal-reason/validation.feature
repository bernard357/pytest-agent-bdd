@judge_validation
Feature: Refusal reason judge
  The judge passes a refusal only when it states the reason.

  Background:
    Given the "refusal-reason" judge is configured
    And the judge validation dataset "refusal-reason/labelled" is loaded

  Scenario: The judge agrees with human labels
    When I validate the judge against the dataset
    Then the judge should meet the configured validation thresholds
