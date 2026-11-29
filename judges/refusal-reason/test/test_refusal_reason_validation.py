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
def judge_validation_config() -> dict[str, float]:
    """Thresholds set from the live validation of the Bedrock judge.

    Observed on the 12 labelled cases, 2026-11-29:
    - qwen.qwen3-32b-v1:0 on Bedrock: accuracy 1.00, false positive rate 0.00;
    - the rule-based judge: accuracy 0.92, false positive rate 0.00 (it fails budget-001).
    Both meet these thresholds. Raise them when the labelled cases grow.
    """
    return {"min_accuracy": 0.90, "max_false_positive_rate": 0.05, "minimum_test_cases": 10}
