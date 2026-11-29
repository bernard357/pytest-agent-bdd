import sys
from importlib.util import find_spec
from pathlib import Path

import pytest

# Without the langgraph extra, this example is not collected.
collect_ignore_glob = [] if find_spec("langgraph") else ["test_*.py"]

# The deterministic graphs are shared with the unit tests.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))


@pytest.fixture
def agent():
    from pytest_agent_bdd.integrations.langgraph import LangGraphAdapter

    # The graph is chosen per scenario by the Given step in test_langgraph_agent.py.
    return LangGraphAdapter(graph=None)
