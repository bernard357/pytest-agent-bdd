"""The Spec Kit extension ships as a ZIP that installs like the `--dev` route (#46).

`scripts/build_extension.py --package <dir> --version <calver>` writes
`gherkin-<calver>.zip` from `extension/`: the manifest at the root of the archive, stamped
with the CalVer version of the package, `.extensionignore` applied, the repository
`LICENSE` added, and fixed timestamps so the sha256 sent to the community catalog can be
rebuilt. One version names the PyPI package, the archive and the catalog entry. The last
test installs the ZIP over localhost HTTP with the real `specify` CLI and compares the
rendered commands with a `--dev` install.
"""

import functools
import hashlib
import http.server
import importlib.util
import shutil
import subprocess
import sys
import threading
import zipfile
from pathlib import Path

import pytest
from packaging.version import Version

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "build_extension.py"
_spec = importlib.util.spec_from_file_location("build_extension", SCRIPT)
build_extension = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
sys.modules["build_extension"] = build_extension  # so the script's @dataclass resolves
_spec.loader.exec_module(build_extension)

EXTENSION = REPO_ROOT / "extension"
CALVER = "261210"


@pytest.fixture
def archive(tmp_path: Path) -> Path:
    return build_extension.package(tmp_path / "dist", CALVER)


def names(path: Path) -> set[str]:
    with zipfile.ZipFile(path) as zipped:
        return set(zipped.namelist())


def test_archive_is_named_after_the_package_version(archive: Path) -> None:
    assert archive.name == f"gherkin-{CALVER}.zip"


def test_manifest_and_license_sit_at_the_root(archive: Path) -> None:
    committed = (EXTENSION / "extension.yml").read_text(encoding="utf-8")
    with zipfile.ZipFile(archive) as zipped:
        shipped = zipped.read("extension.yml").decode("utf-8")
        assert zipped.read("LICENSE") == (REPO_ROOT / "LICENSE").read_bytes()
    assert shipped == build_extension.stamp_version(committed, CALVER)
    assert f'  version: "{CALVER}"\n' in shipped


def test_committed_manifest_carries_the_development_placeholder() -> None:
    committed = (EXTENSION / "extension.yml").read_text(encoding="utf-8")
    assert '  version: "0.dev0"\n' in committed
    assert Version("0.dev0") < Version("1.1.0") < Version(CALVER) < Version(f"{CALVER}.143000")


@pytest.mark.parametrize("version", ["261210", "261210.143000", "261130.post1.dev33+g9a36169"])
def test_stamping_accepts_package_versions(version: str) -> None:
    committed = (EXTENSION / "extension.yml").read_text(encoding="utf-8")
    stamped = build_extension.stamp_version(committed, version)
    assert f'  version: "{version}"\n' in stamped
    assert stamped.count("version:") == committed.count("version:")
    assert 'speckit_version: ">=1.0.0"' in stamped


@pytest.mark.parametrize("version", ["v261210", "latest", ""])
def test_stamping_refuses_what_is_not_pep_440(version: str) -> None:
    committed = (EXTENSION / "extension.yml").read_text(encoding="utf-8")
    with pytest.raises(SystemExit):
        build_extension.stamp_version(committed, version)


def test_generated_headers_carry_no_version() -> None:
    for spec in build_extension.COMMANDS:
        header = (EXTENSION / spec.out).read_text(encoding="utf-8").split("-->", 1)[0]
        assert "extension build. Do not edit" in header, spec.out


def test_archive_carries_every_command_and_resource(archive: Path) -> None:
    shipped = names(archive)
    for spec in build_extension.COMMANDS:
        assert spec.out in shipped, f"missing command file: {spec.out}"
    assert build_extension.REFERENCE_TARGET.as_posix() in shipped


def test_development_content_stays_out(archive: Path) -> None:
    shipped = names(archive)
    assert "README.md" not in shipped
    assert ".extensionignore" not in shipped
    assert not [name for name in shipped if "__pycache__" in name or name.endswith(".pyc")]
    assert not [name for name in shipped if name.endswith(".DS_Store")]


def test_ignore_patterns_follow_gitignore_rules() -> None:
    ignored = build_extension.ignored
    patterns = ["README.md", "__pycache__/", "*.pyc", ".DS_Store", "/docs/draft.md"]
    assert ignored("README.md", patterns)
    assert ignored("commands/README.md", patterns)  # no slash: any depth
    assert ignored("commands/__pycache__/x.cpython-312.pyc", patterns)
    assert ignored("references/.DS_Store", patterns)
    assert ignored("docs/draft.md", patterns)  # anchored to the package root
    assert not ignored("other/docs/draft.md", patterns)
    assert not ignored("commands/draft.md", patterns)
    assert not ignored("extension.yml", patterns)


def test_two_builds_share_one_checksum(tmp_path: Path) -> None:
    first = build_extension.package(tmp_path / "one", CALVER)
    second = build_extension.package(tmp_path / "two", CALVER)
    digest = hashlib.sha256(first.read_bytes()).hexdigest()
    assert digest == hashlib.sha256(second.read_bytes()).hexdigest()


def specify(project: Path, *args: str, answer: str = "") -> None:
    completed = subprocess.run(
        ["specify", *args],
        cwd=project,
        input=answer,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr


def spec_kit_project(path: Path) -> Path:
    path.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    specify(path, "init", "--here", "--force", "--integration", "opencode", "--ignore-agent-tools")
    return path


def rendered(project: Path) -> dict[str, bytes]:
    commands = project / ".opencode" / "commands"
    return {path.name: path.read_bytes() for path in commands.glob("speckit.gherkin.*.md")}


@pytest.mark.slow
@pytest.mark.skipif(shutil.which("specify") is None, reason="specify CLI not installed")
def test_zip_install_renders_like_the_dev_install(archive: Path, tmp_path: Path) -> None:
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(archive.parent))
    handler.log_message = lambda *args: None  # type: ignore[attr-defined]
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}/{archive.name}"
        from_zip = spec_kit_project(tmp_path / "from-zip")
        specify(from_zip, "extension", "add", "gherkin", "--from", url, answer="y\n")
    finally:
        server.shutdown()
        server.server_close()

    from_dev = spec_kit_project(tmp_path / "from-dev")
    specify(from_dev, "extension", "add", "--dev", str(EXTENSION))

    zip_commands = rendered(from_zip)
    assert sorted(zip_commands) == [
        "speckit.gherkin.draft.md",
        "speckit.gherkin.scaffold.md",
        "speckit.gherkin.verify.md",
    ]
    assert zip_commands == rendered(from_dev)
    installed = from_zip / ".specify" / "extensions" / "gherkin"
    assert f'  version: "{CALVER}"\n' in (installed / "extension.yml").read_text(encoding="utf-8")
    assert not (installed / ".specify-dev").exists()
