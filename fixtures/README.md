# Fixtures

Test data of the repository: recorded streams, Gherkin features and other files that tests read, but that are not code.

| Folder | Content |
| --- | --- |
| `aidlc/` | AI-DLC Inception sample run on the puppet purchasing assistant: requirements, stories, a hand-drafted feature and the assessment findings; upstream commit and MIT-0 licence in its `README.md` |
| `pi/` | Four recorded Pi event streams (`plain`, `tool_call`, `tool_error`, `model_error`), replayed by `tests/pi_fake.py` |
| `features/` | Static features that pytester tests copy into a temporary project with `pytester.copy_example` |
| `judges/` | Human-labelled datasets and validation features of judges, one folder per judge, bound by the tests of `judges/<name>/test/`; validating a judge never runs an agent |
| `puppet/` | Behavioral contract of the puppet agents, bound by every `puppets/<framework>/test/` |
| `spec-kit/` | Source→spec→feature fixtures: `backlog/` for `spec-kit-from-backlog`, `crm/` for `gherkin-from-spec-kit` (expected drafts and a runnable offline demo, in `testpaths`), and verbatim copies of the upstream spec template and extension submission form |
| `tapes/` | VHS script `demo.tape` that renders `documentation/public/demo.gif`; a recording script, not a documentation page |

## What goes here

- Data that is recorded, replayed, shared by several tests or longer than a few lines lives in `fixtures/<topic>/`.
- Data that is templated or of a few lines stays inline, next to its assertion.
- Example data (`features/`, `cassettes/`, `datasets/`) stays in its example folder, because each example is self-contained and copied by users.
- Recordings made by one implementation stay with that implementation: the cassettes of a puppet live in `puppets/<framework>/test/cassettes/`, because one framework running one model produced them, no other puppet uses them, and they are deleted with their puppet.
- Test doubles shared by tests and examples are code, not data, and stay in `tests/`.

The `pytester_example_dir` option in `pyproject.toml` points at this folder, so `pytester.copy_example("features/budget.feature")` finds its file here. Nothing in this folder is packaged in the wheel.
