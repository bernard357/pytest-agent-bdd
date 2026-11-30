"""The puppet contract, bound to the Pi implementation."""

from pathlib import Path

from pytest_bdd import scenarios

scenarios(str(Path(__file__).resolve().parents[3] / "fixtures" / "puppet"))
