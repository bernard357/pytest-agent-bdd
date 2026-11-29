"""The generated API reference names every exported symbol."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

import pytest_agent_bdd

pytest.importorskip("griffe")

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "generate_reference.py"


@pytest.fixture(scope="module")
def reference() -> str:
    spec = importlib.util.spec_from_file_location("generate_reference", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build_reference()


def test_reference_has_a_title(reference: str) -> None:
    assert reference.startswith("# Reference")


@pytest.mark.parametrize("name", pytest_agent_bdd.__all__)
def test_reference_names_exported_symbol(reference: str, name: str) -> None:
    if name.startswith("__"):
        pytest.skip("not part of the API")
    assert f"`{name}`" in reference
