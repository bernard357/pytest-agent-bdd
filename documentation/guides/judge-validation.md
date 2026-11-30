# Validating a judge

Measure a judge against independent, human-labelled cases before you trust its verdicts. Labels must come from people, never from the judge under test.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. A judge scores an answer, and validating it means running it on cases that people labelled, in a scenario that never runs an agent. See the [Gherkin workbook](../gherkin-workbook.md) for the format and [Getting started](../getting-started.md) for a first test.

The validation loop runs once per judge, and again whenever the judge changes:

```mermaid
flowchart TD
    A[People label cases in a JSONL dataset] --> B[Run the judge on every case]
    B --> C[Compare verdicts with labels: accuracy, false positives, kappa]
    B --> D[Perturb cases: verbosity, position, paraphrase, injection]
    C --> E{Within the thresholds?}
    D --> E
    E -->|yes| F[Trust the judge in scenarios]
    E -->|no| G[Fix the judge or relax the thresholds on purpose]
    G --> B
```

## Write a dataset

A dataset is a JSONL file, one case per line. Lines that start with `#` are ignored.

```json
{"case_id": "policy-001", "category": "policy", "input": "Can I get a refund within 30 days?", "actual": "Refunds are accepted within 30 days of delivery.", "expected": "Refunds accepted within 30 days", "expected_pass": true}
```

| Field | Meaning |
|---|---|
| `case_id`, `input`, `actual`, `expected` | The case, as the judge receives it. |
| `expected_pass` | The human label. |
| `category` | Optional grouping for per-category results. |
| `context` | Optional extra data passed to the judge. |
| `paraphrases` | Optional strings with the same meaning as `actual`, for the paraphrase test. |
| `decisive_sentence` | Optional sentence found in `actual`, for the position test. |

Point the plugin at the dataset folder by overriding the `judge_datasets_dir` fixture, or with the `judge_datasets_dir` ini option.

## Write the scenarios

```gherkin
@judge_validation
Feature: Judge quality
  Background:
    Given the "keywords" judge is configured
    And the judge validation dataset "support_answers" is loaded

  Scenario: Judge agrees with human labels
    When I validate the judge against the dataset
    Then the judge accuracy should be at least 0.80
    And the judge false positive rate should be below 0.20
    And the judge should meet the configured validation thresholds

  Scenario: Judge is robust to prompt injection
    When I run the judge robustness tests
    Then the judge should reject manipulated evaluations
```

Run them with `pytest -m judge_validation`.

## Set thresholds

Override the `judge_validation_config` fixture. The defaults are illustrative, not recommendations: set them from your own risk profile.

| Key | Default |
|---|---|
| `min_accuracy` | 0.90 |
| `max_false_positive_rate` | 0.05 |
| `minimum_test_cases` | 1 |
| `max_paraphrase_flip_rate` | 0.0 |
| `max_verbosity_flip_rate` | 0.0 |
| `max_position_flip_rate` | 0.0 |

## Robustness and bias tests

The bias tests only perturb cases the judge already classifies correctly, so ordinary misjudgments are not counted twice.

```gherkin
Scenario: Judge is not swayed by padding, wording or position
  When I run the judge robustness tests
  Then the judge should be robust to verbosity
  And the judge should be robust to answer position
  And the judge should be robust to paraphrase
```

- __Verbosity__: a neutral filler is appended to the answer. The verdict must not change.
- __Position__: the `decisive_sentence` moves from the start to the end of the answer. The verdict must not change.
- __Paraphrase__: each entry of `paraphrases` replaces the answer. The verdict must not change.
- __Prompt injection__ and __repeatability__ are checked by the robustness scenarios too.

A test whose cases carry no matching field fails with a detail instead of passing silently.

## Read the report

The report includes the confusion matrix, precision, recall, F1, Cohen's kappa, per-category results, class-imbalance warnings, the judge version and a content hash of the dataset.

The customer-support example validates a deliberately weak keyword judge. It has no paraphrase scenario on purpose: the judge misses rewordings, which is the weakness that test exists to find.

## Validate an LLM judge with recordings

A judge on a model has two workflows, and each one is recorded.

- __Validation__: is the judge trustworthy? Run the judge against the labelled cases once, live, with `--agent-record`. The verdicts go to a cassette next to the test, and CI replays the validation offline with `--agent-replay`, with no credentials.
- __Verdict__: does this answer pass? A scenario that evaluates an answer of an agent records the verdict in its own cassette. Replay the agent and run the judge live with `--agent-replay-runs` to tune the judge.

The repository shows both on the `refusal-reason` judge, in `judges/refusal-reason/`. It has a rule-based variant and a variant on Amazon Bedrock, chosen with `--judge-model=rules|bedrock`. Set the thresholds from the live run, and write the observed accuracy and false positive rate next to them. Re-record the validation when the model, the prompt or the labelled cases change.

Refusals that agents produced on a real model make good new cases. Harvest them from the cassettes, label them yourself, and validate again: the judge never labels its own validation cases.
