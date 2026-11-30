"""The entry point that the Pi extension calls to run one tool of the puppet.

``python -m pi_puppet.tools <tool> <arguments as JSON>`` runs the tool on the world named by
``PI_PUPPET_WORLD``, with the skills of ``PI_PUPPET_SKILLS``. It prints the result on stdout,
as JSON text (a skill is printed as it is), and exits with 0. A ``ToolFault`` is printed on
stderr with the exit code 1, which the extension turns into a failed tool call.

Each call is a new process, so the tools keep no state between calls: the first order of a run
is always ``PO-0001``, as in the other puppets.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

from puppet_tools import TOOL_NAMES, Purchasing, ToolFault
from puppet_world import load_world

WORLD_VARIABLE = "PI_PUPPET_WORLD"
SKILLS_VARIABLE = "PI_PUPPET_SKILLS"


def run_tool(name: str, arguments: dict[str, Any], world: str | Path, skills: str | Path) -> str:
    """Run the tool ``name`` and return its result as text. Raises ``ToolFault``."""
    if name not in TOOL_NAMES:
        raise ValueError(f"Unknown tool: {name}")
    backends = Purchasing(load_world(world), Path(skills))
    result = getattr(backends, name)(**arguments)
    return result if isinstance(result, str) else json.dumps(result)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print("usage: python -m pi_puppet.tools <tool> <arguments as JSON>", file=sys.stderr)
        return 2
    try:
        world, skills = os.environ[WORLD_VARIABLE], os.environ[SKILLS_VARIABLE]
    except KeyError as missing:
        print(f"The environment variable {missing} is not set", file=sys.stderr)
        return 2
    try:
        print(run_tool(args[0], json.loads(args[1]), world, skills))
    except ToolFault as fault:
        print(str(fault), file=sys.stderr)
        return 1
    except (ValueError, TypeError) as error:
        print(f"Invalid call of {args[0]}: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
