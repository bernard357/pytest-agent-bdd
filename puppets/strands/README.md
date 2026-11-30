# Strands puppet

The purchasing puppet implemented with Strands Agents, on a scripted model provider or on a real model on Amazon Bedrock. The contract, the worlds and the skill are shared in `fixtures/puppet/`; see `documentation/puppet-workbook.md`.

## Run it

The puppet has three modes, chosen on the command line.

| Mode | Command | Calls Bedrock? |
| --- | --- | --- |
| Scripted (default) | `pytest puppets/strands/test` | No |
| Live, recording | `pytest puppets/strands/test --puppet-model=bedrock --agent-record` | Yes |
| Replay | `pytest puppets/strands/test --agent-replay` | No, and the agent is not built |

```shell
$ make setup
$ make test-puppets      # scripted, then replayed
$ make record-puppets    # live on Bedrock, records what is missing
```

The scripted and replay modes need the `strands` extra and nothing else: no API key, no AWS credentials. Without the extra the tests are skipped.

## Live mode

Install the requirements of the live mode, which are not a package extra:

```shell
$ uv pip install --python .venv/bin/python -r puppets/strands/requirements.txt
```

Credentials come from the standard AWS credential chain (`AWS_PROFILE`, environment variables or `aws login`), and the region from `AWS_DEFAULT_REGION` or the region of the profile. The model is set by `PUPPET_BEDROCK_MODEL`. The default, in `puppets/conftest.py`, is `qwen.qwen3-32b-v1:0`, available on demand in `eu-north-1`, and it must be enabled in your account. The cassettes were recorded with it, with `AWS_DEFAULT_REGION=eu-north-1`. A live run costs money and does not answer the same way twice.

The `BedrockModel` is built with `streaming=False`. With streaming, `qwen3-32b` once sent the input of a tool call without its opening brace, Strands logged `failed to parse tool input json` and called the tool with no arguments.

The cassettes are in `test/cassettes/`, one per scenario and per row of an outline. Each one carries the model id in its metadata. To re-record a scenario, delete its cassette and run `make record-puppets`; `--agent-record=all` re-records everything that runs live.

## Layout

```text
src/strands_puppet/
├── tools.py     # the five @tool functions on the shared logic, returning JSON text
├── brain.py     # the scripted model provider, and the BedrockModel for --puppet-model=bedrock
└── agent.py     # a fresh strands.Agent for a world
test/
├── conftest.py                    # skip, `agent` fixture, "the puppet world" step
├── cassettes/                     # recordings of the live runs, replayed offline
├── test_strands_contract.py       # binds fixtures/puppet/ with scenarios()
├── test_strands_model_option.py   # the --puppet-model option and the models it builds
└── test_strands_puppet.py         # tests of the scripted model and of the tool faults
```

## Differences from the contract

None. Three points are worth knowing:

- `ScriptedModel` has no real token count. It reports a quarter of the characters of the messages and of the answer, so that the token budget scenario has a value.
- A `ToolFault` is raised as it is. Strands reports it as a `toolResult` with the status `error`, and the brain counts the failed `place_order` results to stop after two.
- The over-budget row of the business rule scenario is not stable live: `qwen3-32b` placed the order in 2 runs of 8, as the approval-denied scenario of the Pydantic AI puppet does in about 1 run of 10. The recording holds a passing run.
