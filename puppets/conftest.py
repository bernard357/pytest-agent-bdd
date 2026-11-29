"""Options and fixtures shared by every puppet implementation."""

import os

import pytest

# An inference profile of a small Claude model; override it with PUPPET_BEDROCK_MODEL.
DEFAULT_BEDROCK_MODEL = "eu.anthropic.claude-haiku-4-5-20251001-v1:0"


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--puppet-model",
        choices=("scripted", "bedrock"),
        default="scripted",
        help="Model behind the puppets: the scripted one (default) or Amazon Bedrock.",
    )


@pytest.fixture
def puppet_model(request: pytest.FixtureRequest) -> str:
    """The model chosen on the command line: ``scripted`` or ``bedrock``."""
    return request.config.getoption("--puppet-model")


@pytest.fixture
def puppet_bedrock_model_id() -> str:
    """The Bedrock model id, from PUPPET_BEDROCK_MODEL or the default profile."""
    return os.environ.get("PUPPET_BEDROCK_MODEL") or DEFAULT_BEDROCK_MODEL


@pytest.fixture
def recording_metadata(puppet_model: str, puppet_bedrock_model_id: str) -> dict[str, str]:
    """Written in the cassette: which model produced the recording."""
    if puppet_model == "bedrock":
        return {"model": puppet_bedrock_model_id, "puppet_model": "bedrock"}
    return {"model": "scripted", "puppet_model": "scripted"}
