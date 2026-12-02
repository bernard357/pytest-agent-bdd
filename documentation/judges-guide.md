# Writing a judge

A judge evaluates an answer when a keyword check is not enough. It can be an LLM, a Python function, an external service or a human workflow. The plugin never assumes it is an LLM.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. A judge scores an answer when a keyword check is not enough, and a step such as `the response should pass evaluation by` calls it. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## The contract



A `Judgment` carries `passed`, a `score`, a `reason`, an optional `confidence` and free-form `metadata`.



## Register judges by name

Override the `judges` fixture in `conftest.py`:



## Use a judge in a scenario



## Next steps

Every judgment is checked against the judge contract before it is used:

- The result is a `Judgment`.
- `passed` is a bool.
- `score` is a number within [0, 1].
- `confidence` is `None` or within [0, 1].
- `reason` is a non-empty string.

A judge that raises, or returns a malformed judgment, fails with a `JudgeContractError`. This keeps a judge that misbehaves as software separate from a judge that judges badly.

A judge that returns well-formed judgments is not necessarily a good judge. Continue with [validating a judge](judge-validation-guide.md).
