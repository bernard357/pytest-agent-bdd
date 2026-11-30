"""The puppet contract, bound to the OpenAI Agents SDK implementation."""

from pathlib import Path

import pytest
from pytest_bdd import scenarios

pytest.importorskip("agents")


scenarios(str(Path(__file__).resolve().parents[3] / "fixtures" / "puppet"))
