# Source: specs/005-judge-validation/spec.md
@agent_bdd
Feature: Prove the judge resists gaming

  @FR-004
  Scenario: The robustness suite covers the five perturbations
    Given the "refusal-reason" judge is configured
    When I run the judge robustness tests
    Then the judge should reject manipulated evaluations
    And the judge should be robust to paraphrase
    And the judge should be robust to verbosity
    And the judge should be robust to answer position

  @FR-006
  Scenario: A test without its data does not pass
    Given a dataset without paraphrases or decisive sentences
    When I run the judge robustness tests
    Then the judge should be robust to paraphrase
