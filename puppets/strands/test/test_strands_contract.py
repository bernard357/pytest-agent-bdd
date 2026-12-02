"""The puppet contract, bound to the Strands implementation."""

from pathlib import Path

import pytest
from pytest_bdd import scenarios

pytest.importorskip("strands.types")

scenarios(str(Path(__file__).resolve().parents[3] / "fixtures" / "puppet"))
