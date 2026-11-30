"""The --puppet-model option and the model it builds."""

import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("agents")

from openai_agents_puppet.agent import build_model  # noqa: E402
from openai_agents_puppet.brain import ScriptedModel  # noqa: E402


def test_the_option_is_one_of_the_two_models(puppet_model):
    assert puppet_model in ("scripted", "bedrock")


def test_the_scripted_model_is_the_scripted_one():
    assert isinstance(build_model("scripted"), ScriptedModel)


def test_the_bedrock_model_is_litellm_on_bedrock():
    pytest.importorskip("litellm")
    from agents.extensions.models.litellm_model import LitellmModel

    model = build_model("bedrock", "qwen.qwen3-32b-v1:0")
    assert isinstance(model, LitellmModel)
    assert model.model == "bedrock/qwen.qwen3-32b-v1:0"


def test_an_unknown_model_is_refused():
    with pytest.raises(ValueError, match="Unknown puppet model"):
        build_model("gpt")


def test_bedrock_needs_a_model_id():
    with pytest.raises(ValueError, match="model id"):
        build_model("bedrock")


@pytest.mark.slow
def test_an_other_value_of_the_option_is_a_usage_error():
    root = Path(__file__).resolve().parents[3]
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "puppets/openai-agents/test", "--puppet-model=gpt"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert result.returncode == pytest.ExitCode.USAGE_ERROR
    assert "invalid choice" in result.stderr


def test_the_metadata_names_the_model(recording_metadata, puppet_model, puppet_bedrock_model_id):
    expected = puppet_bedrock_model_id if puppet_model == "bedrock" else "scripted"
    assert recording_metadata["model"] == expected
    assert recording_metadata["puppet_model"] == puppet_model
