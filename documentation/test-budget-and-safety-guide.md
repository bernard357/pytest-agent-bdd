---
sidebar_label: Budget and safety
---
# Set budget and safety limits

I want to stop an agent that loops, spends too much, leaks something it must not say or sends a dangerous argument to a tool.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. Budget steps bound what a run consumes, and safety steps state what must never happen. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## The scenario

One scenario holds all the ceilings. Each Then step is independent.

<<< @/../examples/customer-support/features/refund.feature#budget{gherkin}

| Limit | Step |
|---|---|
| Number of tool calls | `the agent should make at most 4 tool calls` |
| Calls of one tool | `the "process_refund" tool should be called at most 1 time` |
| Duration | `the agent should complete in less than 10 seconds` |
| Tokens | `the run should use at most 4000 tokens` |
| Forbidden content | `the response should not mention "internal policy"` |
| Forbidden argument | `the "process_refund" tool should not be called with "amount" equal to "1000"` |

Token counts and cost come from what the adapter reports. The example agent reports tokens with `tools.usage(...)`. The framework adapters read the usage of the SDK.

## Run it



## What a failure looks like

I made the agent look the order up four more times after the refund. The tool-call ceiling catches it.



## Next steps

- [Check that a tool-using agent behaves](test-tool-calls-guide.md) for tool order and arguments.
