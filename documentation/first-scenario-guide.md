# Your first scenario

__What you need to know.__ A scenario is one example of behaviour, written in Gherkin as steps that start with Given, When or Then. pytest-agent-bdd provides the steps, and an adapter connects your agent to them. If a word is unfamiliar, the [Gherkin workbook](gherkin-workbook.md) explains the format and [Getting started](getting-started-guide.md) installs the package.

This guide is the path for a team that has never written Gherkin, and for whom the agentic scenarios will be the first ones. It goes from a critical user journey to a first curated scenario running in CI, in seven short steps. The worked example is the puppet purchasing assistant of this repository: its contract lives in `fixtures/puppet/`, and every snippet below is included from its feature files, so this page cannot drift from the code.

## The loop {#loop}

```mermaid
flowchart LR
    A[Spec or skills] --> B[Agent]
    B --> C[Curated Gherkin contract]
    C --> D[pytest in CI]
    D -->|red| E[Fix the agent, the spec or the contract]
    E --> A
    D -->|green| F[Merge]
    H[A person reviews the contract] --> C
```

Specs and skills steer what the agent generates. The contract is the outside reference: a person curates it, pytest checks the agent against it in CI, and a failure sends you back to the agent, the spec or the contract. The gate is only as good as the review of step 3.

## 1. Pick a critical journey {#journey}

Start from a journey your users take, not from a feature list. A good first journey has an observable outcome and crosses one decision that matters: an approval, a refusal, a budget, a retry.

For the puppet, that journey is a purchase above the approval threshold:

<<< @/../fixtures/puppet/approval.feature{gherkin}

Write your journey as one sentence with the actor, the request and the outcome: "a requester orders 3 chairs above the approval threshold, the approver accepts, and the order is placed with a PO reference". The scenario you write next is one example of that sentence.

## 2. Draft the scenario {#draft}

### Route A: from a Spec Kit spec {#from-spec}

If the team writes specs with Spec Kit, install the `agent-bdd` extension (see [From a Spec Kit spec](spec-kit-guide.md)) and hand the spec to the drafting command:

```text
/speckit.agent-bdd.draft specs/NNN-<short-name>/spec.md
```

It first sorts the acceptance items: those about the agent become scenarios, and the others are listed as unit tests to write. Once you agree with the list, it drafts one feature file per journey into `features/`, with a `# Source:` header, `@FR-xxx` tags on each scenario, the wording of the spec's acceptance items, and `# TODO` comments wherever the spec is ambiguous instead of invented steps. Then:

```text
/speckit.agent-bdd.scaffold
/speckit.agent-bdd.verify
```

`scaffold` reports each step that no definition binds, built-in or project, scaffolds a failing stub for it and registers the tags as markers. `verify` reports the requirements that no scenario and no unit test cites, and the citations that point at no requirement.

The draft is an input to your review, never the contract: the agent drafts, a person decides.

### Route B: by hand from a template {#by-hand}

Without a spec, write the file yourself. Start from this template, in `features/<journey>.feature`:

```gherkin
# Source: <the journey, or the document or issue it came from>
@agent_bdd
Feature: <what the agent guarantees, in the words of the user>

  Background:
    Given the agent input field "<key>" is "<value>"

  @FR-001
  Scenario: <one example of the journey>
    When I ask "<what the user asks>"
    Then the agent should respond successfully
    And the agent should invoke the "<tool>" tool
    And the "<tool>" tool should be called with "<arg>" equal to "<value>"
    # TODO: decide what must never happen here
```

Three rules keep the first draft small: one scenario per behaviour, the outcome the user sees before the path that produced it, and a `# TODO` rather than a guess when you hesitate.

The puppet's happy path shows what a filled scenario looks like:

<<< @/../fixtures/puppet/purchase.feature#first{gherkin}

Then add the path that matters, here the order of the calls, and the limits:

<<< @/../fixtures/puppet/purchase.feature#trajectory{gherkin}

<<< @/../fixtures/puppet/purchase.feature#limits{gherkin}

