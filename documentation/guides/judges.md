# Writing a judge

A judge evaluates an answer when a keyword check is not enough. It can be an LLM, a Python function, an external service or a human workflow. The plugin never assumes it is an LLM.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. A judge scores an answer when a keyword check is not enough, and a step such as `the response should pass evaluation by` calls it. See the [Gherkin workbook](../gherkin-workbook.md) for the format and [Getting started](../getting-started.md) for a first test.

## The contract

```python
class Judge(Protocol):
    def evaluate(
        self, *, input: str, actual: str, expected: str, context: dict | None = None
    ) -> Judgment: ...
```

A `Judgment` carries `passed`, a `score`, a `reason`, an optional `confidence` and free-form `metadata`.

```python
from pytest_agent_bdd import Judgment


class KeywordJudge:
    version = "0.1"

    def evaluate(self, *, input, actual, expected, context=None) -> Judgment:
        keywords = set(expected.lower().split())
        found = {word for word in keywords if word in actual.lower()}
        score = len(found) / len(keywords) if keywords else 0.0
        return Judgment(
            passed=score == 1.0,
            score=score,
            reason=f"matched {len(found)}/{len(keywords)} key terms",
        )
```

## Register judges by name

Override the `judges` fixture in `conftest.py`:

```python
import pytest


@pytest.fixture
def judges():
    return {"keywords": KeywordJudge()}
```

## Use a judge in a scenario

```gherkin
Then the response should pass evaluation by "keywords" against "Refunds accepted within 30 days"
```

## What the plugin checks

Every judgment is checked against the judge contract before it is used:

- The result is a `Judgment`.
- `passed` is a bool.
- `score` is a number within [0, 1].
- `confidence` is `None` or within [0, 1].
- `reason` is a non-empty string.

A judge that raises, or returns a malformed judgment, fails with a `JudgeContractError`. This keeps a judge that misbehaves as software separate from a judge that judges badly.

A judge that returns well-formed judgments is not necessarily a good judge. Continue with [validating a judge](judge-validation.md).
