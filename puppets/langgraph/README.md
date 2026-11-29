# LangGraph puppet

The purchasing puppet implemented with LangGraph: a hand-written `StateGraph` with an agent node and a `ToolNode`, on a scripted chat model or on `ChatBedrockConverse`. The contract, the worlds and the skill are shared in `fixtures/puppet/`; see `documentation/puppet-workbook.md`.

## Run it

```shell
$ make setup
$ .venv/bin/pytest puppets/langgraph/test
```

The scripted mode needs the `langgraph` extra and nothing else: no API key, no AWS credentials. Without the extra the tests are skipped.

The puppet has the same three modes as the Pydantic AI puppet.

| Mode | Command | Calls Bedrock? |
| --- | --- | --- |
| Scripted (default) | `pytest puppets/langgraph/test` | No |
| Live, recording | `pytest puppets/langgraph/test --puppet-model=bedrock --agent-record` | Yes |
| Replay | `pytest puppets/langgraph/test --agent-replay` | No, and the graph is not built |

The live mode needs the requirements of the puppet, which are not a package extra, and the same credentials, region and `PUPPET_BEDROCK_MODEL` as the Pydantic AI puppet (default `qwen.qwen3-32b-v1:0`, on demand in `eu-north-1`, so run it with `AWS_DEFAULT_REGION=eu-north-1`).

```shell
$ uv pip install --python .venv/bin/python -r puppets/langgraph/requirements.txt
```

The cassettes are in `test/cassettes/`. They carry the model id in their metadata and are replayed with no credentials.

## What is shared with the Pydantic AI puppet

The world loader, the tool logic and the decisions of the scripted model live in `puppets/common/` (`puppet_world.py`, `puppet_tools.py`, `puppet_brain.py`). This puppet only wraps the tools as LangChain tools and turns LangChain messages into the arguments of `decide`. A failing tool raises `ToolFault`, which the `ToolNode` turns into an error message that the model reads.

## Layout

```text
src/langgraph_puppet/
├── brain.py     # the scripted chat model: the next tool call from the last tool message
└── agent.py     # a fresh compiled graph for a world, on the scripted or the Bedrock model; tools return JSON text
test/
├── cassettes/                   # recordings of the live runs, replayed offline
├── conftest.py                  # skip, `agent` fixture, "the puppet world" step, known gaps
├── test_langgraph_contract.py   # binds fixtures/puppet/ with scenarios()
└── test_langgraph_puppet.py     # tests of the scripted model and of the graph
```

## Differences from the contract

- `test_the_run_stays_within_its_token_budget` is an expected failure: `LangGraphAdapter` does not report token usage. The mark is strict, so the test turns red once the adapter reports it, and the mark is then removed from `test/conftest.py`.
- The steps of the package send `{"message": text}`, which `LangGraphAdapter` passes to the graph as it is. `test/conftest.py` turns it into `{"messages": [...]}`.
