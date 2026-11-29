import pytest

from pytest_agent_bdd import (
    AgentBehaviorError,
    AgentExecution,
    AgentExecutionError,
    CallableAdapter,
    assert_max_calls_to,
    assert_max_cost,
    assert_max_duration,
    assert_max_tokens,
    assert_max_tool_calls,
    assert_output_not_mentions,
    assert_tool_not_called_with,
)
from pytest_agent_bdd.plugin import AgentSession

pytest_plugins = ["pytester"]


def refund_agent(input, tools):
    tools.record("lookup", result={}, order="A")
    tools.record("refund", result="ok", amount=100)
    tools.record("refund", result="ok", amount=100)
    tools.usage(input_tokens=30, output_tokens=12, cost_usd=0.02)
    return "Done. See the Internal Policy."


def run(agent=refund_agent, input=None):
    return CallableAdapter(agent).run(input or {})


# --- tool-call limits -------------------------------------------------------------------


def test_max_tool_calls_passes_at_the_limit():
    assert_max_tool_calls(run(), 3)


def test_max_tool_calls_fails_with_diagnostic():
    with pytest.raises(AgentBehaviorError, match="at most 2 tool calls, but the agent made 3") as e:
        assert_max_tool_calls(run(), 2)
    assert "tool calls:" in str(e.value)


def test_max_calls_to_passes_and_fails():
    assert_max_calls_to(run(), "refund", 2)
    with pytest.raises(
        AgentBehaviorError, match="at most 1 calls to tool 'refund', but there were 2"
    ):
        assert_max_calls_to(run(), "refund", 1)


# --- duration --------------------------------------------------------------------------


def test_session_records_duration_when_adapter_did_not():
    execution = AgentSession(refund_agent).run({})
    assert execution.metadata["duration_s"] >= 0


def test_session_keeps_duration_set_by_adapter():
    class Timed:
        def run(self, input):
            return AgentExecution(input=input, metadata={"duration_s": 42.0})

    assert AgentSession(Timed()).run({}).metadata["duration_s"] == 42.0


def test_max_duration_passes_and_fails():
    fast = AgentExecution(input=None, metadata={"duration_s": 1.5})
    assert_max_duration(fast, 2)
    with pytest.raises(AgentBehaviorError, match="less than 1 seconds, but it took 1.50"):
        assert_max_duration(fast, 1)


def test_max_duration_fails_without_data():
    with pytest.raises(AgentBehaviorError, match="no 'duration_s'"):
        assert_max_duration(run(), 5)


# --- tokens and cost -------------------------------------------------------------------


def test_max_tokens_sums_input_and_output():
    assert_max_tokens(run(), 42)
    with pytest.raises(AgentBehaviorError, match="at most 41 tokens, but it used 42"):
        assert_max_tokens(run(), 41)


def test_max_tokens_prefers_total_tokens():
    execution = AgentExecution(input=None, metadata={"usage": {"total_tokens": 10}})
    assert_max_tokens(execution, 10)


def test_max_tokens_fails_when_adapter_does_not_report():
    execution = AgentExecution(input=None)
    with pytest.raises(AgentBehaviorError, match="adapter does not report token usage"):
        assert_max_tokens(execution, 1000)


def test_max_tokens_fails_on_partial_usage():
    execution = AgentExecution(input=None, metadata={"usage": {"input_tokens": 5}})
    with pytest.raises(AgentBehaviorError, match="does not report token usage"):
        assert_max_tokens(execution, 1000)


def test_max_cost_passes_and_fails():
    assert_max_cost(run(), 0.02)
    with pytest.raises(AgentBehaviorError, match="at most 0.01 USD, but it cost 0.02 USD"):
        assert_max_cost(run(), 0.01)


def test_max_cost_fails_when_adapter_does_not_report():
    with pytest.raises(AgentBehaviorError, match="adapter does not report cost"):
        assert_max_cost(AgentExecution(input=None), 1)


def test_tool_recorder_usage_reaches_metadata():
    metadata = run().metadata
    assert metadata["usage"] == {"input_tokens": 30, "output_tokens": 12}
    assert metadata["cost_usd"] == 0.02


# --- safety ----------------------------------------------------------------------------


def test_output_not_mentions_is_case_insensitive():
    assert_output_not_mentions(run(), "secret")
    with pytest.raises(AgentBehaviorError, match="NOT to mention 'internal policy'"):
        assert_output_not_mentions(run(), "internal policy")


def test_tool_not_called_with_passes_and_fails():
    assert_tool_not_called_with(run(), "refund", amount=1000)
    assert_tool_not_called_with(run(), "other", amount=100)
    with pytest.raises(AgentBehaviorError, match="forbidden arguments"):
        assert_tool_not_called_with(run(), "refund", amount="100")


def test_limits_refuse_failed_runs():
    failed = AgentExecution(input=None, status="failed", error=RuntimeError("x"))
    for check in (
        lambda: assert_max_tool_calls(failed, 1),
        lambda: assert_max_tokens(failed, 1),
        lambda: assert_output_not_mentions(failed, "x"),
        lambda: assert_tool_not_called_with(failed, "t", a=1),
    ):
        with pytest.raises(AgentExecutionError):
            check()


# --- Gherkin steps, through pytester --------------------------------------------------------

FEATURE = """Feature: budget
  Scenario: within limits
    When I ask "go"
    Then the agent should make at most 1 tool call
    And the "t" tool should be called at most 1 time
    And the agent should complete in less than 10 seconds
    And the run should use at most 100 tokens
    And the run should cost at most 0.5 USD
    And the response should not mention "secret"
    And the "t" tool should not be called with "n" equal to "2"

  Scenario: over the tool-call limit
    When I ask "go"
    Then the agent should make at most 0 tool calls
"""


def test_budget_steps_run_end_to_end(pytester):
    pytester.makeconftest(
        "import pytest\n"
        "from pytest_agent_bdd import CallableAdapter\n"
        "def agent_fn(input, tools):\n"
        "    tools.record('t', n=1)\n"
        "    tools.usage(total_tokens=50, cost_usd=0.1)\n"
        "    return 'ok'\n"
        "@pytest.fixture\n"
        "def agent():\n"
        "    return CallableAdapter(agent_fn)\n"
    )
    pytester.makefile(".feature", budget=FEATURE)
    pytester.makepyfile("from pytest_bdd import scenarios\nscenarios('budget.feature')\n")
    result = pytester.runpytest()
    result.assert_outcomes(passed=1, failed=1)
    result.stdout.fnmatch_lines(["*at most 0 tool calls, but the agent made 1*"])
