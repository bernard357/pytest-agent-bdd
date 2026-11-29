"""Cassettes: saved agent executions, replayed instead of calling the agent.

One JSON file per scenario holds an ordered list of executions, each keyed by a hash of
its input. Several runs with the same input are replayed in the order they were recorded.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from .models import AgentExecution

FORMAT_VERSION = 1


class CassetteError(Exception):
    """A cassette is missing, has no recording for an input, or cannot be written."""


def slugify(name: str) -> str:
    """Lowercase, dash-separated form of a Gherkin name, safe as a file name."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "unnamed"


def cassette_path(base_dir: Path, feature: str, scenario: str) -> Path:
    """``<base_dir>/<feature>/<scenario>.json``, with slugified names."""
    return base_dir / slugify(feature) / f"{slugify(scenario)}.json"


def hash_input(value: Any) -> str:
    """Stable fingerprint of an agent input: key order does not matter."""
    text = json.dumps(value, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _check_json(field: str, value: Any) -> None:
    try:
        json.dumps(value, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise CassetteError(
            f"Cannot record the execution: {field} is not JSON-serializable ({exc}). "
            "Make the agent or its adapter return plain JSON values."
        ) from None


STATE_FIELDS = ("initial_state", "final_state")


def _dump_models(value: Any) -> Any:
    """Replace objects that have ``model_dump()`` (pydantic, LangChain messages) by dicts."""
    if hasattr(value, "model_dump") and callable(value.model_dump):
        return _dump_models(value.model_dump())
    if isinstance(value, dict):
        return {key: _dump_models(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_dump_models(item) for item in value]
    return value


def execution_to_json_dict(execution: AgentExecution) -> dict[str, Any]:
    """``execution.to_dict()``, after checking that every field is JSON.

    The two state fields are framework objects more often than not, so models in them are
    stored as their ``model_dump()``. On replay they come back as plain dicts. Every other
    field must already be JSON.
    """
    data = execution.to_dict()
    for name in STATE_FIELDS:
        data[name] = _dump_models(data[name])
    for name, value in data.items():
        if name == "tool_calls":
            for index, call in enumerate(value):
                for key, item in call.items():
                    _check_json(f"tool_calls[{index}].{key}", item)
        else:
            _check_json(f"field '{name}'", value)
    return data


class Cassette:
    """The recorded executions of one scenario."""

    def __init__(self, path: Path, entries: list[dict[str, Any]] | None = None) -> None:
        self.path = path
        self.entries: list[dict[str, Any]] = entries or []
        self._served: set[int] = set()

    @classmethod
    def load(cls, path: Path) -> Cassette | None:
        """The cassette stored at ``path``, or None when the file does not exist."""
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            entries = data["executions"]
        except (ValueError, KeyError, TypeError) as exc:
            raise CassetteError(f"Cassette {path} is not readable: {exc}") from exc
        return cls(path, entries)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        document = {"version": FORMAT_VERSION, "executions": self.entries}
        self.path.write_text(
            json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    def next_for(self, input: Any) -> AgentExecution | None:
        """The next unserved recording for ``input``, or None when there is none."""
        key = hash_input(input)
        for index, entry in enumerate(self.entries):
            if entry["key"] == key and index not in self._served:
                self._served.add(index)
                return AgentExecution.from_dict(entry["execution"])
        return None

    def add(self, input: Any, execution: AgentExecution) -> None:
        """Append a recording; it counts as served, so the same run is not replayed twice."""
        data = execution_to_json_dict(execution)
        self.entries.append({"key": hash_input(input), "execution": data})
        self._served.add(len(self.entries) - 1)
