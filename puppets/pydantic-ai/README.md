# Pydantic AI puppet

The purchasing puppet implemented with Pydantic AI, on a scripted `FunctionModel` or on a real model on Amazon Bedrock. The contract, the worlds and the skill are shared in `fixtures/puppet/`; see `documentation/puppet-workbook.md`.

## Run it

The puppet has three modes, chosen on the command line.

| Mode | Command | Calls Bedrock? |
| --- | --- | --- |
| Scripted (default) | `pytest puppets/pydantic-ai/test` | No |
| Live, recording | `pytest puppets/pydantic-ai/test --puppet-model=bedrock --agent-record` | Yes |
| Replay | `pytest puppets/pydantic-ai/test --agent-replay` | No, and the agent is not built |

```shell
$ make setup
$ make test-puppets      # scripted, then replayed
$ make record-puppets    # live on Bedrock, records what is missing
```

The scripted and replay modes need the `pydantic-ai` extra and nothing else: no API key, no AWS credentials. Without the extra the tests are skipped.

## Live mode

Install the requirements of the live mode, which are not a package extra:

```shell
$ uv pip install --python .venv/bin/python -r puppets/pydantic-ai/requirements.txt
```

Credentials come from the standard AWS credential chain (`AWS_PROFILE`, environment variables or `aws login`), and the region from `AWS_DEFAULT_REGION` or the region of the profile. The model is set by `PUPPET_BEDROCK_MODEL`. The default, in `puppets/conftest.py`, is `qwen.qwen3-32b-v1:0`, available on demand in `eu-north-1`, and it must be enabled in your account. The cassettes were recorded with it. A live run costs money and does not answer the same way twice.

The cassettes are in `test/cassettes/`, one per scenario and per row of an outline. Each one carries the model id in its metadata. To re-record a scenario, delete its cassette and run `make record-puppets`; `--agent-record=all` re-records everything that runs live.

## Layout

```text
src/pydantic_ai_puppet/
├── world.py     # load a world file
├── tools.py     # the five tools, reading the world
├── brain.py     # the scripted model: the next tool call from the last tool result
└── agent.py     # a fresh Agent for a world, on the scripted or the Bedrock model
test/
├── conftest.py                      # skip, `agent` fixture, "the puppet world" step
├── cassettes/                       # recordings of the live runs, replayed offline
├── test_pydantic_ai_contract.py     # binds fixtures/puppet/ with scenarios()
├── test_pydantic_ai_model_option.py # the --puppet-model option and the models it builds
└── test_pydantic_ai_puppet.py       # tests of the world loader and the brain
```

## Differences from the contract

None. Note that the brain reads a retried tool call as a `ToolReturnPart` whose `outcome` is `retried`, which is how Pydantic AI 2 reports it.
