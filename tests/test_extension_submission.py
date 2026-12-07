"""The catalog submission is drafted in the layout of the Spec Kit issue form (#46).

Entries of the Spec Kit community catalog change only through an issue filed with the
`extension_submission.yml` form of github/spec-kit, which their bot parses heading by
heading. `scripts/build_extension.py --submission` drafts that issue for a release: these
tests check the body against the form recorded in `fixtures/spec-kit/reference/`, so a
change of the upstream form shows up when the fixture is refreshed.
"""

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
import yaml
from packaging.specifiers import SpecifierSet

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "build_extension.py"
_spec = importlib.util.spec_from_file_location("build_extension", SCRIPT)
build_extension = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
sys.modules["build_extension"] = build_extension  # so the script's @dataclass resolves
_spec.loader.exec_module(build_extension)

FORM = REPO_ROOT / "fixtures" / "spec-kit" / "reference" / "extension_submission.yml"
CALVER = "261210"
VERSION = "26.12.10"
SHA256 = "0123456789abcdef" * 4
REPOSITORY = "https://github.com/bernard357/pytest-agent-bdd"
TOOLS = [
    {"name": "python", "version": ">=3.10", "required": True},
    {"name": "pytest-agent-bdd", "version": ">=261205", "required": True},
]
MANIFEST = REPO_ROOT / "extension" / "extension.yml"
DOWNLOAD = f"{REPOSITORY}/releases/download/agent-bdd-v{VERSION}/agent-bdd-{VERSION}.zip"


def form_fields() -> list[dict]:
    form = yaml.safe_load(FORM.read_text(encoding="utf-8"))
    return [block for block in form["body"] if block["type"] != "markdown"]


def sections(body: str) -> dict[str, str]:
    """Split an issue body into its `### Label` sections, in order."""
    found: dict[str, str] = {}
    for chunk in re.split(r"^### ", body, flags=re.MULTILINE)[1:]:
        label, _, value = chunk.partition("\n")
        found[label.strip()] = value.strip()
    return found


def unfence(value: str) -> str:
    match = re.fullmatch(r"```\w*\n(.*)\n```", value, flags=re.DOTALL)
    return match.group(1) if match else value


@pytest.fixture
def submission():
    return build_extension.submission(CALVER, SHA256)


def test_body_follows_the_form_heading_by_heading(submission) -> None:
    labels = [field["attributes"]["label"] for field in form_fields()]
    assert list(sections(submission.body)) == [*labels, "SHA-256"]


def test_every_checkbox_of_the_form_is_ticked(submission) -> None:
    found = sections(submission.body)
    for field in form_fields():
        if field["type"] != "checkboxes":
            continue
        lines = found[field["attributes"]["label"]].splitlines()
        assert lines == [f"- [x] {option['label']}" for option in field["attributes"]["options"]]


def test_rendered_textareas_are_fenced(submission) -> None:
    found = sections(submission.body)
    for field in form_fields():
        render = field["attributes"].get("render")
        if render:
            value = found[field["attributes"]["label"]]
            assert value.startswith(f"```{render}\n") and value.endswith("\n```"), field["id"]


def test_required_fields_are_filled(submission) -> None:
    found = sections(submission.body)
    for field in form_fields():
        if field.get("validations", {}).get("required") and field["type"] != "checkboxes":
            value = found[field["attributes"]["label"]]
            assert value and value != "_No response_", field["id"]


def test_values_meet_the_checks_of_the_catalog_bot(submission) -> None:
    found = sections(submission.body)
    assert found["Extension ID"] == "agent-bdd"
    assert re.fullmatch(r"[a-z][a-z0-9-]*", found["Extension ID"])
    assert found["Version"] == VERSION
    assert re.fullmatch(r"\d+\.\d+\.\d+", found["Version"])
    assert found["Repository URL"] == REPOSITORY
    assert found["Download URL"] == DOWNLOAD
    assert re.fullmatch(r"[A-Za-z0-9._~%/:-]+", found["Download URL"])
    assert found["License"] == "MIT"
    assert found["SHA-256"] == SHA256
    assert len(found["Description"]) < 200
    assert 2 <= len(found["Tags"].split(", ")) <= 5
    assert found["Number of Commands"] == "3"
    assert found["Number of Hooks (optional)"] == "1"
    assert found["Changelog URL (optional)"] == f"{REPOSITORY}/blob/v{CALVER}/CHANGES.md"


