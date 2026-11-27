"""Optional-dependency detection, without importing the dependency."""

from __future__ import annotations

from importlib.util import find_spec


class MissingIntegrationError(ImportError):
    """An integration was requested but its optional dependency is not installed."""


def require_dependency(module_name: str, extra_name: str) -> None:
    """Raise an actionable error if ``module_name`` cannot be imported.

    ``module_name`` is the import name and ``extra_name`` the pip extra; they
    are kept separate because import and distribution names can differ.
    """
    if find_spec(module_name) is None:
        raise MissingIntegrationError(
            f"This integration requires '{module_name}'. "
            f"Install it with: pip install 'pytest-agent-bdd[{extra_name}]'"
        )
