"""The Spec Kit extension package must match the skills it is generated from (#36).

`scripts/build_extension.py` renders `extension/commands/` and `extension/references/`
from `skills/`. These tests regenerate into a temporary folder and require the committed
files to be byte-identical, so an edited `SKILL.md` cannot ship a stale command body.
They also confirm the manifest is internally consistent without importing `specify-cli`.
"""

import importlib.util
import re
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "build_extension.py"
_spec = importlib.util.spec_from_file_location("build_extension", SCRIPT)
build_extension = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
sys.modules["build_extension"] = build_extension  # so the script's @dataclass resolves
_spec.loader.exec_module(build_extension)
COMMANDS = build_extension.COMMANDS
REFERENCE_SOURCE = build_extension.REFERENCE_SOURCE
REFERENCE_TARGET = build_extension.REFERENCE_TARGET
build = build_extension.build

EXTENSION = Path(__file__).resolve().parents[1] / "extension"
MANIFEST = EXTENSION / "extension.yml"


def test_committed_package_is_fresh(tmp_path: Path) -> None:
    build(tmp_path)
    for spec in COMMANDS:
        committed = (EXTENSION / spec.out).read_bytes()
        assert committed == (tmp_path / spec.out).read_bytes(), f"stale: {spec.out}"
    reference = (EXTENSION / REFERENCE_TARGET).read_bytes()
    assert reference == (tmp_path / REFERENCE_TARGET).read_bytes()


def test_manifest_command_files_exist() -> None:
    manifest = MANIFEST.read_text(encoding="utf-8")
    files = re.findall(r'file:\s*"([^"]+)"', manifest)
    assert files, "manifest provides no commands"
    for relative in files:
        assert (EXTENSION / relative).is_file(), f"manifest points at a missing file: {relative}"


def test_manifest_command_names_are_canonical() -> None:
    manifest = MANIFEST.read_text(encoding="utf-8")
    names = re.findall(r'name:\s*"(speckit\.[^"]+)"', manifest)
    assert names, "manifest declares no speckit command"
    for name in names:
        assert re.fullmatch(r"speckit\.agent-bdd\.[a-z0-9-]+", name), f"bad command name: {name}"


def test_generated_bodies_hide_repo_internals(tmp_path: Path) -> None:
    build(tmp_path)
    for spec in COMMANDS:
        body = (tmp_path / spec.out).read_text(encoding="utf-8")
        below_header = body.split("-->", 1)[1]
        assert "fixtures/" not in below_header
        assert "skills/gherkin-" not in below_header


def test_reference_target_is_declared_as_a_resource() -> None:
    manifest = MANIFEST.read_text(encoding="utf-8")
    assert REFERENCE_TARGET.as_posix() in manifest
    repo_root = Path(__file__).resolve().parents[1]
    assert (repo_root / REFERENCE_SOURCE).is_file()
