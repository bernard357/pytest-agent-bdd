"""The runtime version is the version of the installed distribution."""

import re
from importlib.metadata import version

import pytest_agent_bdd


def test_version_matches_installed_distribution():
    assert pytest_agent_bdd.__version__ == version("pytest-agent-bdd")


def test_version_is_a_pep440_string():
    assert re.match(r"^\d+(\.\d+)*", pytest_agent_bdd.__version__)
