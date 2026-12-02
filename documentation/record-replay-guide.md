---
sidebar_label: Recording and replaying runs
---
# Recording and replaying agent runs and judge verdicts

Scenarios against a real LLM-backed agent cost money, need an API key and give different answers from one run to the next. Record them once, then replay them in continuous integration: the same Gherkin scenarios run offline, for free, with the same result every time.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. The adapter runs your agent and returns an `AgentExecution`. A judge scores answers. Recording saves those results to files, and replay reads them back. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

Recording happens at two boundaries. Each `AgentExecution` returned by the adapter is saved to a cassette file. Each verdict of a judge called through the built-in steps is saved in the same cassette, next to the answer it judged. In replay mode the sessions return what was saved and never call the agent or the judge.

The two modes fit together in a loop:

```mermaid
flowchart LR
    A[pytest --agent-record] --> B[Agent and judge run live]
    B --> C[Cassette files saved]
    C --> D[Commit the cassettes]
    D --> E[pytest --agent-replay in CI]
    E --> F[Same result, offline, no cost]
    F -.->|agent, model or judge changed| A
```

## Options

No option

- The agent: live
- The judges: live
- Saved: nothing

`--agent-record`

- The agent: replayed when recorded, live otherwise
- The judges: replayed when recorded, live otherwise
- Saved: what ran live

`--agent-record=all`

- The agent: live
- The judges: live
- Saved: everything, rewritten

`--agent-replay`

- The agent: replayed, never called
- The judges: replayed, never called
- Saved: nothing

`--agent-replay-runs`

- The agent: replayed, never called
- The judges: live
- Saved: nothing

`--agent-replay-runs --agent-record`

- The agent: replayed, never called
- The judges: replayed when recorded, live otherwise
- Saved: the missing verdicts

`--agent-replay-runs --agent-record=all`

- The agent: replayed, never called
- The judges: live
- Saved: the verdicts, rewritten

`--agent-replay --agent-record`

- Result: usage error: nothing runs live

`--agent-record` alone means `--agent-record=new`. The value `none` does not exist: leave the option out. Recording applies to whatever runs live, so there is nothing to record under `--agent-replay`, and pytest stops with a usage error.

A recorded verdict belongs to the answer it judged, so the agent cannot run live while its judge is replayed. Replay the runs, as `--agent-replay-runs` does, to try a new judge on recorded answers.

Use `--agent-record` after you add a scenario, a row, a repeated run or a judge step: it fills the gaps and leaves every other recording as it was. Use `--agent-record=all` when the agent, the model or the judge changed and you want fresh recordings, knowing that every file is rewritten and that a scenario that passed can fail.

The ini option `agent_cassette_dir` sets the cassette folder. The default is `cassettes`. A relative path is resolved from the folder of the test file, so each example or test package keeps its own cassettes.

## Cassette layout

One JSON file per test:

```text
cassettes/<feature>/<scenario>.json
cassettes/<feature>/<scenario>-<parameters>.json
```

The feature and scenario names are the Gherkin names, in lowercase with dashes. The rows of a `Scenario Outline`, and the cases of a parametrized plain test, are separate tests, so each has its own file: the name ends with the slug of the pytest parameter id, for example `a-business-rule-stops-the-order-out-of-stock-out-of-stock.json`. A test without parameters keeps the name without a suffix. Two parameter ids that differ only by punctuation give the same file name, so keep the ids distinct.

The file holds a `metadata` block, an ordered list of `executions`, each keyed by a hash of its input, and an ordered list of `judgments`. When a scenario runs the same input several times (the `n times` steps), or calls a judge several times with the same input, the runs and the verdicts are replayed in the order they were recorded.

## Record, then replay

```shell
$ pytest --agent-record
$ pytest --agent-replay
```

Commit the cassettes with the tests. A cassette is a plain JSON file, so a change to the agent shows up in the diff of the next `--agent-record=all`.

## What is stored

The input, output, tool calls, trace, states, status and metadata of each execution. All of them must be JSON values, with one exception: objects in the two state fields that have a `model_dump()` method (pydantic models, LangChain messages) are stored as that dump, and come back as plain dicts on replay. When any other field holds a value that is not JSON, recording fails with a message naming the field, because a cassette that replays other types would make assertions pass or fail for the wrong reason.

An agent error cannot be serialized as an exception. The cassette stores its type name and message, and replay raises a `ReplayedAgentError` carrying both. `status` and the diagnostic summary are the same as in the live run.

## Recorded verdicts

Every call to a judge made through the built-in steps is recorded: `the response should pass evaluation by`, the pass-rate steps that name a judge, and the judge validation and robustness steps. A verdict is keyed by the judge name and by its `input`, `actual`, `expected` and `context`. Under `--agent-replay`, the `judges` fixture is not even built, so an LLM judge needs no credentials in CI. The version of a judge is not known when its verdicts are replayed, and a validation report then says `unversioned`.

A domain step that calls a judge goes through the same path with the `recorded_judge` fixture:

```python
@then("the answer is polite")
def then_polite(agent_execution, recorded_judge):
    judge = recorded_judge("politeness")
    ...
```

`recorded_judge(name)` returns an object with the `evaluate` method of any judge. Calls that a judge or an agent makes outside the built-in steps and this helper are not recorded.

## Metadata

A cassette starts with a `metadata` block: the recording date as `recorded_at`, and whatever the `recording_metadata` fixture returns. The fixture is an empty dict by default. Override it in `conftest.py` to say which models produced the recording:

```python
@pytest.fixture
def recording_metadata():
    return {"agent_model": "eu.anthropic.claude-sonnet-4", "judge_model": "amazon.nova-pro"}
```

The block is written when a recording is saved, and it is quoted in the failure message of a replay, so a stale recording is visible. The plugin does not compare it with the current configuration.

The format is version 2. A version 1 cassette, which has no `judgments` and no `metadata`, is still replayed; its scenarios need `--agent-record` before a judge can be replayed.

## Missing and stale cassettes

In replay mode, a missing cassette or an input with no recording fails the scenario. The same holds for a verdict that is not recorded. The message names the cassette file, says how it was recorded and gives the command that records it. The agent and the judge are never called silently. After you change a scenario input, record again with `--agent-record`, or with `--agent-record=all` to refresh every recording.

## Next steps
- Pull requests: run `pytest --agent-replay`. No API key, no cost, no flakiness.
- On demand or on a schedule: run `pytest --agent-record=all` with the API key in a separate job, and open a pull request with the changed cassettes.
- To try another judge on recorded answers: run `pytest --agent-replay-runs --agent-record=all` with the key of the judge.
