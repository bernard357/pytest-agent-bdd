"""Bindings of the crm draft: the expected feature files against the example agent.

Replays the gherkin-from-spec-kit output without an API key: the agent is the
deterministic customer-support example, the scenarios are the drafted files in
`../expected/`. See the folder README to run it.
"""

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[4] / "examples" / "customer-support"))

from support_agent import support_agent  # noqa: E402

from pytest_agent_bdd import CallableAdapter  # noqa: E402


def pytest_configure(config: pytest.Config) -> None:
    expected = Path(__file__).parents[1] / "expected"
    for feature in sorted(expected.glob("*.feature")):
        for line in feature.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith("@"):
                for tag in re.findall(r"@([\w-]+)", line):
                    config.addinivalue_line("markers", f"{tag}: drafted from the crm fixture")


@pytest.fixture
def agent():
    return CallableAdapter(support_agent)
