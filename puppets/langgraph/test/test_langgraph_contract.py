"""The puppet contract, bound to the LangGraph implementation."""

from pathlib import Path

import pytest
from pytest_bdd import scenarios

pytest.importorskip("langgraph.graph")

scenarios(str(Path(__file__).resolve().parents[3] / "fixtures" / "puppet"))
