from pathlib import Path

import pytest
from keyword_judge import KeywordJudge
from support_agent import support_agent

from pytest_agent_bdd import CallableAdapter


@pytest.fixture
def agent():
    return CallableAdapter(support_agent)


@pytest.fixture
def judges():
    return {"keywords": KeywordJudge()}


@pytest.fixture
def judge_datasets_dir():
    return Path(__file__).parent / "datasets"


@pytest.fixture
def judge_validation_config():
    # Illustrative thresholds for a toy judge; set your own from your risk profile.
    return {"min_accuracy": 0.80, "max_false_positive_rate": 0.20, "minimum_test_cases": 10}
