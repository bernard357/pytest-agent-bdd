"""The --puppet-model option and the model of Pi it configures."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from pi_puppet.agent import BEDROCK_PROVIDER, model_options
from pi_puppet.brain import MODEL_ID, PROVIDER


def test_the_option_is_one_of_the_two_models(puppet_model):
    assert puppet_model in ("scripted", "bedrock")


def test_the_scripted_model_is_the_only_model_of_pi(tmp_path):
    assert model_options("scripted", None, tmp_path, "http://127.0.0.1:1/v1") == (
        PROVIDER,
        MODEL_ID,
    )
    providers = json.loads((tmp_path / "models.json").read_text())["providers"]
    assert list(providers) == [PROVIDER]
    assert providers[PROVIDER]["baseUrl"] == "http://127.0.0.1:1/v1"


def test_the_scripted_model_needs_the_server(tmp_path):
    with pytest.raises(ValueError, match="base URL"):
        model_options("scripted", None, tmp_path, None)


def test_bedrock_uses_the_bedrock_provider_of_pi(tmp_path):
    assert model_options("bedrock", "qwen.qwen3-32b-v1:0", tmp_path, None) == (
        BEDROCK_PROVIDER,
        "qwen.qwen3-32b-v1:0",
    )
    assert not (tmp_path / "models.json").exists()


def test_bedrock_needs_a_model_id(tmp_path):
    with pytest.raises(ValueError, match="model id"):
        model_options("bedrock", None, tmp_path, None)


def test_an_unknown_model_is_refused(tmp_path):
    with pytest.raises(ValueError, match="Unknown puppet model"):
        model_options("gpt", None, tmp_path, None)


@pytest.mark.slow
def test_an_other_value_of_the_option_is_a_usage_error():
    root = Path(__file__).resolve().parents[3]
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "puppets/pi/test", "--puppet-model=gpt"],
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
