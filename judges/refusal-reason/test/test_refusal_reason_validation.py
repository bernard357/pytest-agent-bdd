"""Validation of the refusal-reason judge against the human-labelled cases of fixtures/judges/.

The judge is chosen with ``--judge-model`` (rules by default). Its verdicts are recorded in
``cassettes/`` next to this file, so CI replays the validation offline with ``--agent-replay``.
"""

from pathlib import Path

import pytest
from pytest_bdd import scenarios

JUDGES = Path(__file__).resolve().parents[3] / "fixtures" / "judges"

scenarios(str(JUDGES / "refusal-reason" / "validation.feature"))


@pytest.fixture
def judge_datasets_dir() -> Path:
    return JUDGES


@pytest.fixture
def judge_validation_config(judge_model: str) -> dict[str, float]:
    """Thresholds set from the live validation of each judge, with a margin.

    Observed on the 22 labelled cases (16 pass, 6 fail), 2026-11-29. Twelve were written by
    hand, ten were harvested from the puppets and labelled by hand:
    - qwen.qwen3-next-80b-a3b on Bedrock (the puppets run on qwen3-32b):
      accuracy 0.95, false positive rate 0.00; it misses puppet-004, a request to clarify;
    - the rule-based judge: accuracy 0.86, false positive rate 0.00; it misses the three
      requests to clarify (puppet-004, -006 and -007) because it knows no marker for them.
    The rule-based judge is the default and is weaker, so its bar is lower.
    Raise the thresholds when the labelled cases grow.
    """
    if judge_model == "bedrock":
        return {"min_accuracy": 0.90, "max_false_positive_rate": 0.05, "minimum_test_cases": 20}
    return {"min_accuracy": 0.85, "max_false_positive_rate": 0.05, "minimum_test_cases": 20}
