# Source: specs/005-judge-validation/spec.md
@agent_bdd
Feature: Measure a judge against human labels

  # TODO: the spec names the accuracy and false-positive steps but not their configured
  # values (they live in judge_validation_config). Draft with placeholders, or state
  # the values in the spec, then redraft.

  @FR-001
  Scenario: The validation produces per-case verdicts and metrics
    Given the "refusal-reason" judge is configured
    When I validate the judge against the dataset
    Then the judge should meet the configured validation thresholds

  @FR-003
  Scenario: A malformed judgment fails loudly
    Given a judge returning a malformed judgment
    When the judge is called
    Then the judgment is rejected against the judge contract
