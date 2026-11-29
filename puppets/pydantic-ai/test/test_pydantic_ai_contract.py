"""The puppet contract, bound to the Pydantic AI implementation."""

from pathlib import Path

import pytest
from pytest_bdd import scenarios

pytest.importorskip("pydantic_ai")

scenarios(str(Path(__file__).resolve().parents[3] / "fixtures" / "puppet"))
