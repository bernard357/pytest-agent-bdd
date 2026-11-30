# Pi puppet

The purchasing puppet run by [Pi](https://github.com/earendil-works/pi), a command-line agent, on a scripted model or on a real model on Amazon Bedrock. The contract, the worlds and the skill are shared in `fixtures/puppet/`; see `documentation/puppet-workbook.md`.

Pi is not a Python framework. The five tools are declared by a Pi extension, `extension/puppet-tools.ts`, which runs `python -m pi_puppet.tools <tool> <arguments>` for every call, so the business rules stay in `puppets/common/`. `PiAdapter` starts `pi --mode json` once per scenario and reads its event stream.

## Prerequisites

- Pi 1.7.0, installed with `npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.7.0`
- Node.js 22.19 or newer (the recordings were made with Node.js 22.23)

Without the `pi` program the scripted and live scenarios are skipped. Replayed scenarios never start Pi, so they run anywhere.

## Run it

| Mode | Command | Calls Bedrock? |
| --- | --- | --- |
| Scripted (default) | `pytest puppets/pi/test` | No |
| Live, recording | `pytest puppets/pi/test --puppet-model=bedrock --agent-record` | Yes |
| Replay | `pytest puppets/pi/test --agent-replay` | No, and Pi is not started |

The scripted mode serves `decide` of `puppets/common/puppet_brain.py` as an OpenAI-compatible endpoint on `127.0.0.1`, declared to Pi in the `models.json` of a dedicated agent folder. The real Pi runs, with the extension and its event stream, but no model is called.

The live mode uses the `amazon-bedrock` provider of Pi with the model of `PUPPET_BEDROCK_MODEL` (default `qwen.qwen3-32b-v1:0`). Credentials come from the standard AWS credential chain. The model is on demand in `eu-north-1`, so run it with `AWS_DEFAULT_REGION=eu-north-1`. A live run costs about 0.001 USD.

## Isolation

Pi has no sandbox: its tools run with the permissions of the test process. Each run of the puppet therefore:

- runs in a temporary folder, with a dedicated agent folder, so no setting, skill, extension or credential file of `~/.pi/agent` is read
- starts with `--no-builtin-tools`, so `read`, `bash`, `edit` and `write` are not offered to the model: only the five tools of the extension are
- starts with `--no-context-files` and `--no-skills`, so no `AGENTS.md` and no skill folder reach the model. The skill reaches the model through `load_skill`, as in the other puppets
- starts with `--no-approve`, `--no-session` and `--offline`, set by `PiAdapter`

## Known differences

- A tool error reaches the scripted model as a plain tool message, since OpenAI tool messages carry no error flag. The scripted server counts a `place_order` result without an order reference as a failed order. `PiAdapter` still reports the error on `ToolCall.error`, from the event stream.
- Each tool call is a new Python process, so the tools keep no state between calls. The first order of a run is always `PO-0001`, as in the other puppets.
- On Bedrock, qwen3-32b sometimes skips `check_budget` and places the order right after the search: 2 of 16 live runs on Nov-30. One of them failed the approval-denied scenario and was recorded again; the other is in the repeated scenario, which counts orders only. The contract and the shared prompt are not changed for one framework.
