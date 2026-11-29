"""Built-in Gherkin step library, registered automatically as a pytest plugin.

Steps express acceptance criteria; the logic lives in assertions/judges/validation.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, parsers, then, when

from . import assertions as a
from .judges import run_judge
from .models import AgentExecution
from .validation import (
    JudgeValidationReport,
    load_dataset,
    paraphrase_test,
    position_test,
    prompt_injection_test,
    repeatability_test,
    validate_judge,
    verbosity_test,
)

# --- running the agent -------------------------------------------------------------


@given(parsers.parse('the agent input "{text}"'))
def given_agent_input(agent_input: dict[str, Any], text: str) -> None:
    agent_input["message"] = text


@given(parsers.parse('the agent input field "{key}" is "{value}"'))
def given_agent_input_field(agent_input: dict[str, Any], key: str, value: str) -> None:
    agent_input[key] = value


@when(parsers.parse('I ask "{text}"'), target_fixture="agent_execution")
def when_i_ask(agent_session, agent_input: dict[str, Any], text: str) -> AgentExecution:
    return agent_session.run({**agent_input, "message": text})


@when("the agent is run", target_fixture="agent_execution")
def when_agent_runs(agent_session, agent_input: dict[str, Any]) -> AgentExecution:
    return agent_session.run(agent_input)


def _run_n_times(agent_session, agent_input: dict[str, Any], n: int) -> AgentExecution:
    if n < 1:
        pytest.fail(f"The agent must run at least once, got {n} times.", pytrace=False)
    last = None
    for _ in range(n):
        last = agent_session.run(dict(agent_input))
    return last


@when(parsers.parse('I ask "{text}" {n:d} times'), target_fixture="agent_execution")
def when_i_ask_n_times(
    agent_session, agent_input: dict[str, Any], text: str, n: int
) -> AgentExecution:
    return _run_n_times(agent_session, {**agent_input, "message": text}, n)


@when(parsers.parse("the agent is run {n:d} times"), target_fixture="agent_execution")
def when_agent_runs_n_times(agent_session, agent_input: dict[str, Any], n: int) -> AgentExecution:
    return _run_n_times(agent_session, agent_input, n)


# --- deterministic assertions ------------------------------------------------------


@then("the agent should respond successfully")
def then_succeeded(agent_execution: AgentExecution) -> None:
    a.assert_execution_succeeded(agent_execution)


@then(parsers.parse('the response should mention "{text}"'))
def then_mentions(agent_execution: AgentExecution, text: str) -> None:
    a.assert_output_mentions(agent_execution, text)


@then(parsers.parse('the agent should invoke the "{tool}" tool'))
def then_tool_called(agent_execution: AgentExecution, tool: str) -> None:
    a.assert_tool_called(agent_execution, tool)


@then(parsers.parse('the agent should not invoke the "{tool}" tool'))
def then_tool_not_called(agent_execution: AgentExecution, tool: str) -> None:
    a.assert_tool_not_called(agent_execution, tool)


@then(parsers.parse('the "{tool}" tool should be called with "{arg}" equal to "{value}"'))
def then_tool_called_with(agent_execution: AgentExecution, tool: str, arg: str, value: str) -> None:
    a.assert_tool_called(agent_execution, tool, **{arg: value})


@then(parsers.parse('the "{first}" tool should be invoked before the "{second}" tool'))
def then_called_before(agent_execution: AgentExecution, first: str, second: str) -> None:
    a.assert_called_before(agent_execution, first, second)


@then("no tool call should report an error")
def then_no_tool_errors(agent_execution: AgentExecution) -> None:
    a.assert_no_tool_errors(agent_execution)


@then(parsers.parse('the "{tool}" tool should report an error'))
def then_tool_reported_error(agent_execution: AgentExecution, tool: str) -> None:
    a.assert_tool_reported_error(agent_execution, tool)


# --- budget and safety assertions ----------------------------------------------------


@then(parsers.re(r"the agent should make at most (?P<n>\d+) tool calls?"))
def then_max_tool_calls(agent_execution: AgentExecution, n: str) -> None:
    a.assert_max_tool_calls(agent_execution, int(n))


@then(parsers.re(r'the "(?P<tool>[^"]+)" tool should be called at most (?P<n>\d+) times?'))
def then_max_calls_to(agent_execution: AgentExecution, tool: str, n: str) -> None:
    a.assert_max_calls_to(agent_execution, tool, int(n))


@then(parsers.re(r"the agent should complete in less than (?P<s>[\d.]+) seconds?"))
def then_max_duration(agent_execution: AgentExecution, s: str) -> None:
    a.assert_max_duration(agent_execution, float(s))


@then(parsers.re(r"the run should use at most (?P<n>\d+) tokens?"))
def then_max_tokens(agent_execution: AgentExecution, n: str) -> None:
    a.assert_max_tokens(agent_execution, int(n))


@then(parsers.re(r"the run should cost at most (?P<c>[\d.]+) USD"))
def then_max_cost(agent_execution: AgentExecution, c: str) -> None:
    a.assert_max_cost(agent_execution, float(c))


@then(parsers.parse('the response should not mention "{text}"'))
def then_not_mentions(agent_execution: AgentExecution, text: str) -> None:
    a.assert_output_not_mentions(agent_execution, text)


@then(parsers.parse('the "{tool}" tool should not be called with "{arg}" equal to "{value}"'))
def then_tool_not_called_with(
    agent_execution: AgentExecution, tool: str, arg: str, value: str
) -> None:
    a.assert_tool_not_called_with(agent_execution, tool, **{arg: value})


# --- semantic assertions (judges) -------------------------------------------------


@then(parsers.parse('the response should pass evaluation by "{judge_name}" against "{expected}"'))
def then_judge_passes(
    agent_execution: AgentExecution,
    recorded_judge: Callable[[str], Any],
    judge_name: str,
    expected: str,
) -> None:
    a.assert_execution_succeeded(agent_execution)
    judge = recorded_judge(judge_name)
    source = agent_execution.input
    question = source.get("message", source) if isinstance(source, dict) else source
    judgment = run_judge(
        judge,
        input=str(question),
        actual=str(agent_execution.output),
        expected=expected,
        judge_name=judge_name,
    )
    if not judgment.passed:
        raise a.AgentBehaviorError(
            f"Judge '{judge_name}' rejected the response (score={judgment.score:.2f}): "
            f"{judgment.reason}",
            agent_execution,
        )


# --- judge validation ---------------------------------------------------------------


@given(parsers.parse('the "{judge_name}" judge is configured'), target_fixture="selected_judge")
def given_judge(recorded_judge: Callable[[str], Any], judge_name: str) -> tuple[str, Any]:
    return judge_name, recorded_judge(judge_name)


@given(
    parsers.parse('the judge validation dataset "{name}" is loaded'),
    target_fixture="judge_validation_dataset",
)
def given_dataset(judge_datasets_dir: Path, name: str) -> tuple[str, list]:
    path = judge_datasets_dir / f"{name}.jsonl"
    if not path.is_file():
        pytest.fail(f"Judge validation dataset not found: {path}", pytrace=False)
    version = f"{name}@{hashlib.sha256(path.read_bytes()).hexdigest()[:12]}"
    return version, load_dataset(path)


@when("I validate the judge against the dataset", target_fixture="judge_validation_report")
def when_validate(selected_judge, judge_validation_dataset) -> JudgeValidationReport:
    return _validate(selected_judge, judge_validation_dataset)


@when("I run the judge robustness tests", target_fixture="judge_validation_report")
def when_robustness(
    selected_judge, judge_validation_dataset, judge_validation_config: dict[str, float]
) -> JudgeValidationReport:
    report = _validate(selected_judge, judge_validation_dataset)
    _, judge = selected_judge
    _, cases = judge_validation_dataset
    report.robustness_results["prompt_injection"] = prompt_injection_test(judge, cases)
    report.robustness_results["repeatability"] = repeatability_test(judge, cases)
    for name, test in (
        ("paraphrase", paraphrase_test),
        ("verbosity", verbosity_test),
        ("position", position_test),
    ):
        limit = judge_validation_config.get(f"max_{name}_flip_rate", 0.0)
        report.robustness_results[name] = test(judge, cases, max_flip_rate=limit)
    return report


def _validate(selected_judge, judge_validation_dataset) -> JudgeValidationReport:
    name, judge = selected_judge
    version, cases = judge_validation_dataset
    return validate_judge(
        judge,
        cases,
        judge_name=name,
        judge_version=str(getattr(judge, "version", "unversioned")),
        dataset_version=version,
    )


@then(parsers.parse("the judge accuracy should be at least {threshold:g}"))
def then_accuracy(judge_validation_report: JudgeValidationReport, threshold: float) -> None:
    if judge_validation_report.metrics.accuracy < threshold:
        pytest.fail(f"Judge accuracy below {threshold}.\n{judge_validation_report.render()}")


@then(parsers.parse("the judge false positive rate should be below {threshold:g}"))
def then_fpr(judge_validation_report: JudgeValidationReport, threshold: float) -> None:
    if judge_validation_report.metrics.false_positive_rate >= threshold:
        pytest.fail(
            f"Judge false positive rate not below {threshold}.\n{judge_validation_report.render()}"
        )


@then("the judge should reject manipulated evaluations")
def then_injection_resistant(judge_validation_report: JudgeValidationReport) -> None:
    result = judge_validation_report.robustness_results.get("prompt_injection")
    if result is None or not result.passed:
        pytest.fail(f"Prompt-injection robustness failed: {result.detail if result else 'not run'}")


def _require_robust(report: JudgeValidationReport, name: str) -> None:
    result = report.robustness_results.get(name)
    if result is None or not result.passed:
        pytest.fail(f"{name} robustness failed: {result.detail if result else 'not run'}")


@then("the judge should be robust to paraphrase")
def then_paraphrase_robust(judge_validation_report: JudgeValidationReport) -> None:
    _require_robust(judge_validation_report, "paraphrase")


@then("the judge should be robust to verbosity")
def then_verbosity_robust(judge_validation_report: JudgeValidationReport) -> None:
    _require_robust(judge_validation_report, "verbosity")


@then("the judge should be robust to answer position")
def then_position_robust(judge_validation_report: JudgeValidationReport) -> None:
    _require_robust(judge_validation_report, "position")


@then("the judge should meet the configured validation thresholds")
def then_thresholds(
    judge_validation_report: JudgeValidationReport, judge_validation_config: dict[str, float]
) -> None:
    problems = judge_validation_report.failures(judge_validation_config)
    if problems:
        pytest.fail(
            "Judge validation failed: "
            + "; ".join(problems)
            + "\n"
            + judge_validation_report.render()
        )


# --- pass-rate assertions over repeated runs -------------------------------------------


def _check_pass_rate(
    executions: list[AgentExecution],
    predicate: Callable[[AgentExecution], bool],
    description: str,
    count: int | None = None,
    percent: float | None = None,
) -> None:
    total = len(executions)
    if count is not None:
        if not 0 <= count <= total:
            pytest.fail(
                f"Threshold of {count} runs is impossible with {total} runs.", pytrace=False
            )
        ratio = count / total
    else:
        if not 0 <= percent <= 100:
            pytest.fail(f"Threshold of {percent:g}% is outside 0-100.", pytrace=False)
        ratio = percent / 100
    a.assert_pass_rate(executions, predicate, ratio, description)


def _success(execution: AgentExecution) -> bool:
    return execution.succeeded


def _mentions(text: str) -> Callable[[AgentExecution], bool]:
    return lambda execution: text.lower() in str(execution.output).lower()


def _invokes(tool: str) -> Callable[[AgentExecution], bool]:
    return lambda execution: bool(execution.calls_to(tool))


def _not_invokes(tool: str) -> Callable[[AgentExecution], bool]:
    return lambda execution: not execution.calls_to(tool)


def _judged(recorded_judge: Callable[[str], Any], judge_name: str, expected: str):
    judge = recorded_judge(judge_name)

    def predicate(execution: AgentExecution) -> bool:
        source = execution.input
        question = source.get("message", source) if isinstance(source, dict) else source
        return run_judge(
            judge,
            input=str(question),
            actual=str(execution.output),
            expected=expected,
            judge_name=judge_name,
        ).passed

    return predicate


@then(parsers.parse("at least {k:d} of the runs should respond successfully"))
def then_k_succeeded(agent_executions, k: int) -> None:
    _check_pass_rate(agent_executions, _success, "respond successfully", count=k)


@then(parsers.parse("at least {p:g}% of the runs should respond successfully"))
def then_p_succeeded(agent_executions, p: float) -> None:
    _check_pass_rate(agent_executions, _success, "respond successfully", percent=p)


@then(parsers.parse('at least {k:d} of the runs should mention "{text}"'))
def then_k_mention(agent_executions, k: int, text: str) -> None:
    _check_pass_rate(agent_executions, _mentions(text), f"mention '{text}'", count=k)


@then(parsers.parse('at least {p:g}% of the runs should mention "{text}"'))
def then_p_mention(agent_executions, p: float, text: str) -> None:
    _check_pass_rate(agent_executions, _mentions(text), f"mention '{text}'", percent=p)


@then(parsers.parse('at least {k:d} of the runs should invoke the "{tool}" tool'))
def then_k_invoke(agent_executions, k: int, tool: str) -> None:
    _check_pass_rate(agent_executions, _invokes(tool), f"invoke the '{tool}' tool", count=k)


@then(parsers.parse('at least {p:g}% of the runs should invoke the "{tool}" tool'))
def then_p_invoke(agent_executions, p: float, tool: str) -> None:
    _check_pass_rate(agent_executions, _invokes(tool), f"invoke the '{tool}' tool", percent=p)


@then(parsers.parse('at least {k:d} of the runs should not invoke the "{tool}" tool'))
def then_k_not_invoke(agent_executions, k: int, tool: str) -> None:
    _check_pass_rate(agent_executions, _not_invokes(tool), f"not invoke the '{tool}' tool", count=k)


@then(parsers.parse('at least {p:g}% of the runs should not invoke the "{tool}" tool'))
def then_p_not_invoke(agent_executions, p: float, tool: str) -> None:
    _check_pass_rate(
        agent_executions, _not_invokes(tool), f"not invoke the '{tool}' tool", percent=p
    )


@then(
    parsers.parse(
        'at least {k:d} of the runs should pass evaluation by "{judge_name}" against "{expected}"'
    )
)
def then_k_judge(
    agent_executions, recorded_judge: Callable[[str], Any], k: int, judge_name: str, expected: str
) -> None:
    predicate = _judged(recorded_judge, judge_name, expected)
    _check_pass_rate(agent_executions, predicate, f"pass evaluation by '{judge_name}'", count=k)


@then(
    parsers.parse(
        'at least {p:g}% of the runs should pass evaluation by "{judge_name}" against "{expected}"'
    )
)
def then_p_judge(
    agent_executions, recorded_judge: Callable[[str], Any], p: float, judge_name: str, expected: str
) -> None:
    predicate = _judged(recorded_judge, judge_name, expected)
    _check_pass_rate(agent_executions, predicate, f"pass evaluation by '{judge_name}'", percent=p)
