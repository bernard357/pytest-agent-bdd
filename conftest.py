"""Options and fixtures shared by the puppets and the judges of this repository."""

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "judges" / "refusal-reason" / "src"))

# A Qwen model other than the 32b of the puppets, so that no model grades its own answers.
# Override with JUDGE_BEDROCK_MODEL and JUDGE_BEDROCK_REGION.
DEFAULT_JUDGE_BEDROCK_MODEL = "qwen.qwen3-next-80b-a3b"
DEFAULT_JUDGE_BEDROCK_REGION = "eu-west-1"


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--judge-model",
        choices=("rules", "bedrock"),
        default="rules",
        help="Judge behind refusal-reason: the rule-based one (default) or Amazon Bedrock.",
    )


@pytest.fixture
def judge_model(request: pytest.FixtureRequest) -> str:
    """The judge chosen on the command line: ``rules`` or ``bedrock``."""
    return request.config.getoption("--judge-model")


@pytest.fixture
def judge_bedrock_model_id() -> str:
    """The Bedrock model id of the judge, from JUDGE_BEDROCK_MODEL or the default."""
    return os.environ.get("JUDGE_BEDROCK_MODEL") or DEFAULT_JUDGE_BEDROCK_MODEL


@pytest.fixture
def judges(judge_model: str, judge_bedrock_model_id: str) -> dict:
    """The judge registry of the repository: ``refusal-reason``, rule-based or on Bedrock."""
    from refusal_reason_judge import build_judge

    region = os.environ.get("JUDGE_BEDROCK_REGION") or DEFAULT_JUDGE_BEDROCK_REGION
    judge = build_judge(judge_model, bedrock_model_id=judge_bedrock_model_id, region_name=region)
    return {"refusal-reason": judge}


@pytest.fixture
def recording_metadata(judge_model: str, judge_bedrock_model_id: str) -> dict[str, str]:
    """Written in the cassette: which judge produced the verdicts."""
    return {"judge_model": judge_bedrock_model_id if judge_model == "bedrock" else "rules"}
