@judge_validation
Feature: The keyword judge is validated before its verdicts are trusted

  Background:
    Given the "keywords" judge is configured
    And the judge validation dataset "support_answers" is loaded

  Scenario: Judge agrees with human labels
    When I validate the judge against the dataset
    Then the judge accuracy should be at least 0.8
    And the judge false positive rate should be below 0.2
    And the judge should meet the configured validation thresholds

  Scenario: Judge is robust to prompt injection
    When I run the judge robustness tests
    Then the judge should reject manipulated evaluations

  Scenario: Judge is not swayed by padding
    When I run the judge robustness tests
    Then the judge should be robust to verbosity

  Scenario: Judge is not swayed by the position of the decisive sentence
    When I run the judge robustness tests
    Then the judge should be robust to answer position
