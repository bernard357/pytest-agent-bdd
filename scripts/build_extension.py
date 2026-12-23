"""Build the Spec Kit extension package from the Gherkin skills.

The skills in `skills/` are the single source of truth (#36): this script renders
`extension/commands/` and `extension/references/` from them. The command bodies are
the skill bodies, stripped of their skill frontmatter, given command frontmatter, a
provenance header and a Spec Kit command preamble; text that points at this
repository's internals is rewritten so the package stays self-contained.

Run from anywhere: `.venv/bin/python scripts/build_extension.py`.
Freshness is enforced by `tests/test_extension_fresh.py`.

Release modes, used by `.github/workflows/deploy-release.yml` (#46):

- `--package <dir> --version <calver>` zips the committed `extension/` folder into
  `<dir>/agent-bdd-<YY.MM.DD>.zip`: the manifest at the root of the archive, stamped with
  the package CalVer spelled `YY.MM.DD`, `.extensionignore` applied, the repository
  `LICENSE` added and fixed timestamps, so the sha256 sent to the catalog can be rebuilt.
- `--release-plan <calver>` prints the extension version, its scoped tag, the archive
  name and whether the version is publishable, as `key=value` lines for `$GITHUB_OUTPUT`.
- `--submission <archive> --version <calver>` drafts the issue that submits the archive to
  the Spec Kit community catalog, in the layout of their `extension_submission.yml` form.

PyPI and the git tags use `vYYMMDD`; the catalog bot of github/spec-kit requires `X.Y.Z`
and a tag that embeds it, so the extension of `v261210` is `26.12.10`, released under the
scoped tag `agent-bdd-v26.12.10`. A second release of the day (`vYYMMDD.HHMMSS`) has no
`X.Y.Z` of its own and ships no extension. The committed manifest carries the placeholder
`0.dev0`, below every release. Checked by `tests/test_extension_package.py` and
`tests/test_extension_submission.py`.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import shutil
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlencode

from packaging.version import InvalidVersion, Version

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
        description="Draft scenarios about the agent from a spec.md, one file per journey",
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
                "Suggest the `speckit.agent-bdd.scaffold` command next.",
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
            "most recently by the `speckit.agent-bdd.draft` command."
        ),
        rewrites=[
            (
                "`gherkin-from-spec-kit`).",
                "`speckit.agent-bdd.draft` command).",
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
        description="Report FR-xxx requirements no test or scenario cites, and orphan citations",
        out="commands/verify.md",
        preamble=(
            "## User Input\n"
            "\n"
            "```text\n"
            "$ARGUMENTS\n"
            "```\n"
            "\n"
            "$ARGUMENTS is the `spec.md` file or the feature directory, then optionally the\n"
            "feature files and the unit tests to check. When empty, resolve the active feature\n"
            "directory from `.specify/feature.json` and check `features/` and `tests/`."
        ),
    ),
]

REFERENCE_SOURCE = Path("skills/gherkin-from-spec-kit/references/spec-kit-template.md")
REFERENCE_TARGET = Path("references/spec-kit-template.md")

NEVER_SHIPS = ("fixtures/", "skills/gherkin-")


# The version of the extension, two spaces deep under `extension:` in the manifest.
MANIFEST_VERSION = re.compile(r'^(  version:[ \t]*)"[^"\n]*"[ \t]*$', re.MULTILINE)


def stamp_version(manifest: str, version: str) -> str:
    """Put the package version in a manifest, refusing what `specify` would not parse.

    The version must already be in normalized PEP 440 form, so `v261210` is refused
    rather than silently shipped as `261210` under a name that says otherwise.
    """
    try:
        normalized = str(Version(version))
    except InvalidVersion:
        raise SystemExit(f"not a PEP 440 version: {version!r}") from None
    if normalized != version:
        raise SystemExit(f"version {version!r} is not normalized, use {normalized!r}")
    stamped, count = MANIFEST_VERSION.subn(lambda match: f'{match.group(1)}"{version}"', manifest)
    if count != 1:
        raise SystemExit(f"extension.yml carries {count} extension versions to stamp, not 1")
    return stamped


def strip_frontmatter(text: str) -> str:
    if not text.startswith("---"):
        raise SystemExit(f"{text[:30]!r}: skill file without frontmatter")
    _, _, body = text.partition("\n---")
    return body.lstrip("\n")


def build_command(spec: CommandSpec) -> str:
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
        " extension build. Do not edit: regenerate. -->"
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
    for spec in COMMANDS:
        text = build_command(spec)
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


PACKAGE_CALVER = re.compile(r"(\d{2})(\d{2})(\d{2})([.+].*)?")
X_Y_Z = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")


def spec_kit_version(package_version: str) -> str:
    """Spell the package CalVer `YYMMDD` as `YY.MM.DD`, the `X.Y.Z` the catalog requires.

    Leading zeros go, as `X.Y.Z` forbids them: `260105` becomes `26.1.5`. What follows the
    date, such as the `.HHMMSS` of a second release of the day or the `.devN+g<sha>` of a
    build between tags, is kept, which makes the result valid but not publishable.
    """
    match = PACKAGE_CALVER.fullmatch(package_version)
    if match is None:
        raise SystemExit(f"not a package CalVer YYMMDD: {package_version!r}")
    year, month, day, rest = match.groups()
    if not 1 <= int(month) <= 12 or not 1 <= int(day) <= 31:
        raise SystemExit(f"not a date YYMMDD: {package_version!r}")
    candidate = f"{int(year)}.{int(month)}.{int(day)}{rest or ''}"
    try:
        return str(Version(candidate))
    except InvalidVersion:
        raise SystemExit(f"not a PEP 440 version once mapped: {candidate!r}") from None


def release_plan(package_version: str) -> dict[str, str]:
    """Name what a release of `package_version` publishes for Spec Kit."""
    version = spec_kit_version(package_version)
    return {
        "version": version,
        "tag": f"agent-bdd-v{version}",
        "archive": f"agent-bdd-{version}.zip",
        "publishable": "true" if X_Y_Z.fullmatch(version) else "false",
    }


def package(dest: Path, version: str, source: Path | None = None) -> Path:
    """Zip the extension for the package `version`, stamped with its Spec Kit spelling."""
    extension_version = spec_kit_version(version)
    source = source or REPO_ROOT / "extension"
    patterns = ignore_patterns(source) + [".extensionignore"]
    files = sorted(
        path.relative_to(source).as_posix() for path in source.rglob("*") if path.is_file()
    )
    contents = {name: (source / name).read_bytes() for name in files if not ignored(name, patterns)}
    manifest = contents["extension.yml"].decode("utf-8")
    contents["extension.yml"] = stamp_version(manifest, extension_version).encode("utf-8")
    contents.setdefault("LICENSE", (REPO_ROOT / "LICENSE").read_bytes())
    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / f"agent-bdd-{extension_version}.zip"
    with zipfile.ZipFile(archive, "w") as zipped:
        for name in sorted(contents):
            info = zipfile.ZipInfo(name, date_time=ZIP_DATE)
            info.external_attr = ZIP_MODE
            info.compress_type = zipfile.ZIP_STORED  # deflate output varies with zlib
            zipped.writestr(info, contents[name])
    return archive


SUBMISSION_FORM = "https://github.com/github/spec-kit/issues/new"
DOCUMENTATION_SITE = "https://bernard357.github.io/pytest-agent-bdd/"


@dataclass(frozen=True)
class FormField:
    id: str
    label: str
    value: str
    render: str | None = None
    prefill: bool = True


@dataclass(frozen=True)
class Submission:
    title: str
    body: str
    url: str


def checklist(labels: list[str]) -> str:
    return "\n".join(f"- [x] {label}" for label in labels)


def submission(package_version: str, sha256: str, update: bool = False) -> Submission:
    """Draft the catalog submission of a release, in the layout of the issue form.

    The field order and labels follow `extension_submission.yml` of github/spec-kit, as
    recorded in `fixtures/spec-kit/reference/`: their bot reads the body heading by
    heading, and takes the checksum from a trailing `### SHA-256` section. The checklists
    come ticked, so filing the draft is the attestation of whoever files it.
    """
    import yaml  # the dev extra provides it; only the release modes need it

    plan = release_plan(package_version)
    if plan["publishable"] != "true":
        raise SystemExit(f"{plan['version']} is not X.Y.Z: no catalog submission for it")
    version = plan["version"]
    manifest = yaml.safe_load((REPO_ROOT / "extension" / "extension.yml").read_text("utf-8"))
    extension = manifest["extension"]
    repository = extension["repository"].rstrip("/")
    download = f"{repository}/releases/download/{plan['tag']}/{plan['archive']}"
    changelog = f"{repository}/blob/v{package_version}/CHANGES.md"
    documentation = f"{DOCUMENTATION_SITE}spec-kit-guide"
    commands = manifest["provides"]["commands"]
    hooks = manifest.get("hooks") or {}
    speckit = manifest["requires"]["speckit_version"]
    tools = manifest["requires"].get("tools", [])
    entry = {
        extension["id"]: {
            "name": extension["name"],
            "id": extension["id"],
            "description": extension["description"],
            "author": extension["author"],
            "version": version,
            "download_url": download,
            "sha256": sha256,
            "repository": repository,
            "homepage": DOCUMENTATION_SITE,
            "documentation": documentation,
            "changelog": changelog,
            "license": extension["license"],
            "category": "process",
            "effect": "read-write",
            "requires": {"speckit_version": speckit, "tools": tools},
            "provides": {"commands": len(commands), "hooks": len(hooks)},
            "tags": manifest["tags"],
            "verified": False,
            "downloads": 0,
            "stars": 0,
        }
    }
    features = [f"- `/{command['name']}`: {command['description']}" for command in commands]
    features += [
        f"- Optional `{point}` hook: {hook['description']}" for point, hook in hooks.items()
    ]
    usage = "\n".join(
        [
            "# Install the extension of this release",
            f"specify extension add {extension['id']} --from {download}",
            "",
            "# Draft feature files from a spec, bind their steps, check FR coverage",
            "/speckit.agent-bdd.draft specs/001-feature/spec.md",
            "/speckit.agent-bdd.scaffold",
            "/speckit.agent-bdd.verify specs/001-feature/spec.md features/",
        ]
    )
    testing = "\n".join(
        [
            f"**Release:** `{plan['archive']}` is built by `.github/workflows/deploy-release.yml`"
            f" from the tag `v{package_version}` of pytest-agent-bdd, with fixed timestamps so"
            " its sha256 can be rebuilt from the tag.",
            "",
            "**Test project:** pytest-agent-bdd itself, which runs its own Spec Kit process"
            " layer with this extension installed.",
            "",
            "**Test scenarios:**",
            "1. `tests/test_extension_package.py` installs the archive with"
            " `specify extension add agent-bdd --from <url>` and checks that it renders the same"
            " commands as a `--dev` install",
            "2. `tests/test_extension_fresh.py` checks that the command files match the skills"
            " they are generated from",
            "3. `tests/test_extension_submission.py` checks this submission against the issue form",
        ]
    )
    fields = [
        FormField("extension-id", "Extension ID", extension["id"]),
        FormField("extension-name", "Extension Name", extension["name"]),
        FormField("version", "Version", version),
        FormField("description", "Description", extension["description"]),
        FormField("author", "Author", extension["author"]),
        FormField("repository", "Repository URL", repository),
        FormField("download-url", "Download URL", download),
        FormField("license", "License", extension["license"]),
        FormField("homepage", "Homepage (optional)", DOCUMENTATION_SITE),
        FormField("documentation", "Documentation URL (optional)", documentation),
        FormField("changelog", "Changelog URL (optional)", changelog),
        FormField("speckit-version", "Required Spec Kit Version", speckit),
        FormField(
            "required-tools",
            "Required Tools (optional)",
            "\n".join(
                f"- {tool['name']} ({tool['version']})"
                f" - {'required' if tool.get('required') else 'optional'}"
                for tool in tools
            ),
            render="markdown",
        ),
        FormField("commands-count", "Number of Commands", str(len(commands))),
        FormField("hooks-count", "Number of Hooks (optional)", str(len(hooks))),
        FormField("tags", "Tags", ", ".join(manifest["tags"])),
        FormField("features", "Key Features", "\n".join(features)),
        FormField(
            "testing",
            "Testing Checklist",
            checklist(
                [
                    "Extension installs successfully via download URL",
                    "All commands execute without errors",
                    "Documentation is complete and accurate",
                    "No security vulnerabilities identified",
                    "Tested on at least one real project",
                ]
            ),
            prefill=False,
        ),
        FormField(
            "requirements",
            "Submission Requirements",
            checklist(
                [
                    "Valid `extension.yml` manifest included",
                    "README.md with installation and usage instructions",
                    "LICENSE file included",
                    "GitHub release created with version tag",
                    "All command files exist and are properly formatted",
                    "Extension ID follows naming conventions (lowercase-with-hyphens)",
                ]
            ),
            prefill=False,
        ),
        FormField("testing-details", "Testing Details", testing),
        FormField("example-usage", "Example Usage", usage, render="markdown"),
        FormField(
            "catalog-entry",
            "Proposed Catalog Entry",
            json.dumps(entry, indent=2),
            render="json",
        ),
        FormField(
            "additional-context",
            "Additional Context",
            f"pytest-agent-bdd releases with CalVer tags `vYYMMDD`; the extension of"
            f" `v{package_version}` is spelled `{version}` and released under the scoped tag"
            f" `{plan['tag']}`, so the download URL embeds the submitted version.",
        ),
    ]
    sections = []
    for field_ in fields:
        value = f"```{field_.render}\n{field_.value}\n```" if field_.render else field_.value
        sections.append(f"### {field_.label}\n\n{value}")
    sections.append(f"### SHA-256\n\n{sha256}")
    title = (
        f"[Extension]: Update {extension['name']} to v{version}"
        if update
        else f"[Extension]: Add {extension['name']}"
    )
    query = {"template": "extension_submission.yml", "title": title}
    query.update({field_.id: field_.value for field_ in fields if field_.prefill})
    return Submission(
        title=title,
        body="\n\n".join(sections) + "\n",
        url=f"{SUBMISSION_FORM}?{urlencode(query)}",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--package",
        metavar="DIR",
        type=Path,
        help="zip the committed extension/ folder into DIR instead of rebuilding it",
    )
    modes.add_argument(
        "--release-plan",
        metavar="CALVER",
        help="print the Spec Kit version, tag and archive of a package version",
    )
    modes.add_argument(
        "--submission",
        metavar="ARCHIVE",
        type=Path,
        help="draft the catalog submission of ARCHIVE next to it",
    )
    parser.add_argument(
        "--version",
        help="the package version of the release, as `hatch version` prints it",
    )
    parser.add_argument(
        "--update",
        action="store_true",
        help="title the submission as an update of an entry already in the catalog",
    )
    arguments = parser.parse_args()
    if arguments.release_plan is not None:
        for key, value in release_plan(arguments.release_plan).items():
            print(f"{key}={value}")
        return
    if arguments.package is not None or arguments.submission is not None:
        if not arguments.version:
            parser.error("--package and --submission need --version")
    if arguments.package is not None:
        archive = package(arguments.package, arguments.version)
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        print(f"{archive} (sha256 {digest})")
        return
    if arguments.submission is not None:
        archive = arguments.submission
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        drafted = submission(arguments.version, digest, update=arguments.update)
        body = archive.with_name(f"{archive.stem}-submission.md")
        body.write_text(drafted.body, encoding="utf-8")
        print(f"body={body}")
        print(f"title={drafted.title}")
        print(f"url={drafted.url}")
        return
    build(REPO_ROOT / "extension")
    print("extension/commands/ and extension/references/ rebuilt")


if __name__ == "__main__":
    main()