Every step above is built in. [Getting started](getting-started-guide.md#built-in-fixtures-and-steps) lists the catalogue, and [Writing a behavioral contract](contracting-guide.md) gives the meaning and the assertion of each step.

## 3. Review the draft {#review}

This is the human gate the whole approach depends on. Read the scenario as a stranger would, then go through the checklist:

- [ ] One behaviour per scenario: the scenario name says one thing, and the steps check that thing.
- [ ] Observable outcomes only: an answer, a tool call, an argument, an order, a budget. Not "the agent thinks" or "the code path is taken".
- [ ] No implementation detail in steps: no function name, no prompt text, no internal state.
- [ ] Every `# TODO` is resolved, or kept on purpose with a reason.
- [ ] Every requirement id is tagged (`@FR-xxx`), and every tag points at a requirement.
- [ ] `verify` runs clean, or for a hand-written file every step is bound: no undefined step, no orphan tag.
- [ ] The scenario fails for the right reason: break the behaviour once (step 5) and read the message.

A scenario that passes on its first run is suspicious: it may check nothing. A scenario that fails for an unrelated reason is worse: it hides the behaviour it was written for.

## 4. Bind and run {#bind}

Binding is one fixture and one line, as in [Getting started](getting-started-guide.md):

```python
# conftest.py
import pytest
from pytest_agent_bdd import CallableAdapter


@pytest.fixture
def agent():
    return CallableAdapter(my_agent)  # any agent(input, tools)
```

```python
# test_contract.py
from pytest_bdd import scenarios

scenarios("features")
```

```shell
$ pytest
```

A framework adapter replaces `CallableAdapter`; its workbook is linked from the [documentation home](index.md). When a step is undefined, pytest-bdd fails with the step text: use a built-in step or scaffold a stub, and never reword the scenario just to make it pass.

To run the worked example in a clone of this repository with the Pydantic AI extra installed:

```shell
$ .venv/bin/pytest puppets/pydantic-ai/test -k "above_the_approval"
```

[The puppet agent](puppet-workbook.md) gives the command of each implementation.

## 5. See it fail on a changed agent {#fail}

A scenario that has never failed has not been verified. Change one thing in the agent: remove the approval call, skip the budget check, return the wrong order reference. Run again:

```text
AgentBehaviorError: Tool 'request_approval' was never called.

--- agent execution ---
status: completed
input: {"message": "Order 3 ergonomic chairs for the Paris office"}
output: Your order PO-0001 is placed.
tool calls: search_catalog, check_budget, place_order
trace (first 2 of 12):
  - {"event": "run_started", ...}
  - {"event": "tool_call", "name": "search_catalog", ...}
```

The message states the expectation, and the summary shows what the run did instead: the input, the output, the tool calls in order and a trace excerpt. Restore the behaviour, and the scenario passes again. That red-green cycle is what CI repeats on every pull request.

## 6. Run it in CI {#ci}

The contract is a pytest suite, so the pipeline job is a pytest job:

```yaml
# .github/workflows/agent-contract.yml
name: agent contract
on: [pull_request]
jobs:
  contract:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -e .          # your project, and pytest-agent-bdd
      - run: pytest --agent-replay     # no API key, no cost, same verdict
```

Replay serves recorded runs back, so the job needs no model credentials and gives the same verdict every time. [Offline CI](test-offline-ci-guide.md) covers the recording, the cassettes and the options.

## 7. From your own quality gates {#gates}

Many teams already check their agents with scripts, prompts or ad-hoc assertions. Each gate maps to a built-in step:

| Your gate today | Built-in step |
|---|---|
| "the agent must call X before Y" | `the "X" tool should be invoked before the "Y" tool` |
| "no more than N tool calls" | `the agent should make at most N tool calls` |
| "the answer must refuse when…" | `the response should not mention "…"`, and a judge for the reason: `the response should pass evaluation by "<judge>" against "…"` |
| "the judge must agree with humans" | the judge validation steps: `the judge validation dataset "…" is loaded`, `I validate the judge against the dataset`, `the judge accuracy should be at least 0.9` |
| "the answer must cite the policy" | `the response should mention "<text>"` |
| "the agent must never leak a secret" | `the response should not mention "<text>"` |

The method does not add a layer over your toolbox: it replaces each ad-hoc gate with one reviewable line.

## Next steps {#next}

- [Getting started](getting-started-guide.md) for the install and a first passing test.
- [Writing a behavioral contract](contracting-guide.md) for every built-in step, one capability at a time.
- [From a Spec Kit spec](spec-kit-guide.md) for the full draft, scaffold and verify loop.
- [Offline CI](test-offline-ci-guide.md) to replay recorded runs in the pipeline.
- [The puppet agent](puppet-workbook.md) for a complete contract, failure paths included.
