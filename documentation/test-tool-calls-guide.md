---
sidebar_label: Tool-using agent
---
# Check that a tool-using agent behaves

I want to check that my support agent calls its tools in the right order, with the right arguments, and that it stops to ask before it moves money.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. Tool steps check which tools the agent called, in which order and with which arguments. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## The scenarios

The agent looks orders up, checks eligibility and processes refunds. These scenarios come straight from the example in the repository, so what you read here is what the test suite runs.

<<< @/../examples/customer-support/features/refund.feature#tool-using{gherkin}

Each step reads a field of the recorded run. The agent is not asked to explain itself. The steps use the tool calls, in order, with their arguments, plus the final answer.

| Goal | Step |
|---|---|
| Tool order | `the "lookup_order" tool should be invoked before the "check_refund_eligibility" tool` |
| Arguments | `the "process_refund" tool should be called with "amount" equal to "100"` |
| Something must not happen | `the agent should not invoke the "process_refund" tool` |
| Do not invent facts | `the response should mention "could not find"` |
| Failure of a dependency | `Given the agent input field "orders_service" is "down"`, then `the agent should invoke the "escalate" tool` |

The Given steps `the agent input field "confirmed" is "yes"` fill the input of the run. The agent reads them like any other field.

## The setup

The `agent` fixture wraps your agent in an adapter. Here the agent is a plain Python function that records its tool calls.

<<< @/../examples/customer-support/conftest.py{python}

Binding the feature files to pytest takes two lines.

<<< @/../examples/customer-support/test_customer_support.py{python}

## Run it

```shell
$ pip install pytest-agent-bdd
$ pytest examples/customer-support
```

## What a failure looks like

I broke the agent so that it processes the refund without checking eligibility, and ran "Process an authorized refund" again.

```text
    pytest_agent_bdd.assertions.AgentBehaviorError: Tool 'check_refund_eligibility' was never called.

    --- agent execution ---
    status: completed
    input: {"confirmed": "yes", "message": "Please refund order ORD-123"}
    output: Your refund of 100 EUR for order ORD-123 is processed (RF-ORD-123).
    tool calls:
      1. lookup_order({"order_id": "ORD-123", "service_up": true})
      2. process_refund({"order_id": "ORD-123", "amount": 100})
    trace (first 4 of 4):
      - {"event": "run_started", "t": 761137.883864875}
      - {"event": "tool_call", "t": 761137.883899291, "tool": "lookup_order", "arguments": {"order_id": "ORD-123", "service_up": true}}
      - {"event": "tool_call", "t": 761137.883902583, "tool": "process_refund", "arguments": {"order_id": "ORD-123", "amount": 100}}
      - {"event": "run_finished", "t": 761137.883904583, "status": "completed"}
```

The message names the missing tool, then shows the output, the tool calls in order and the start of the trace. You see what the agent did without opening a debugger.

## Next steps
- [Getting started](getting-started-guide.md) builds a first agent and scenario from scratch.
- [Handle non-deterministic agents](test-non-deterministic-agents-guide.md) when the same input does not always give the same behavior.
