"""Generate documentation/reference.md from the docstrings of the package, with griffe.

Run before building the documentation site:

    python scripts/generate_reference.py
"""

from __future__ import annotations

from pathlib import Path

import griffe

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "documentation" / "reference.md"
PACKAGE = "pytest_agent_bdd"

SECTIONS: list[tuple[str, list[str]]] = [
    ("Data model", ["models"]),
    ("Adapters", ["adapters", "contract"]),
    ("Assertions", ["assertions"]),
    ("Fixtures and plugin", ["plugin"]),
    ("Judges", ["judges"]),
    ("Judge validation", ["validation"]),
    ("Spec Kit coverage", ["spec_coverage"]),
]


def _text(value: str) -> str:
    """Make a docstring safe for VitePress: no stray HTML tag or Vue interpolation."""
    lines = []
    in_fence = False
    for line in value.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
        if not in_fence:
            line = line.replace("<", "&lt;").replace("{{", "{ {")
        lines.append(line)
    return "\n".join(lines)


def _public(obj: griffe.Object | griffe.Alias) -> list[griffe.Object]:
    """Public members defined in the module, or listed in its __all__."""
    exported = None
    if "__all__" in obj.members:
        exported = {str(name).strip("'\"") for name in obj.exports or []}
    members = []
    for name, member in obj.members.items():
        if name.startswith("_"):
            continue
        if exported is not None:
            if name not in exported:
                continue
        elif member.is_alias or not (member.is_class or member.is_function):
            continue
        target = member.final_target if member.is_alias else member
        if target.is_class or target.is_function:
            members.append(target)
    return members


def _signature(obj: griffe.Object) -> str:
    if obj.is_function:
        params = ", ".join(_param(p) for p in obj.parameters)
        returns = f" -> {obj.returns}" if obj.returns else ""
        return f"{obj.name}({params}){returns}"
    init = obj.members.get("__init__")
    params = ""
    if init is not None and init.is_function:
        params = ", ".join(_param(p) for p in init.parameters if p.name != "self")
    return f"class {obj.name}({params})"


def _param(param: griffe.Parameter) -> str:
    text = param.name
    if param.annotation:
        text += f": {param.annotation}"
    if param.default is not None:
        text += f" = {param.default}"
    return text


def _render(obj: griffe.Object, level: int) -> list[str]:
    lines = [f"{'#' * level} `{obj.name}`", "", "```python", _signature(obj), "```", ""]
    if obj.docstring:
        lines += [_text(obj.docstring.value.strip()), ""]
    if obj.is_class:
        for name, member in obj.members.items():
            if name.startswith("_") or not member.is_function:
                continue
            lines += _render(member, level + 1)
    return lines


def build_reference() -> str:
    """Return the Markdown of the whole Python API reference."""
    package = griffe.load(PACKAGE, search_paths=[str(ROOT / "src")])
    lines = [
        "# Reference",
        "",
        "Generated from the docstrings of the package.",
        "",
    ]
    for title, modules in SECTIONS:
        lines += [f"## {title}", ""]
        for module_name in modules:
            module = package[module_name]
            lines += [f"### `{PACKAGE}.{module_name}`", ""]
            if module.docstring:
                lines += [_text(module.docstring.value.strip()), ""]
            for member in _public(module):
                lines += _render(member, 4)
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    OUTPUT.write_text(build_reference(), encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
