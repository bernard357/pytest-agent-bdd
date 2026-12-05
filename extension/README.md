# Spec Kit extension: Gherkin from Spec Kit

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

The extension has no version of its own: one CalVer version, from the git tag, names the
PyPI package, the release archive and the community catalog entry (#46). The committed
`extension.yml` carries the placeholder `0.dev0`, below every release, which is what a
`--dev` install reports; the archive gets the version of `hatch version`. Since
`specify extension update` is version-driven, every release reaches installed copies,
even one that leaves the skills unchanged.

## Package

`make package-extension` zips this folder into `dist/gherkin-<calver>.zip`, the archive a
release ships for `specify extension add gherkin --from <url>` (#46). The manifest sits at
the root of the archive, stamped with the version of `make version`, `.extensionignore` keeps this README and caches out, and the
repository `LICENSE` is added, as the community catalog requires. Entries carry a fixed
date and no compression, so the same commit always gives the same sha256.
`tests/test_extension_package.py` checks the layout and installs the ZIP with the real
`specify` CLI over localhost HTTP, expecting the same commands as a `--dev` install.

## Manifest facts verified against the current toolkit

Checked Dec-02 against the `github/spec-kit` extension development guide and the local
`specify` CLI 1.4.6:

- `schema_version: "1.0"` is the current manifest schema.
- Extension id must match `^[a-z0-9-]+$`; `gherkin` is valid. Version format: PEP 440,
  SemVer recommended but not enforced; the CalVer of the package is used (`261210`,
  `261210.143000`), and it sorts above the former `1.1.0`.
- Command names must match `^speckit\.[a-z0-9-]+\.[a-z0-9-]+$` — `speckit.gherkin.draft`,
  `speckit.gherkin.scaffold` and `speckit.gherkin.verify` comply. Command `file` paths are extension-root-relative.
- `requires.commands` lists the core commands whose artefacts this extension consumes:
  `speckit.specify` (produces `spec.md`) and `speckit.plan` (the hook anchor).
- Per-command `resources` enables **copy mode**: listed files are copied into the generated
  skill preserving extension-relative paths, and **no paths are rewritten** — so the draft
  command body must reference `references/spec-kit-template.md` exactly as installed.
- Hook points include `after_plan`; hook objects take `command`, `optional`, `prompt`.
  The draft hook is optional (a human gate is the point).
- `.extensionignore` uses gitignore-style patterns; the file itself is always excluded.
- Distribution: `specify extension add --dev <dir>` for development, ZIP archives via
  `--from <url>` for release installs. The default catalog lists only `spec-kit-core`
  extensions; the community catalog takes submissions but is discovery-only, so a listing
  there makes `specify extension search` find the extension while installing still takes
  `--from <url>` (#46). A plain `http://` URL is accepted for localhost only, `file://`
  is refused.
- Rendering is per integration: Copilot gets skills at `.github/skills/speckit-gherkin-*/`,
  opencode gets commands at `.opencode/commands/`; one package covers every integration.

## How this compares with spec-kit-bdd

[spec-kit-bdd](https://github.com/RSginer/spec-kit-bdd) is another Spec Kit extension for
Gherkin, with the commands `speckit.bdd.scenarios`, `speckit.bdd.scaffold` and
`speckit.bdd.verify`. Pick it for a general application: it targets any stack (REST,
GraphQL, CLI, library, UI) and scaffolds steps in Python, JavaScript, Ruby, Java or C#.
Pick this one to test an AI agent with pytest:

- Steps bind to the built-in steps of pytest-agent-bdd: tool calls, ordering, budgets,
  pass rates, judge verdicts.
- The draft never invents behaviour: one scenario per acceptance item, and an area marked
  `[NEEDS CLARIFICATION]` stays a `# TODO`. spec-kit-bdd adds edge, error and data-driven
  scenarios of its own.
- Coverage is exact: scenarios carry the spec's own `@FR-xxx` ids, and `verify` runs a set
  difference instead of matching requirements to scenarios by meaning.

Both can be installed side by side, since their commands do not collide, but both write to
`features/`: use one of them per spec.

## Install routes

From this repository, with a Spec Kit project as the target:

```shell
# development, from the repository root of pytest-agent-bdd
$ specify extension add --dev ./extension

# release, once a GitHub release carries the ZIP built by make package-extension
$ specify extension add gherkin --from <release-zip-url>
```
