"""Build the Spec Kit extension package from the Gherkin skills.

The skills in `skills/` are the single source of truth (#36): this script renders
`extension/commands/` and `extension/references/` from them. The command bodies are
the skill bodies, stripped of their skill frontmatter, given command frontmatter, a
provenance header and a Spec Kit command preamble; text that points at this
repository's internals is rewritten so the package stays self-contained.

Run from anywhere: `.venv/bin/python scripts/build_extension.py`.
Freshness is enforced by `tests/test_extension_fresh.py`.
"""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


# (skill folder, command description, command file, extra rewrites, preamble)
@dataclass
class CommandSpec:
    skill: str
    description: str
    out: str
    preamble: str
    rewrites: list[tuple[str, str]] = field(default_factory=list)


COMMANDS: list[CommandSpec] = [
    CommandSpec(
        skill="gherkin-from-spec-kit",
        description="Draft one feature file per user story from a spec.md, tagged @FR-xxx",
        out="commands/draft.md",
        preamble=(
            "## User Input\n"
            "\n"
            "```text\n"
            "$ARGUMENTS\n"
            "```\n"
            "\n"
            "$ARGUMENTS is the `spec.md` file or the feature directory to draft from. When\n"
            "empty, resolve the active feature directory from `.specify/feature.json`.\n"
            "The mapping reference of this skill lives at `references/spec-kit-template.md`."
        ),
        rewrites=[
            (
                "Suggest `gherkin-scaffold-steps` next.",
                "Suggest the `speckit.gherkin.scaffold` command next.",
            ),
        ],
    ),
    CommandSpec(
        skill="gherkin-scaffold-steps",
        description="Report unbound Gherkin steps, scaffold failing stubs, register @FR tags",
        out="commands/scaffold.md",
        preamble=(
            "## User Input\n"
            "\n"
            "```text\n"
            "$ARGUMENTS\n"
            "```\n"
            "\n"
            "$ARGUMENTS lists the feature files to bind. When empty, take the files drafted\n"
            "most recently by the `speckit.gherkin.draft` command."
        ),
        rewrites=[
            (
                "`gherkin-from-spec-kit`).",
                "`speckit.gherkin.draft` command).",
            ),
            (
                'calls `config.addinivalue_line("markers", ...)` — see '
                "`fixtures/spec-kit/crm/demo/`\n     for the pattern, which keeps generated "
                "marker lines out of the project config.",
                'calls `config.addinivalue_line("markers", ...)` — a pattern\n     that '
                "keeps generated marker lines out of the project config.",
            ),
        ],
    ),
    CommandSpec(
        skill="gherkin-verify-coverage",
        description="Report FR-xxx requirements no scenario tags, and tags with no requirement",
        out="commands/verify.md",
        preamble=(
            "## User Input\n"
            "\n"
            "```text\n"
            "$ARGUMENTS\n"
            "```\n"
            "\n"
            "$ARGUMENTS is the `spec.md` file or the feature directory, then optionally the\n"
            "feature files or folder to check. When empty, resolve the active feature directory\n"
            "from `.specify/feature.json` and check `features/`."
        ),
    ),
]

REFERENCE_SOURCE = Path("skills/gherkin-from-spec-kit/references/spec-kit-template.md")
REFERENCE_TARGET = Path("references/spec-kit-template.md")

NEVER_SHIPS = ("fixtures/", "skills/gherkin-")


def extension_version() -> str:
    manifest = (REPO_ROOT / "extension" / "extension.yml").read_text(encoding="utf-8")
    match = re.search(r'^\s*version:\s*"?([\w.\-+]+)"?\s*$', manifest, re.MULTILINE)
    if match is None:
        raise SystemExit("extension/extension.yml carries no version to stamp")
    return match.group(1)


def strip_frontmatter(text: str) -> str:
    if not text.startswith("---"):
        raise SystemExit(f"{text[:30]!r}: skill file without frontmatter")
    _, _, body = text.partition("\n---")
    return body.lstrip("\n")


def build_command(spec: CommandSpec, version: str) -> str:
    source = REPO_ROOT / "skills" / spec.skill / "SKILL.md"
    body = strip_frontmatter(source.read_text(encoding="utf-8"))
    for old, new in spec.rewrites:
        if old not in body:
            raise SystemExit(f"rewrite missed in {spec.skill}: {old[:60]!r}")
        body = body.replace(old, new)
    for leak in NEVER_SHIPS:
        if leak in spec.preamble or leak in body:
            raise SystemExit(f"{spec.out} still references {leak!r}")
    provenance = (
        f"<!-- Generated from skills/{spec.skill}/SKILL.md by the pytest-agent-bdd"
        f" extension build (v{version}). Do not edit: regenerate. -->"
    )
    return (
        "---\n"
        f'description: "{spec.description}"\n'
        "---\n\n"
        f"{provenance}\n\n"
        f"{spec.preamble}\n\n"
        f"{body.rstrip()}\n"
    )


def build(dest: Path) -> None:
    version = extension_version()
    for spec in COMMANDS:
        text = build_command(spec, version)
        target = dest / spec.out
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    reference = dest / REFERENCE_TARGET
    reference.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(REPO_ROOT / REFERENCE_SOURCE, reference)


def main() -> None:
    build(REPO_ROOT / "extension")
    print(f"extension/commands/ and extension/references/ rebuilt (v{extension_version()})")


if __name__ == "__main__":
    main()
