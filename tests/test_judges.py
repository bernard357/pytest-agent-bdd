"""Validation of the judges kept in fixtures/judges/."""

from pathlib import Path

import pytest
from pytest_bdd import scenarios
from refusal_reason_judge import RefusalReasonJudge

JUDGES = Path(__file__).resolve().parents[1] / "fixtures" / "judges"

scenarios(str(JUDGES))


@pytest.fixture
def judges() -> dict:
    return {"refusal-reason": RefusalReasonJudge()}


@pytest.fixture
def judge_datasets_dir() -> Path:
    return JUDGES
