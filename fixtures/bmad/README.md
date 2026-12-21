# BMAD fixtures

Recorded output of one BMAD Method planning run on the puppet purchasing assistant
(`fixtures/puppet/`), kept so the assessment in `documentation/steering-methodologies-guide.md`
can be replayed and checked.

## Origin

- Framework: BMAD-METHOD, <https://github.com/bmad-code-org/BMAD-METHOD>
- Source read: commit `466d3822ba28eeff215d08a52500b2aa4df06cf3` (2026-12-12, `main`)
- Runtime used: `bmad-method` 7.2.1 installed with `npx bmad-method install -m method -t opencode -y`,
  then `bmad setup`, in a scratch project under `tmp/bmad-run/` (not committed)
- Run: initiative `initiative-puppet-purchasing` written from the puppet's features, skill and
  worlds; two epics sliced; epic `epic-fulfil-a-request` refined into six EARS requirements
  (`E01-REQ-01` to `E01-REQ-06`) and two refined stories. `tickets.py trace` reports
  `clean: true` on the epic and `spec_lint.py` reports no findings.
- Kept here: the first refined story, verbatim from the run. Its paths refer to the scratch
  `_bmad-output/` layout and do not resolve in this repository.

## Licence

BMAD-METHOD is MIT, copyright (c) 2025 BMad Code, LLC, with a trademark notice on BMad, BMAD and
BMad Method. The licence text is in `LICENSE-BMAD-METHOD`; the story is framework output, kept for
attribution and review.

## Evidence for each grid answer

Paths are BMAD-METHOD paths at the commit above.

| Grid question | Supporting files |
| --- | --- |
| 1. Where behaviour lives, format and ids | `docs/reference/ticket-tree.md` (Requirements, Invariants, OKRs, story files), `skills/method/bmad-agent-po/assets/story-template.md` |
| 2. Who writes the tests | `docs/build/test-completed-work.md` (build writes unit tests; QA and TEA generate from existing code; ATDD is an opt-in mode), `skills/method/bmad-qa-generate-e2e-tests/workflow.md` |
| 3. Human gate before implementation | `docs/build/build-and-verify.md` (a build stops at `built`, acceptance stays with the person), `docs/plan/plan-an-epics-stories.md` (story approval), `docs/reference/ticket-tree.md` (`refined: true` once approved) |
| 4. Agent behaviour or application only | `docs/reference/ticket-tree.md` (the EARS examples describe a kiosk service), `skills/method/bmad-qa-generate-e2e-tests/workflow.md` Phase 3 (tests exercise the app as a user or API client) |
| 5. Traceability and CI gate | `docs/reference/ticket-tree.md` (`tickets.py trace`), `docs/build/test-completed-work.md` (TEA trace), `docs/build/build-and-verify.md` (local commits, no push without permission) |
| 6. Drafting hook and extension mechanism | `docs/customize/add-modules.md`, `docs/toolsmith/modules.md`, `docs/build/test-completed-work.md` (TEA as a test module), `docs/customize/customize-bmad.md` |

## Feature files

- `hand-drafted.feature`: written by a person from the refined story, one scenario per
  requirement group, with `@E01-REQ-xx` and `@INV-x` tags.
- `generated.feature`: the ten scenarios proposed by following the
  `bmad-qa-generate-e2e-tests` workflow against the puppet's code and the BMAD tree, written in
  the same step vocabulary. It was not produced by an installed QA skill session.

### Steps used by the hand-drafted contract

| Step | Origin |
| --- | --- |
| `Given the puppet world "<name>"` | puppet-domain, `puppets/<framework>/test/conftest.py` |
| `When I ask "<text>"` | built-in, `src/pytest_agent_bdd/steps.py` |
| `Then the "<a>" tool should be invoked before the "<b>" tool` | built-in |
| `Then the "<tool>" tool should be called with "<arg>" equal to "<value>"` | built-in |
| `Then the agent should respond successfully` | built-in |
| `Then the response should mention "<text>"` | built-in |
| `Then the agent should make at most <n> tool calls` | built-in |
| `Then the "<tool>" tool should be called at most <n> times` | built-in |
| `Then no tool call should report an error` | built-in |

Missing steps: none.

### Execution

Both feature files were copied temporarily into `fixtures/puppet/` and run against the LangGraph
puppet, with the trace tags declared as strict markers on the command line:

```shell
$ .venv/bin/pytest puppets/langgraph/test/test_langgraph_contract.py \
    -o "markers=<wip, slow, judge, repeated, and the trace tags>"
33 passed, 1 xfailed
```

The 14 new scenarios pass; the expected failure is the token-budget scenario of
`purchase.feature`, which the LangGraph adapter cannot report yet. The copied files were removed
afterwards: the trace tags are not declared in `pyproject.toml`, so the fixtures are not
collected by the suite.
