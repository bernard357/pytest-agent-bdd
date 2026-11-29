# Recording and replaying agent runs

Scenarios against a real LLM-backed agent cost money, need an API key and give different answers from one run to the next. Record the runs once, then replay them in continuous integration: the same Gherkin scenarios run offline, for free, with the same result every time.

Recording happens at the adapter boundary. Each `AgentExecution` returned by the adapter is saved to a cassette file. In replay mode the session returns the saved executions and never calls the agent.

## Options

| Option | Effect |
|---|---|
| `--agent-record=none` | Default. The agent runs live and nothing is saved. |
| `--agent-record=new` | Replay the inputs found in the cassette, run the agent live for the others and add them to the cassette. |
| `--agent-record=all` | Run the agent live and rewrite the cassette of every scenario. |
| `--agent-replay` | Never call the agent. Fail when a recording is missing. |

`--agent-replay` cannot be combined with `--agent-record=new` or `all`.

The ini option `agent_cassette_dir` sets the cassette folder. The default is `cassettes`. A relative path is resolved from the folder of the test file, so each example or test package keeps its own cassettes.

## Cassette layout

One JSON file per scenario:

```text
cassettes/<feature>/<scenario>.json
```

The feature and scenario names are the Gherkin names, in lowercase with dashes. The file holds an ordered list of executions, each keyed by a hash of its input. When a scenario runs the same input several times (the `n times` steps), the runs are replayed in the order they were recorded.

## Record, then replay

```shell
$ pytest --agent-record=new
$ pytest --agent-replay
```

Commit the cassettes with the tests. A cassette is a plain JSON file, so a change to the agent shows up in the diff of the next `--agent-record=all`.

## What is stored

The input, output, tool calls, trace, states, status and metadata of each execution. All of them must be JSON values, with one exception: objects in the two state fields that have a `model_dump()` method (pydantic models, LangChain messages) are stored as that dump, and come back as plain dicts on replay. When any other field holds a value that is not JSON, recording fails with a message naming the field, because a cassette that replays other types would make assertions pass or fail for the wrong reason.

An agent error cannot be serialized as an exception. The cassette stores its type name and message, and replay raises a `ReplayedAgentError` carrying both. `status` and the diagnostic summary are the same as in the live run.

Judges are not recorded. An LLM judge in a replayed scenario still calls its model.

## Missing and stale cassettes

In replay mode, a missing cassette or an input with no recording fails the scenario. The message names the cassette file and the command that records it. The agent is never called silently. After you change a scenario input, record again with `--agent-record=new`, or with `all` to refresh every run.

## Recommended CI setup

- Pull requests: run `pytest --agent-replay`. No API key, no cost, no flakiness.
- On demand or on a schedule: run `pytest --agent-record=all` with the API key in a separate job, and open a pull request with the changed cassettes.
