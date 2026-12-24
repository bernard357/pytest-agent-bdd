# Changes

## Pending

### Added
### Changed
### Fixed
### Removed

## v261224

Gherkin stays small: the skills and the Spec Kit extension draft scenarios only for the behaviour of an agent, and accept a unit test as evidence for every other requirement. New guides take a team to its first scenario and compare three spec-driven methodologies.

### Added

- `python -m pytest_agent_bdd.spec_coverage` takes `--tests <folder>` and counts the unit tests marked `@pytest.mark.requirement("<spec folder>", "FR-xxx")`; the plugin registers the mark. Without the option, the check works as before (bernard357/duckdb-vectors#172).
- `documentation/first-scenario-guide.md` goes from a critical journey to a reviewed contract that runs in CI (#50).
- `documentation/steering-methodologies-guide.md` compares how Spec Kit, BMAD and AWS AI-DLC control behavioural tests, with a sample run of BMAD and AI-DLC in `fixtures/` (#48, #49).

### Changed

- `gherkin-from-spec-kit`, and the `speckit.agent-bdd.draft` command generated from it, sort acceptance items, requirements and edge cases before drafting. They draft only those about the agent, one file per journey instead of one per user story, report the others as unit tests, and wait for a person to choose. Limits: 7 files, 5 scenarios per file (bernard357/duckdb-vectors#172).
- `gherkin-scaffold-steps` sets aside a scenario that runs no agent, and `gherkin-verify-coverage` never proposes a scenario where a unit test would do (bernard357/duckdb-vectors#172).
- Upgrade: a project that installed the Spec Kit extension installs the new version over it to get these commands (bernard357/duckdb-vectors#172).
- README, documentation and package description present the package as a behavioural gate owned by people (#51).
- Development and CI run on `uv sync` and `uv run`, with `uv.lock` committed (#52).

### Removed

- The `dev` and `docs` extras are no longer published: they are dependency groups of the repository, installed by `make setup` (#52).

### Metrics

- test coverage: 71% (605 tests)
- python: 12706 lines (125 files)
- markdown: 10366 lines (90 files)

## v261207

A follow-up for the Spec Kit catalog: the extension declares the tools its commands need, as the catalog review asked. The coverage check now survives feature files that are not valid Gherkin and bullets that define several requirements, on pytest-bdd 8.

### Changed

- The Spec Kit extension declares what its commands need under `requires.tools` in `extension/extension.yml`: `python` `>=3.10` and `pytest-agent-bdd` `>=261205`, both required. `scripts/build_extension.py --submission` renders the Required Tools field and the `requires.tools` of the proposed catalog entry from the manifest, as the review of github/spec-kit#5720 asked (#46).
- The package requires `pytest-bdd>=8`, up from 7: `pytest_agent_bdd.spec_coverage` reads feature files with `pytest_bdd.gherkin_parser`, which pytest-bdd 8 introduced (#47).

### Fixed

- `python -m pytest_agent_bdd.spec_coverage` no longer crashes on a feature file that is not valid Gherkin: the report lists it under `unreadable files` with the line and the reason, and the check exits with 1 (#47).
- `pytest_agent_bdd.spec_coverage` reads a bullet that defines several requirements at once, as `**FR-010/011**` or `**FR-004/FR-005**`, as a definition of each id, so their tags are no longer reported as orphans (#47).
- The `gherkin-from-spec-kit` skill, and the `speckit.agent-bdd.draft` command generated from it, put scenario tags on their own line above `Scenario:`, with an example: drafts that placed them below did not parse as Gherkin. The 9 drafts in `features/` are repaired and committed now that the folder is no longer ignored (#47).

### Metrics

- test coverage: 71% (599 tests)
- python: 12563 lines (125 files)
- markdown: 9152 lines (82 files)

## v261205

The Spec Kit extension becomes a release of its own: renamed `agent-bdd`, versioned with the package CalVer, zipped on every tag and drafted for the Spec Kit community catalog. It gains a requirement coverage check from `@FR` tags, and `make coverage` joins the toolbox.

### Added

- A requirement coverage check for Spec Kit specs: `pytest_agent_bdd.spec_coverage` compares the `FR-xxx` requirements a `spec.md` defines with the `@FR-xxx` tags of feature files, and reports uncovered requirements, requirements awaiting clarification and orphan tags; `python -m pytest_agent_bdd.spec_coverage <spec.md> <features>` exits with 1 on a gap. The new companion skill `skills/gherkin-verify-coverage/` runs it, the `gherkin-workflows` router routes to it, and the Spec Kit extension ships it as `speckit.agent-bdd.verify`. The extension README and `documentation/spec-kit-guide.md` explain how the extension compares with [spec-kit-bdd](https://github.com/RSginer/spec-kit-bdd). Pinned by `fixtures/spec-kit/coverage/` and `tests/test_spec_coverage.py` (#47).
- `pytest-cov` joins the `dev` extra and `make coverage` runs the suite with a coverage report of `src/pytest_agent_bdd`, so a fresh `make setup` provides the metrics the release process records under `### Metrics` in `CHANGES.md` (#44).
- `make package-extension` zips `extension/` into `dist/agent-bdd-<YY.MM.DD>.zip`, the release archive for `specify extension add agent-bdd --from <url>`: `scripts/build_extension.py --package <dir> --version <calver>` puts the manifest at the root, stamped with the version of `hatch version`, applies `.extensionignore`, adds the repository `LICENSE` and fixes dates and compression so the sha256 can be rebuilt for the Spec Kit community catalog. `tests/test_extension_package.py` checks the layout and installs the ZIP with the `specify` CLI over localhost HTTP, expecting the same commands as a `--dev` install (#46).
- `.github/workflows/deploy-release.yml` releases the Spec Kit extension on every `vYYMMDD` tag: the scoped release `agent-bdd-v<YY.MM.DD>`, not marked latest, carries the archive, its sha256 and a catalog submission drafted by `scripts/build_extension.py --submission` in the layout of the `extension_submission.yml` form of github/spec-kit, with a prefilled form linked in the job summary. A manual run with a tag files the submission with the `SPECKIT_SUBMISSION_TOKEN` secret. `tests/test_extension_submission.py` checks the draft against the form recorded in `fixtures/spec-kit/reference/` and the workflow against `deploy-pypi.yml` (#46).

### Changed

- The Spec Kit extension is renamed from `gherkin` to `agent-bdd` (Agent BDD), so it stands apart from `bdd` (spec-kit-bdd) in the community catalog and matches the PyPI package: the commands become `speckit.agent-bdd.draft`, `speckit.agent-bdd.scaffold` and `speckit.agent-bdd.verify`, the description leads with AI agents and `ai-agents` joins the tags. A project that installed `gherkin` runs `specify extension remove gherkin` before adding `agent-bdd` (#46).
- The Spec Kit extension takes the CalVer of the package instead of its own SemVer, spelled `YY.MM.DD` because the Spec Kit catalog requires `X.Y.Z`: the release `v261210` ships the extension `26.12.10`. The committed `extension/extension.yml` carries the placeholder `0.dev0`, which `make package-extension` replaces in the archived copy, and the generated command headers no longer carry a version (#46).
- Every section of the left panel of the documentation site can be folded: each group of `documentation/.vitepress/sidebar.json` sets `"collapsed": false`, so it starts open and shows its toggle, and `scripts/docs_structure_check.py` reports a group without a `collapsed` key so that `make lint` keeps new sections foldable (#45).

### Metrics

- test coverage: 70% (595 tests)
- python: 12466 lines (125 files)
- markdown: 8857 lines (82 files)

## v261204

A documentation-first release: the VitePress site is rebuilt around a hero landing page, a consistent workbook/guide taxonomy and new brand artwork. Meanwhile the purchasing puppet grows to five frameworks with OpenAI Agents, Strands and Pi, and the project positions itself downstream of GitHub Spec Kit with Gherkin extraction skills and its own Spec Kit extension.

### Added

- Brand illustrations in `documentation/public/illustrations/`, drawn in the flat-vector style of the Boring Steps blog (the same robot and house): `behavioral-acceptance-testing.svg` is the source scene — the agent robot stacking tool blocks labeled search, email and calendar in front of the house, the tester robot holding a Given / When / Then clipboard, a cassette labeled replay on the grass — and `sharp` renders it to `hero-square.png` (the centered crop, now the documentation hero image) and to `behavioral-acceptance-testing.png` (1536×1024, kept for the future blog post). The README keeps the animated demo gif.
- A source→spec importer companion skill `skills/spec-kit-from-backlog/`, registered in the `gherkin-workflows` router, that sweeps documentation pages and GitHub issues into draft `specs/NNN-<short-name>/spec.md` files plus an `import-report.md`, quoting sources, flagging unclear areas with `[NEEDS CLARIFICATION]` and leaving `plan`, `tasks` and code untouched. Its artefact contract is pinned by `fixtures/spec-kit/backlog/` and `tests/test_spec_kit_from_backlog.py`, and the full source→spec→feature loop is described in `documentation/spec-kit-guide.md`; the skill stays outside the Spec Kit extension under the existing input rule (#37).
- Spec Kit process layer adopted in this repository: `specify init --here --force --integration opencode` with events and the ignore file, the own extension installed `--dev` from `extension/`, and the constitution v1.0.0 captured from `AGENTS.md` in `.specify/memory/constitution.md`; `/speckit.*` commands run here, with `specs/` kept ephemeral while `fixtures/` stays the executable truth, and `.specify/` excluded from Ruff so CLI-vendored scripts stay untouched (#38).
- A Spec Kit extension in `extension/`, packaging the Gherkin companions of #35 as the commands `speckit.gherkin.draft` and `speckit.gherkin.scaffold`: `extension.yml` (id `gherkin`, requires `speckit_version >=1.0.0` and the core commands, an optional `after_plan` hook) and command files generated from `skills/` by `scripts/build_extension.py`, with the mapping reference shipped as a skill resource; `tests/test_extension_fresh.py` fails when the committed package drifts from the skills, and both install routes (`--dev` and a ZIP over `--from`) render identically (#36).
- Gherkin extraction skills in `skills/`, positioning the project downstream of GitHub Spec Kit: the `gherkin-workflows` router, `gherkin-from-spec-kit` drafting one feature file per user story from a `spec.md` (a `# Source:` header, `@FR-xxx` tags, `[NEEDS CLARIFICATION]` areas left as `# TODO` comments, never guessed), and `gherkin-scaffold-steps` reporting unbound steps, scaffolding failing stubs and registering the tags under `--strict-markers`. The mapping is recorded in `skills/gherkin-from-spec-kit/references/spec-kit-template.md`, pinned by `fixtures/spec-kit/crm/` and `tests/test_gherkin_from_spec_kit.py`, and guided by `documentation/spec-kit-guide.md` (#35).
- A Strands puppet in `puppets/strands/`, on the same contract as the other puppets: a custom `strands.models.Model` that follows the skill without credentials, five `@tool` functions, a fresh `strands.Agent` per run, and a `BedrockModel` (`qwen.qwen3-32b-v1:0`, without streaming) for the live mode. Its recordings in `puppets/strands/test/cassettes/` are replayed in CI, `make test-puppets` and `make record-puppets` run it, and the puppet workbook compares its verdicts with the other puppets (#32).
- A [Gherkin workbook](documentation/gherkin-workbook.md): a Gherkin 101, and a curated reference of pytest-bdd and of what pytest-agent-bdd adds, with a diagram of the scenario lifecycle (#34).
- Mermaid diagrams of the two failure kinds, the purchasing flow, record then replay, the judge validation loop and repeated runs (#34).
- An OpenAI Agents puppet in `puppets/openai-agents/`, on the same contract as the other puppets: a scripted `agents.Model` that calls `decide`, five `function_tool` functions that return JSON text, tracing disabled so that nothing is exported to OpenAI, and `LitellmModel` on Bedrock (`qwen.qwen3-32b-v1:0`) with the `puppets/openai-agents/requirements.txt` for the live mode. A tool fault takes the default error message of the SDK, which `OpenAIAgentsAdapter` reports. All the scenarios pass scripted, live and replayed, and the 20 recordings are in `puppets/openai-agents/test/cassettes/` (#31).
- A Pi puppet in `puppets/pi/`, on the same contract as the other puppets: a Pi extension declares the five tools and runs `python -m pi_puppet.tools` for each call, a local OpenAI-compatible server serves `decide` as the scripted model, and the `amazon-bedrock` provider of Pi runs `qwen.qwen3-32b-v1:0` for the live mode. Each run is isolated in a temporary folder with a dedicated agent folder, `--no-builtin-tools`, `--no-context-files` and `--no-skills`. All the scenarios pass scripted, live and replayed; a replay never starts Pi, and the CI job of Pi runs the puppet scripted and replayed (#33).

### Changed

- The documentation header serves its external links as icons: the `PyPI` and `GitHub` text entries of the VitePress nav are removed in favour of `socialLinks` for `pypi` and `github`, each `ariaLabel` shown on hover and keyboard focus as a small tooltip under the icon, and the PyPI glyph inlined at build from VitePress' bundled simple-icons (#42).
- Documentation refactor for the release of the VitePress site (#40): the pages of `guides/` and `use-cases/` move up one level with a consistent taxonomy (`*-workbook.md` for Q&A and framework introductions, `*-guide.md` for user guides, `test-*-guide.md` for use cases, `pytest-agent-bdd-design.md` for the architecture). One workbook per supported framework now covers its introduction, instrumentation and integration steps; `index.md` becomes a VitePress `layout: home` hero page (front-matter hero, feature cards, a `Get started` code-group and a `Pick your path` list), the animated demo GIF moves to `documentation/public/demo.gif` as the README's hero visual, and the published site is linked from the README. `demo.tape` moves to `fixtures/tapes/`, the sidebar moves to `.vitepress/sidebar.json`, `.vitepress/redirects.json` keeps old URLs working, `scripts/docs_structure_check.py` enforces the taxonomy through `make lint` (exempting `layout: home` landing pages), and the deployment workflow is renamed to `deploy-documentation.yml`.
- The documentation is progressive: the contracting guide shows an example before the steps, and lists each step as a vertical block (step, meaning, assertion). The built-in steps of Getting started and of the README open with a complete scenario and are grouped by purpose (#34).
- Wide tables became vertical layouts (use cases index, record and replay options, problem statement, architecture), and the puppet comparison is one table per framework.
- Every page of the guides and use cases opens with a short paragraph that recalls the core concepts and links to the Gherkin workbook and Getting started.
- The CI workflow is renamed from `CI` to `continuous-integration`, file and display name alike.

### Fixed

- The four skills under `skills/` load again. Each `description` was a plain multi-line YAML scalar whose indented continuation carried `Triggers: ` — a colon and a space, which reads as a nested mapping, so the front matter did not parse and the Gherkin and Spec Kit skills were invisible to the agent that routes on them (a loader reports `Nested mappings are not allowed in compact mappings`, PyYAML reports the offending colon). Every description is now a folded block scalar (`description: >`), text unchanged. `scripts/skills_frontmatter_check.py`, reached from `make lint` and CI, parses the front matter of every skill and fails on an unparsable block, a `name` that differs from the folder, or a missing, non-string, empty or over-long description; `pyyaml` joins the `dev` extra and `tests/test_skills_frontmatter_check.py` pins the checker, including the regression (#43).
- Restored the code blocks lost from the documentation pages. A one-off link-rewrite helper during the #40 flatten used a `re.split` on fenced blocks that dropped them, leaving sections with empty bodies (most visible on the Getting started guide on the published site). Every affected page was rebuilt from its pre-flatten content with the link flattening re-applied, and 16 pages regained their code samples. `scripts/docs_structure_check.py` now fails on an empty section or unbalanced code fences, so the same loss cannot pass `make lint` unnoticed.
- Strands tests skip again when the `strands` extra is not installed: `puppets/strands/` on `sys.path` passed for the `strands` package in a bare `pytest` run, so the modules now skip on `strands.types`, as LangGraph already did on `langgraph.graph`.

### Removed

- Removed the public roadmap (`documentation/roadmap.md`); planning moves to the private steering repository, with the README and the site pointing at `CHANGES.md` instead (bernard357/pytest-agent-bdd-steering#2).
- Removed the remaining planning docs: the contributors guide (`documentation/contributors.md`), the community-feedback issue template, and their navigation entries (bernard357/pytest-agent-bdd-steering#3).

### Metrics

- test coverage: 69% (541 tests)
- python: 11353 lines (121 files)
- markdown: 8581 lines (75 files)

## v261130

First CalVer release: five framework adapters checked by a shared contract suite, with record and replay so agent tests run offline in CI. A purchasing puppet holds Pydantic AI and LangGraph to one Gherkin contract, scripted and live on Amazon Bedrock.

### Added
- Pydantic AI adapter reports the cost of a run in `metadata["cost_usd"]`, from the prices Pydantic AI computes (release 2.23 or later); nothing is reported when any response is unpriced, so the cost step cannot pass on a partial sum (#30).
- A LangGraph puppet in `puppets/langgraph/`, on the same contract as the Pydantic AI puppet: a hand-written `StateGraph` with an agent node and a `ToolNode`, and a scripted chat model. It runs live on `ChatBedrockConverse` (`qwen.qwen3-32b-v1:0`), with its recordings in `puppets/langgraph/test/cassettes/` replayed in CI, and a table in the puppet workbook compares the verdicts of the two puppets in each mode. The system prompt moved to `puppets/common/puppet_prompt.py`. The world loader, the tool logic and the decisions of the scripted model moved to `puppets/common/` (`puppet_world.py`, `puppet_tools.py`, `puppet_brain.py`), and a tool fault is a neutral `ToolFault` that each puppet maps to its own retry. One scenario is an expected failure: `LangGraphAdapter` does not report token usage.
- A Bedrock judge for `refusal-reason`, next to the rule-based one, in `judges/refusal-reason/` (the rule-based judge moves there from `tests/`). `--judge-model=rules|bedrock` chooses it, shared through the root `conftest.py`, with `JUDGE_BEDROCK_MODEL` and `JUDGE_BEDROCK_REGION`. The judge calls the Bedrock Converse API with a tool whose schema is the judgment, and creates its client at the first call, so replays need no credentials. Its validation is recorded in `judges/refusal-reason/test/cassettes/`.
- `scripts/harvest_judge_cases.py` extracts the refusals of puppet cassettes into `fixtures/judges/refusal-reason/candidates.jsonl`, unlabelled, for a human to label.
- The step `Then the "<tool>" tool should report an error` and `assert_tool_reported_error`, to state that a tool call failed, for example when the supplier is down. It passes when at least one call to the tool reported an error.
- The Pydantic AI puppet runs on Amazon Bedrock as well as on its scripted model. `--puppet-model=scripted|bedrock` (shared by the puppets through `puppets/conftest.py`), `PUPPET_BEDROCK_MODEL`, a system prompt, the `puppets/pydantic-ai/requirements.txt` for the live mode, a token scenario in the contract, and `make test-puppets` and `make record-puppets`. The default model is `qwen.qwen3-32b-v1:0` in `eu-north-1`; the skill and the system prompt were hardened from its first live runs, and the thresholds of the token and repeated-run scenarios were set from them. The 20 recordings in `puppets/pydantic-ai/test/cassettes/` carry the model id in their metadata, and CI replays them without credentials.

- Judge verdicts are recorded in the cassette of the scenario, under `judgments`, and replayed by `--agent-replay`, so a scenario with an LLM judge runs offline without credentials. This covers the built-in judge steps, the pass-rate steps and the judge validation steps. The `recorded_judge` fixture gives domain steps the same path.
- `--agent-replay-runs` replays the agent runs and calls the judges live. With `--agent-record` it records verdicts only.
- Cassettes have a `metadata` block (`recorded_at` and the values of the new `recording_metadata` fixture), shown in replay failure messages. The format is version 2; version 1 files are still read.
- Contracting guide `documentation/contracting-guide.md`: fourteen chapters that teach the agent steps, each with an example from the puppet contract. The contract now uses `Background`, `Scenario Outline`, domain steps from `puppets/common/puppet_steps.py`, a `refusal-reason` judge validated in `fixtures/judges/`, and the `@judge` and `@repeated` tags.
- Pytest configuration aligned with the sibling projects: `wip` and `slow` markers, `--strict-markers`, a `make test-wip` target, and a CI step that fails when a `wip` mark is left in `tests/`, `examples/` or `src/`.
- Puppet agent: a purchasing assistant with a shared Gherkin contract in `fixtures/puppet/`
  (happy, approved, failure and safety scenarios, with world files and a skill), a first
  Pydantic AI implementation with a scripted model in `puppets/pydantic-ai/`, and
  `documentation/puppet-workbook.md`.

- Judge bias tests: paraphrase, verbosity and position, with optional dataset fields
  `paraphrases` and `decisive_sentence`, flip-rate thresholds and three Gherkin steps.
- Documentation site (VitePress, GitHub Pages) with getting started, adapter, judge and
  judge validation guides, an API reference generated from docstrings with griffe
  (`scripts/generate_reference.py`), and a VHS terminal
  recording (`documentation/demo.tape`) of a scenario that passes, then fails with diagnostics.
- LangGraph adapter: node-level trace from `stream(stream_mode=["updates", "values"])`,
  tool calls paired with their `ToolMessage` result and error, partial trace kept on failure;
  tested with deterministic graphs in CI. Replaces the skeleton of `v0.1.0.dev1`.
- Shared adapter contract test suite: `AdapterContract`, importable from
  `pytest_agent_bdd.contract`, for adapter authors.
- Pass-rate assertions: `When I ask "<text>" <n> times`, `When the agent is run <n> times`,
  aggregate Then steps ("at least K / P% of the runs ..."), the `agent_executions` fixture
  and the `assert_pass_rate` helper.
- Strands Agents adapter (`agent_integration = strands`, extra `strands`): final output, tool
  calls paired with their results by `toolUseId` from the conversation messages, trace, token
  usage and latency in `metadata`. Accepts an agent or an agent factory.
- Pydantic AI adapter (`agent_integration = pydantic-ai`, extra `pydantic-ai`): final output,
  tool calls paired with their results by `tool_call_id` from the run messages, trace, token
  usage in `metadata`, JSON-safe values for cassettes. Accepts an agent, or a factory returning
  an agent or an `(agent, deps)` tuple.
- Pi adapter (`agent_integration = pi`, no extra, needs the `pi` program): runs `pi --mode json`
  once per scenario and normalizes the event stream: final output, tool calls paired by
  `toolCallId`, trace including retries and compaction, token usage and cost in `metadata`.
  Takes a `PiAgent` or a factory returning one. A failed model call, an abort, a truncated
  answer, a non-zero exit, a timeout and a stream without `agent_settled` are reported through
  `status` and `error`.
- OpenAI Agents SDK adapter (`agent_integration = openai-agents`): final output, tool calls
  paired with their outputs by call id, trace from run items including handoffs, token usage in
  `metadata`, run exceptions reported through `status` and `error`.
- Budget and safety steps: limits on tool calls, calls to one tool, duration, tokens and cost,
  plus `should not mention` and `should not be called with`. `AgentSession.run()` records
  `metadata["duration_s"]`, `ToolRecorder.usage(...)` reports tokens and cost, and the
  `assert_max_*`, `assert_output_not_mentions` and `assert_tool_not_called_with` helpers.
- Record and replay of agent executions: `--agent-record=none|new|all`, `--agent-replay` and
  the ini option `agent_cassette_dir`. One JSON cassette per scenario, inputs keyed by hash and
  repeated runs replayed in order; `to_dict()` / `from_dict()` on `ToolCall` and
  `AgentExecution`, `ReplayedAgentError` for recorded failures, and a clear failure for a
  missing cassette. Customer-support and LangGraph examples ship their cassettes.
- "Use cases" section in the documentation site, between "Guides" and "Reference": ten pages
  that import their Gherkin and fixtures from `examples/` and `tests/`, each with a real failure
  message. `region` comments in `refund.feature` and in three adapter tests mark the imported parts.
- `Makefile` with the common commands (`setup`, `lint`, `format`, `test`, `build`,
  documentation, `clean`, `rebase`, `push`); `AGENTS.md` and `CONTRIBUTING.md` point to it.

### Changed
- Test data moved to a top-level `fixtures/` folder: the recorded Pi streams and the budget and recorded-support features, with a `fixtures/README.md` stating what belongs there.
- Renamed the `docs/` folder to `documentation/`, with the VitePress site, the build scripts, the workflow and every link following.

- Documentation brought in line with the code: absolute links in `README.md` (with
  `tests/test_readme_links.py` to keep them so), a single "Recording and replaying runs"
  sidebar entry, module map and decisions D17 to D19 in `documentation/architecture.md`, finished
  releases no longer marked "Scaffolded", and the layout in `AGENTS.md`.
- Version derived from `vYYMMDD` git tags with `hatch-vcs`; the changelog is now
  `CHANGES.md` with a `## Pending` section; releases are listed by number rather than by milestone.
- `--agent-record` takes an optional value: alone it means `new`, and `all` records everything that runs live again. The value `none` is dropped: leave the option out. `--agent-replay` with `--agent-record` is a usage error.
- One cassette per parametrized test: the file name ends with the slug of the pytest parameter id, so the rows of a `Scenario Outline` no longer overwrite each other. Cassettes of tests without parameters keep their name.

### Fixed

- LangGraph tests skip again when LangGraph is not installed: `puppets/langgraph/` on `sys.path` passed for the `langgraph` package, so the tests now skip on `langgraph.graph`.
- Documentation site builds again: the contracting guide imported the `refusal-reason` judge from `tests/`, where it no longer is since #28.

### Removed

- Removed the `crewai` extra, which installed CrewAI without an adapter; a test now requires
  every framework extra to have an entry in `BUILTIN_INTEGRATIONS`. `AGENTS.md` now states the
  standard-library dataclass rule that the code follows.

## v0.1.0.dev1

First release on PyPI.

- Project created from the design conversation of 26 November 2026.
- Normalized `AgentExecution` / `ToolCall` model and `AgentAdapter` protocol.
- `CallableAdapter` and `ToolRecorder` for custom Python agents.
- pytest plugin: core fixtures, `agent_integration` and `judge_datasets_dir` ini options,
  `agent_bdd` and `judge_validation` markers.
- Built-in Gherkin steps for outputs, tool calls, ordering, judges and judge validation.
- Lazy integration loading, optional-dependency detection, entry-point discovery;
  LangGraph adapter skeleton.
- Judge protocol, registry and contract checks.
- Judge validation: JSONL datasets, binary metrics, Cohen's kappa, per-category results,
  class-imbalance warnings, prompt-injection and repeatability tests.
- Customer-support example runnable without an API key.
