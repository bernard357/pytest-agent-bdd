"""Build the Spec Kit extension package from the Gherkin skills.

The skills in `skills/` are the single source of truth (#36): this script renders
`extension/commands/` and `extension/references/` from them. The command bodies are
the skill bodies, stripped of their skill frontmatter, given command frontmatter, a
provenance header and a Spec Kit command preamble; text that points at this
repository's internals is rewritten so the package stays self-contained.

Run from anywhere: `.venv/bin/python scripts/build_extension.py`.
Freshness is enforced by `tests/test_extension_fresh.py`.

With `--package <dir>`, the script instead zips the committed `extension/` folder into
`<dir>/gherkin-<version>.zip` for a release (#46): the manifest at the root of the
archive, `.extensionignore` applied, the repository `LICENSE` added and fixed timestamps,
so the sha256 sent to the Spec Kit community catalog can be rebuilt from the tag.
The package is checked by `tests/test_extension_package.py`.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import re
import shutil
import zipfile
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


# A fixed date and mode, and no compression, keep the archive byte-identical across builds.
ZIP_DATE = (1980, 1, 1, 0, 0, 0)
ZIP_MODE = 0o644 << 16


def ignore_patterns(source: Path) -> list[str]:
    ignore_file = source / ".extensionignore"
    if not ignore_file.is_file():
        return []
    patterns = []
    for line in ignore_file.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("!"):
            raise SystemExit(f".extensionignore: negation is not supported here: {stripped}")
        patterns.append(stripped)
    return patterns


def ignored(relative: str, patterns: list[str]) -> bool:
    """Tell if a file path, relative to the package root, matches a gitignore pattern.

    The subset of gitignore that `.extensionignore` needs: a trailing `/` matches
    directories only, a pattern with another `/` is anchored at the package root, and any
    other pattern matches a file or directory name at any depth. Negation is refused by
    `ignore_patterns`, so the archive cannot silently differ from what `specify` installs.
    """
    parts = relative.split("/")
    for pattern in patterns:
        directory_only = pattern.endswith("/")
        pattern = pattern.rstrip("/")
        names = parts[:-1] if directory_only else parts
        if "/" in pattern:
            anchored = pattern.lstrip("/")
            depth = anchored.count("/") + 1
            prefixes = ["/".join(parts[:index]) for index in range(depth, len(parts) + 1)]
            if directory_only:
                prefixes = prefixes[:-1]
            if any(fnmatch.fnmatchcase(prefix, anchored) for prefix in prefixes):
                return True
        elif any(fnmatch.fnmatchcase(name, pattern) for name in names):
            return True
    return False


def package(dest: Path, source: Path | None = None) -> Path:
    source = source or REPO_ROOT / "extension"
    patterns = ignore_patterns(source) + [".extensionignore"]
    files = sorted(
        path.relative_to(source).as_posix() for path in source.rglob("*") if path.is_file()
    )
    entries = [(name, source / name) for name in files if not ignored(name, patterns)]
    if "LICENSE" not in files:
        entries.append(("LICENSE", REPO_ROOT / "LICENSE"))
    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / f"gherkin-{extension_version()}.zip"
    with zipfile.ZipFile(archive, "w") as zipped:
        for name, path in sorted(entries):
            info = zipfile.ZipInfo(name, date_time=ZIP_DATE)
            info.external_attr = ZIP_MODE
            info.compress_type = zipfile.ZIP_STORED  # deflate output varies with zlib
            zipped.writestr(info, path.read_bytes())
    return archive


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument(
        "--package",
        metavar="DIR",
        type=Path,
        help="zip the committed extension/ folder into DIR instead of rebuilding it",
    )
    arguments = parser.parse_args()
    if arguments.package is not None:
        archive = package(arguments.package)
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        print(f"{archive} (sha256 {digest})")
        return
    build(REPO_ROOT / "extension")
    print(f"extension/commands/ and extension/references/ rebuilt (v{extension_version()})")


if __name__ == "__main__":
    main()
