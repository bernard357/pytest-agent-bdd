import os
import shutil
import sys
from pathlib import Path

import pytest

PI = os.environ.get("PI_EXECUTABLE") or shutil.which("pi")

# Without the pi program, this example is not collected.
collect_ignore_glob = [] if PI else ["test_*.py"]

# The scripted model endpoint is shared with the unit tests.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))


@pytest.fixture
def script():
    """The turns the scripted model plays: the Given steps fill it before Pi runs."""
    return []


@pytest.fixture
def agent(tmp_path, script):
    from pi_server import MODEL_ID, ScriptedServer, write_agent_dir

    from pytest_agent_bdd.integrations.pi import PiAdapter, PiAgent

    work = tmp_path / "work"
    work.mkdir()
    (work / "notes.txt").write_text("The launch is on Friday.\n", encoding="utf-8")
    with ScriptedServer(script) as server:
        # With a real model, drop the scripted server and name your provider and model.
        yield PiAdapter(
            PiAgent(
                cwd=work,
                executable=PI,
                provider="scripted",
                model=MODEL_ID,
                tools=["read", "grep", "find", "ls"],
                agent_dir=write_agent_dir(tmp_path / "agent", server.base_url),
            )
        )
