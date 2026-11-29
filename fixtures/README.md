# Fixtures

Test data of the repository: recorded streams, Gherkin features and other files that tests read, but that are not code.

| Folder | Content |
| --- | --- |
| `pi/` | Four recorded Pi event streams (`plain`, `tool_call`, `tool_error`, `model_error`), replayed by `tests/pi_fake.py` |
| `features/` | Static features that pytester tests copy into a temporary project with `pytester.copy_example` |
| `judges/` | Human-labelled datasets and validation features of judges, one folder per judge, bound by `tests/test_judges.py`; validating a judge never runs an agent |
| `puppet/` | Behavioral contract of the puppet agents, bound by every `puppets/<framework>/test/` |

## What goes here

- Data that is recorded, replayed, shared by several tests or longer than a few lines lives in `fixtures/<topic>/`.
- Data that is templated or of a few lines stays inline, next to its assertion.
- Example data (`features/`, `cassettes/`, `datasets/`) stays in its example folder, because each example is self-contained and copied by users.
- Test doubles shared by tests and examples are code, not data, and stay in `tests/`.

The `pytester_example_dir` option in `pyproject.toml` points at this folder, so `pytester.copy_example("features/budget.feature")` finds its file here. Nothing in this folder is packaged in the wheel.
