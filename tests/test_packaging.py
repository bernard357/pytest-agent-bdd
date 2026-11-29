"""Every framework extra ships with its adapter."""

from __future__ import annotations

import sys
from pathlib import Path

from pytest_agent_bdd.integrations import BUILTIN_INTEGRATIONS

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    import tomli as tomllib

PYPROJECT = Path(__file__).resolve().parent.parent / "pyproject.toml"
TOOLING_EXTRAS = {"dev", "docs"}


def test_every_framework_extra_has_a_builtin_adapter() -> None:
    data = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))
    extras = set(data["project"]["optional-dependencies"]) - TOOLING_EXTRAS
    orphans = sorted(extras - set(BUILTIN_INTEGRATIONS))
    assert not orphans, f"extras without an adapter in BUILTIN_INTEGRATIONS: {orphans}"
