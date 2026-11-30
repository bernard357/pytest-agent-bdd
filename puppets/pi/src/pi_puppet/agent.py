"""A factory of Pi runs for a world."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from puppet_prompt import SYSTEM_PROMPT

from pytest_agent_bdd.integrations.pi import PiAgent

from .brain import MODEL_ID, PROVIDER, write_models
from .tools import SKILLS_VARIABLE, WORLD_VARIABLE

SRC = Path(__file__).resolve().parents[1]
COMMON = Path(__file__).resolve().parents[3] / "common"
EXTENSION = Path(__file__).resolve().parents[2] / "extension" / "puppet-tools.ts"

BEDROCK_PROVIDER = "amazon-bedrock"

# Pi starts with only the tools of the extension, and reads no AGENTS.md and no skill folder:
# the skill reaches the model through the load_skill tool, as in the other puppets.
ISOLATION = ["--no-builtin-tools", "--no-context-files", "--no-skills"]


def model_options(
    model: str, bedrock_model_id: str | None, agent_dir: Path, base_url: str | None
) -> tuple[str, str]:
    """The provider and model of Pi for ``--puppet-model``; writes ``models.json`` if scripted."""
    if model == "scripted":
        if not base_url:
            raise ValueError("The scripted model needs the base URL of the scripted server")
        write_models(agent_dir, base_url)
        return PROVIDER, MODEL_ID
    if model == "bedrock":
        if not bedrock_model_id:
            raise ValueError("A Bedrock model id is required for the bedrock model")
        agent_dir.mkdir(parents=True, exist_ok=True)
        return BEDROCK_PROVIDER, bedrock_model_id
    raise ValueError(f"Unknown puppet model: {model!r}")


def build_agent(
    world: str | Path,
    skills_dir: str | Path,
    workdir: str | Path,
    model: str = "scripted",
    bedrock_model_id: str | None = None,
    base_url: str | None = None,
    executable: str = "pi",
) -> PiAgent:
    """Describe a fresh Pi run: the chosen model, the five tools, the world behind them.

    ``workdir`` holds the working folder and the dedicated agent folder of Pi, so that no
    setting, skill or extension of the developer reaches the run.
    """
    workdir = Path(workdir)
    cwd, agent_dir = workdir / "work", workdir / "agent"
    cwd.mkdir(parents=True, exist_ok=True)
    provider, model_id = model_options(model, bedrock_model_id, agent_dir, base_url)
    python_path = os.pathsep.join(
        [str(SRC), str(COMMON), *filter(None, [os.environ.get("PYTHONPATH")])]
    )
    return PiAgent(
        cwd=cwd,
        provider=provider,
        model=model_id,
        extensions=[EXTENSION],
        system_prompt=SYSTEM_PROMPT,
        agent_dir=agent_dir,
        executable=executable,
        env={
            "PI_PUPPET_PYTHON": sys.executable,
            "PYTHONPATH": python_path,
            WORLD_VARIABLE: str(Path(world).resolve()),
            SKILLS_VARIABLE: str(Path(skills_dir).resolve()),
        },
        extra_args=ISOLATION,
    )