def test_manifest_declares_the_tools_the_commands_need() -> None:
    manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["requires"]["tools"] == TOOLS
    for tool in TOOLS:
        SpecifierSet(tool["version"])  # specify refuses a version it cannot parse


def test_required_tools_field_lists_the_manifest_tools(submission) -> None:
    field = unfence(sections(submission.body)["Required Tools (optional)"])
    assert field == "- python (>=3.10) - required\n- pytest-agent-bdd (>=261205) - required"


def test_proposed_entry_matches_the_release(submission) -> None:
    entry = json.loads(unfence(sections(submission.body)["Proposed Catalog Entry"]))
    assert list(entry) == ["agent-bdd"]
    gherkin = entry["agent-bdd"]
    assert gherkin["id"] == "agent-bdd"
    assert gherkin["name"] == "Agent BDD"
    assert gherkin["version"] == VERSION
    assert gherkin["download_url"] == DOWNLOAD
    assert gherkin["sha256"] == SHA256
    assert gherkin["requires"] == {"speckit_version": ">=1.0.0", "tools": TOOLS}
    assert gherkin["provides"] == {"commands": 3, "hooks": 1}
    assert gherkin["tags"] == ["ai-agents", "bdd", "gherkin", "acceptance-testing", "testing"]
    assert gherkin["verified"] is False


def test_title_says_add_or_update(submission) -> None:
    assert submission.title == "[Extension]: Add Agent BDD"
    update = build_extension.submission(CALVER, SHA256, update=True)
    assert update.title == f"[Extension]: Update Agent BDD to v{VERSION}"


def test_url_prefills_the_form_with_the_drafted_values(submission) -> None:
    url = urlsplit(submission.url)
    assert f"{url.scheme}://{url.netloc}{url.path}" == (
        "https://github.com/github/spec-kit/issues/new"
    )
    query = {key: values[0] for key, values in parse_qs(url.query).items()}
    assert query.pop("template") == "extension_submission.yml"
    assert query.pop("title") == submission.title
    fields = {field["id"]: field for field in form_fields()}
    found = sections(submission.body)
    assert query, "nothing prefilled"
    for key, value in query.items():
        assert fields[key]["type"] in ("input", "textarea"), key
        assert value == unfence(found[fields[key]["attributes"]["label"]]), key
    assert len(submission.url) < 8000


@pytest.mark.parametrize("package_version", ["261210.143000", "261130.post1.dev33+g9a36169"])
def test_no_submission_without_an_x_y_z_version(package_version: str) -> None:
    with pytest.raises(SystemExit):
        build_extension.submission(package_version, SHA256)


WORKFLOWS = REPO_ROOT / ".github" / "workflows"


def workflow(name: str) -> dict:
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def run_scripts(document: dict) -> list[str]:
    return [
        step["run"] for job in document["jobs"].values() for step in job["steps"] if "run" in step
    ]


def test_release_follows_the_tags_of_the_pypi_release() -> None:
    release = workflow("deploy-release.yml")[True]  # YAML reads the key `on` as True
    assert release["push"]["tags"] == workflow("deploy-pypi.yml")[True]["push"]["tags"]
    assert "tag" in release["workflow_dispatch"]["inputs"]


def test_release_scripts_parse_and_take_no_expression_inline() -> None:
    for script in run_scripts(workflow("deploy-release.yml")):
        assert "${{" not in script, "pass expressions through env, not inline"
        checked = subprocess.run(["bash", "-n"], input=script, capture_output=True, text=True)
        assert checked.returncode == 0, checked.stderr


def test_release_calls_options_the_script_has() -> None:
    usage = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True, check=True
    ).stdout
    used = set()
    for script in run_scripts(workflow("deploy-release.yml")):
        if "build_extension.py" in script:
            used |= set(re.findall(r"(?<![\w-])(--[a-z][a-z-]+)", script))
    used &= {"--package", "--release-plan", "--submission", "--version", "--update"}
    assert used == {"--package", "--release-plan", "--submission", "--version", "--update"}
    for option in used:
        assert option in usage, option
