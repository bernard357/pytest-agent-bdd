# Spec Kit extension: Agent BDD

The extension package for the Gherkin extraction skills (#35). This folder is the
installable unit; it is built from the skills in `skills/`, never edited by hand.

```text
extension/
├── extension.yml                       # manifest, authored by hand
├── .extensionignore                    # keeps dev files out of the package
├── commands/draft.md                   # GENERATED from skills/gherkin-from-spec-kit/SKILL.md
├── commands/scaffold.md                # GENERATED from skills/gherkin-scaffold-steps/SKILL.md
├── commands/verify.md                  # GENERATED from skills/gherkin-verify-coverage/SKILL.md
└── references/spec-kit-template.md     # GENERATED copy of the skill's mapping reference
```

## Build and freshness

`scripts/build_extension.py` regenerates `commands/` and `references/` from the skills;
`tests/test_extension_fresh.py` fails when the committed output is stale. After editing a
`SKILL.md`, rerun the generator; there is no version to bump by hand.

The extension has no version of its own: it takes the CalVer of the package, from the git
tag (#46). PyPI and the git tags use `vYYMMDD`, while the Spec Kit catalog requires `X.Y.Z`
and a tag that embeds it, so the release of `v261210` ships the extension `26.12.10`
under the scoped tag `agent-bdd-v26.12.10` (leading zeros go: `v260105` gives `26.1.5`). A
second release of the day, `vYYMMDD.HHMMSS`, has no `X.Y.Z` of its own and ships no
extension. The committed `extension.yml` carries the placeholder `0.dev0`, below every
release, which is what a `--dev` install reports. Since `specify extension update` is
version-driven, every release reaches installed copies, even one that leaves the skills
unchanged.

## Package

`make package-extension` zips this folder into `dist/agent-bdd-<YY.MM.DD>.zip`, the archive
a release ships for `specify extension add agent-bdd --from <url>` (#46). The manifest sits
at the root of the archive, stamped with the version of `make version` spelled `YY.MM.DD`,
`.extensionignore` keeps this README and caches out, and the repository `LICENSE` is
added, as the community catalog requires. Entries carry a fixed
date and no compression, so the same commit always gives the same sha256.
`tests/test_extension_package.py` checks the layout and installs the ZIP with the real
`specify` CLI over localhost HTTP, expecting the same commands as a `--dev` install.

## Release and catalog

`.github/workflows/deploy-release.yml` runs on every `vYYMMDD` tag, next to the PyPI
release. It builds the archive, then creates the release `agent-bdd-v<YY.MM.DD>`, not marked
latest, with the archive, its `.sha256` and `agent-bdd-<YY.MM.DD>-submission.md`. It skips a
second release of the day and a scoped tag that already exists, so a published checksum
never changes.

The community catalog changes only through an issue filed in github/spec-kit with their
`extension_submission.yml` form, which a maintainer labels before their bot validates the
archive and opens the catalog pull request. The submission file is that issue, drafted in
the layout of the form: every field, both checklists ticked, the proposed catalog entry
and a `### SHA-256` section. The job summary links the form prefilled with the text
fields. To file the drafted issue instead, run the workflow manually with the tag, for
example `v261210`; it needs the repository secret `SPECKIT_SUBMISSION_TOKEN`, a token that
can open issues in github/spec-kit, since `GITHUB_TOKEN` cannot write to another
repository. Filing is the attestation of the checklists: run it once the release has been
tried on a real project. `tests/test_extension_submission.py` checks the draft against
the form recorded in `fixtures/spec-kit/reference/extension_submission.yml`.

## Manifest facts verified against the current toolkit

Checked Dec-02 against the `github/spec-kit` extension development guide and the local
`specify` CLI 1.4.6:

- `schema_version: "1.0"` is the current manifest schema.
- Extension id must match `^[a-z0-9-]+$`; `agent-bdd` is valid, chosen over `gherkin` to stand apart from `bdd` (spec-kit-bdd) in the catalog. Version format: PEP 440
  for `specify`, but `X.Y.Z` with digits only for the catalog bot of github/spec-kit, with
  a release tag that embeds it (`vX.Y.Z` or a scoped `agent-bdd-vX.Y.Z`); `26.12.10` sorts
  above the former `1.1.0`.
- Command names must match `^speckit\.[a-z0-9-]+\.[a-z0-9-]+$` — `speckit.agent-bdd.draft`,
  `speckit.agent-bdd.scaffold` and `speckit.agent-bdd.verify` comply. Command `file` paths are extension-root-relative.
- `requires.commands` lists the core commands whose artefacts this extension consumes:
  `speckit.specify` (produces `spec.md`) and `speckit.plan` (the hook anchor).
- `requires.tools` lists what the commands run, each with `name`, a PEP 440 `version`
  specifier and `required`: `python` `>=3.10` and `pytest-agent-bdd` `>=261205`, the first
  release with `pytest_agent_bdd.spec_coverage`. The catalog reviewers asked for them
  (github/spec-kit#5720); `--submission` copies them into the Required Tools field and the
  catalog entry. `specify` checks tools on `PATH` for integrations only, and
  `specify extension info` shows them from the catalog entry, not from a local install.
- Per-command `resources` enables **copy mode**: listed files are copied into the generated
  skill preserving extension-relative paths, and **no paths are rewritten** — so the draft
  command body must reference `references/spec-kit-template.md` exactly as installed.
- Hook points include `after_plan`; hook objects take `command`, `optional`, `prompt`.
  The draft hook is optional (a human gate is the point).
- `.extensionignore` uses gitignore-style patterns; the file itself is always excluded.
- Distribution: ZIP archives via `--from <url>` for release installs,
  `specify extension add --dev <dir>` for contributors. The default catalog lists only `spec-kit-core`
  extensions; the community catalog takes submissions but is discovery-only, so a listing
  there makes `specify extension search` find the extension while installing still takes
  `--from <url>` (#46). A plain `http://` URL is accepted for localhost only, `file://`
  is refused.
- Rendering is per integration: Copilot gets skills at `.github/skills/speckit-agent-bdd-*/`,
  opencode gets commands at `.opencode/commands/`; one package covers every integration.

## How this compares with spec-kit-bdd

[spec-kit-bdd](https://github.com/RSginer/spec-kit-bdd) is another Spec Kit extension for
Gherkin, with the commands `speckit.bdd.scenarios`, `speckit.bdd.scaffold` and
`speckit.bdd.verify`. Pick it for a general application: it targets any stack (REST,
GraphQL, CLI, library, UI) and scaffolds steps in Python, JavaScript, Ruby, Java or C#.
Pick this one to test an AI agent with pytest:

- Steps bind to the built-in steps of pytest-agent-bdd: tool calls, ordering, budgets,
  pass rates, judge verdicts.
- The draft stays small: only acceptance items about the agent, one file per journey. The
  others are listed as unit tests to write.
- The draft never invents behaviour: an area marked
  `[NEEDS CLARIFICATION]` stays a `# TODO`. spec-kit-bdd adds edge, error and data-driven
  scenarios of its own.
- Coverage is exact: scenarios and unit tests cite the spec's own `FR-xxx` ids, and `verify` runs a set
  difference instead of matching requirements to scenarios by meaning.

Both can be installed side by side, since their commands do not collide, but both write to
`features/`: use one of them per spec.

## Install routes

From this repository, with a Spec Kit project as the target:

```shell
# development, from the repository root of pytest-agent-bdd
$ specify extension add --dev ./extension

# release: the archive of a release, from its release agent-bdd-v<YY.MM.DD>
$ specify extension add agent-bdd --from https://github.com/bernard357/pytest-agent-bdd/releases/download/agent-bdd-v<YY.MM.DD>/agent-bdd-<YY.MM.DD>.zip
```
