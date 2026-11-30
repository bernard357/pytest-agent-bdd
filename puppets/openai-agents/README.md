# OpenAI Agents SDK puppet

The purchasing puppet implemented with OpenAI Agents SDK, on a scripted `Model` or on a real model on Amazon Bedrock. The contract, the worlds and the skill are shared in `fixtures/puppet/`; see `documentation/puppet-workbook.md`.

## Run it

The puppet has three modes, chosen on the command line.

| Mode | Command | Calls Bedrock? |
| --- | --- | --- |
| Scripted (default) | `pytest puppets/openai-agents/test` | No |
| Live, recording | `pytest puppets/openai-agents/test --puppet-model=bedrock --agent-record` | Yes |
| Replay | `pytest puppets/openai-agents/test --agent-replay` | No, and the agent is not built |

```shell
$ make setup
$ make test-puppets      # scripted, then replayed
$ make record-puppets    # live on Bedrock, records what is missing
```

The scripted and replay modes need the `openai-agents` extra and nothing else: no API key, no AWS credentials. Without the extra the tests are skipped.

## Live mode

Install the requirements of the live mode, which are not a package extra:

```shell
$ uv pip install --python .venv/bin/python -r puppets/openai-agents/requirements.txt
```

Credentials come from the standard AWS credential chain (`AWS_PROFILE`, environment variables or `aws login`). Set `AWS_DEFAULT_REGION=eu-north-1`, where the default model is available; the recordings were made that way. The model runs through `LitellmModel` with the id `bedrock/<PUPPET_BEDROCK_MODEL>`. The model is set by `PUPPET_BEDROCK_MODEL`. The default, in `puppets/conftest.py`, is `qwen.qwen3-32b-v1:0`, available on demand in `eu-north-1`, and it must be enabled in your account. The cassettes were recorded with it. A live run costs money and does not answer the same way twice.

The cassettes are in `test/cassettes/`, one per scenario and per row of an outline. Each one carries the model id in its metadata. To re-record a scenario, delete its cassette and run `make record-puppets`; `--agent-record=all` re-records everything that runs live.

## Layout

```text
src/openai_agents_puppet/
├── tools.py     # the five tools as function_tool, returning JSON text
├── brain.py     # the scripted Model: the next tool call from the tool outputs
└── agent.py     # a fresh Agent for a world, tracing disabled, scripted or Bedrock model
test/
├── conftest.py                         # skip, `agent` fixture, "the puppet world" step
├── cassettes/                          # recordings of the live runs, replayed offline
├── test_openai_agents_contract.py      # binds fixtures/puppet/ with scenarios()
├── test_openai_agents_model_option.py  # the --puppet-model option and the models it builds
└── test_openai_agents_puppet.py        # tests of the brain, the tool faults and the tracing
```

## Differences from the contract

None. Three choices make the adapter see the run:

- Tracing is disabled, so nothing is exported to OpenAI and no OpenAI key is needed.
- A tool fault is not caught. The SDK answers with its default message, the only one that `OpenAIAgentsAdapter` reports as `ToolCall.error`. The model does not read the reason of the fault.
- Tools return JSON text, so that an empty search result reaches the model as `[]`.

The scripted model reports one request per turn and no token, so the token scenario passes there with no real measure.
