# Check a LangGraph agent through its trace

I want to assert on what my LangGraph graph did, node by node, and on the results of its tools.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. An adapter turns a LangGraph run into an `AgentExecution`, and the steps check its tool calls and trace. See the [Gherkin workbook](../gherkin-workbook.md) for the format and [Getting started](../getting-started.md) for a first test.

## The scenarios

<<< @/../examples/langgraph/features/langgraph_agent.feature{gherkin}

The adapter reads the graph run as a trace of node updates and as tool calls with their results. The steps are the same as for any other agent. `no tool call should report an error` works because the adapter pairs each call with its result.

## The setup

Install the extra and set the `agent` fixture. The graph is chosen by a Given step, so each scenario can run its own graph.

```shell
$ pip install "pytest-agent-bdd[langgraph]"
```

<<< @/../examples/langgraph/conftest.py{python}

<<< @/../examples/langgraph/test_langgraph_agent.py{python}

The graphs of the example use a fake chat model, so no API key is needed. In your project, build the graph you ship.

## Run it

```shell
$ pytest examples/langgraph
```

## What a failure looks like

I changed the graph so that it refunds without looking the order up first, then ran "Look up an order before refunding it".

```text
    pytest_agent_bdd.assertions.AgentBehaviorError: Tool 'lookup_order' was never called.

    --- agent execution ---
    status: completed
    input: {"message": "Refund order ORD-1"}
    output: Refund done.
    tool calls:
      1. process_refund({"order_id": "ORD-1"})
    trace (first 3 of 3):
      - {"event": "node_update", "node": "agent", "t": 761238.186348166, "messages": 1}
      - {"event": "node_update", "node": "tools", "t": 761238.187196291, "messages": 1}
      - {"event": "node_update", "node": "agent", "t": 761238.187524791, "messages": 1}
```

The trace excerpt shows the node updates: the agent node, the tools node, the agent node again.

## Next

- [Writing an adapter](../guides/adapters.md) for other frameworks.
