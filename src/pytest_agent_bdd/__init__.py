"""pytest-agent-bdd: human-owned behavioral contracts for AI agents, in Gherkin, run by pytest."""

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _distribution_version

from .adapters import AgentAdapter, CallableAdapter, ToolRecorder, as_adapter
from .assertions import (
    AgentBehaviorError,
    AgentExecutionError,
    assert_called_before,
    assert_execution_succeeded,
    assert_max_calls_to,
    assert_max_cost,
    assert_max_duration,
    assert_max_tokens,
    assert_max_tool_calls,
    assert_no_tool_errors,
    assert_output_mentions,
    assert_output_not_mentions,
    assert_pass_rate,
    assert_tool_called,
    assert_tool_not_called,
    assert_tool_not_called_with,
    assert_tool_reported_error,
)
from .contract import AdapterContract
from .judges import Judge, JudgeContractError, check_judgment, get_judge, run_judge
from .models import AgentExecution, Judgment, ToolCall
from .validation import JudgeTestCase, JudgeValidationReport, load_dataset, validate_judge

try:
    __version__ = _distribution_version("pytest-agent-bdd")
except PackageNotFoundError:  # running from an uninstalled source tree
    __version__ = "0+unknown"

__all__ = [
    "AdapterContract",
    "AgentAdapter",
    "AgentBehaviorError",
    "AgentExecution",
    "AgentExecutionError",
    "CallableAdapter",
    "Judge",
    "JudgeContractError",
    "JudgeTestCase",
    "JudgeValidationReport",
    "Judgment",
    "ToolCall",
    "ToolRecorder",
    "as_adapter",
    "assert_called_before",
    "assert_execution_succeeded",
    "assert_max_calls_to",
    "assert_max_cost",
    "assert_max_duration",
    "assert_max_tokens",
    "assert_max_tool_calls",
    "assert_no_tool_errors",
    "assert_output_mentions",
    "assert_output_not_mentions",
    "assert_pass_rate",
    "assert_tool_called",
    "assert_tool_not_called",
    "assert_tool_not_called_with",
    "assert_tool_reported_error",
    "check_judgment",
    "get_judge",
    "load_dataset",
    "run_judge",
    "validate_judge",
]
