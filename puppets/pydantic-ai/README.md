# Pydantic AI puppet

The purchasing puppet implemented with Pydantic AI and a scripted `FunctionModel`. The contract, the worlds and the skill are shared in `fixtures/puppet/`; see `documentation/puppet-workbook.md`.

## Run it

```shell
$ make setup
$ .venv/bin/pytest puppets/pydantic-ai/test
```

The tests need the `pydantic-ai` extra. Without it they are skipped. They run offline: no API key and no cassette.

## Layout

```text
src/pydantic_ai_puppet/
├── world.py     # load a world file
├── tools.py     # the five tools, reading the world
├── brain.py     # the scripted model: the next tool call from the last tool result
└── agent.py     # a fresh Agent for a world
test/
├── conftest.py                      # skip, `agent` fixture, "the puppet world" step
├── test_pydantic_ai_contract.py     # binds fixtures/puppet/ with scenarios()
└── test_pydantic_ai_puppet.py       # tests of the world loader and the brain
```

## Differences from the contract

None. Note that the brain reads a retried tool call as a `ToolReturnPart` whose `outcome` is `retried`, which is how Pydantic AI 2 reports it.
