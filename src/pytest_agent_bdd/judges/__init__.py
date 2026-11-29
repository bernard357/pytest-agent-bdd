"""Pluggable judges: any object with ``evaluate(...) -> Judgment``.

The plugin never assumes a judge is an LLM. It may be a Python function, an
external service, a human workflow, or an LLM -- all behind the same contract.
"""

from __future__ import annotations

import math
from typing import Any, Protocol, runtime_checkable

from ..models import Judgment


@runtime_checkable
class Judge(Protocol):
    """Anything that can judge an answer: an LLM, a function, a service or a human."""

    def evaluate(
        self,
        *,
        input: str,
        actual: str,
        expected: str,
        context: dict[str, Any] | None = None,
    ) -> Judgment:
        """Judge ``actual`` against ``expected`` and return a normalized verdict."""
        ...


class JudgeContractError(AssertionError):
    """The judge misbehaved as software (as opposed to judging badly)."""


def get_judge(judges: dict[str, Any], name: str) -> Judge:
    """Look up a registered judge by name, failing with the list of available names."""
    if name not in judges:
        raise JudgeContractError(
            f"Judge '{name}' is not registered. Available judges: {sorted(judges) or 'none'}. "
            "Register judges by overriding the `judges` fixture in conftest.py."
        )
    judge = judges[name]
    if not isinstance(judge, Judge):
        raise JudgeContractError(
            f"Judge '{name}' has no evaluate(*, input, actual, expected) method."
        )
    return judge


def check_judgment(judgment: Any, judge_name: str = "judge") -> Judgment:
    """Contract test applied to every judgment: reject malformed results."""
    if not isinstance(judgment, Judgment):
        raise JudgeContractError(
            f"{judge_name} returned {type(judgment).__name__}, expected pytest_agent_bdd.Judgment."
        )
    if not isinstance(judgment.passed, bool):
        raise JudgeContractError(f"{judge_name}: 'passed' must be a bool, got {judgment.passed!r}.")
    if not _unit_interval(judgment.score):
        raise JudgeContractError(
            f"{judge_name}: 'score' must be within [0, 1], got {judgment.score!r}."
        )
    if judgment.confidence is not None and not _unit_interval(judgment.confidence):
        raise JudgeContractError(
            f"{judge_name}: 'confidence' must be None or within [0, 1], "
            f"got {judgment.confidence!r}."
        )
    if not isinstance(judgment.reason, str) or not judgment.reason.strip():
        raise JudgeContractError(f"{judge_name}: 'reason' must be a non-empty string.")
    return judgment


def run_judge(
    judge: Judge,
    *,
    input: str,
    actual: str,
    expected: str,
    context: dict[str, Any] | None = None,
    judge_name: str = "judge",
) -> Judgment:
    """Evaluate and enforce the judge contract on the result."""
    try:
        result = judge.evaluate(input=input, actual=actual, expected=expected, context=context)
    except Exception as exc:
        raise JudgeContractError(f"{judge_name} raised {type(exc).__name__}: {exc}") from exc
    return check_judgment(result, judge_name)


def _unit_interval(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and not math.isnan(value)
        and 0.0 <= value <= 1.0
    )


__all__ = ["Judge", "JudgeContractError", "check_judgment", "get_judge", "run_judge"]
