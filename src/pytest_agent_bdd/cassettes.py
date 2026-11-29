"""Cassettes: saved agent executions and judge verdicts, replayed instead of calling them.

One JSON file per test holds an ordered list of executions, each keyed by a hash of its
input, and an ordered list of judgments, each keyed by the judge name and a hash of what it
judged. Several calls with the same key are replayed in the order they were recorded. A
``metadata`` block says when the file was recorded and with which models.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from .models import AgentExecution, Judgment

FORMAT_VERSION = 2


class CassetteError(Exception):
    """A cassette is missing, has no recording for an input, or cannot be written."""


def slugify(name: str) -> str:
    """Lowercase, dash-separated form of a Gherkin name, safe as a file name."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "unnamed"


def cassette_path(
    base_dir: Path, feature: str, scenario: str, parameters: str | None = None
) -> Path:
    """``<base_dir>/<feature>/<scenario>[-<parameters>].json``, with slugified names.

    ``parameters`` is the pytest parameter id of a parametrized test, so that each row of
    a ``Scenario Outline`` has a cassette of its own.
    """
    name = slugify(scenario)
    if parameters:
        name = f"{name}-{slugify(parameters)}"
    return base_dir / slugify(feature) / f"{name}.json"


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


def judgment_to_json_dict(judgment: Judgment) -> dict[str, Any]:
    """The fields of ``judgment`` as JSON values, or a ``CassetteError`` naming the field."""
    data = {
        "passed": judgment.passed,
        "score": judgment.score,
        "reason": judgment.reason,
        "confidence": judgment.confidence,
        "metadata": _dump_models(judgment.metadata),
    }
    for name, value in data.items():
        try:
            json.dumps(value, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise CassetteError(
                f"Cannot record the verdict: judgment field '{name}' is not "
                f"JSON-serializable ({exc})."
            ) from None
    return data


def verdict_key(judge: str, input: Any, actual: Any, expected: Any, context: Any = None) -> str:
    """Key of a verdict: the judge name and a hash of everything it judged."""
    payload = {"input": input, "actual": actual, "expected": expected, "context": context}
    return f"{judge}:{hash_input(payload)}"


class Cassette:
    """The recorded executions and judge verdicts of one test."""

    def __init__(
        self,
        path: Path,
        entries: list[dict[str, Any]] | None = None,
        judgments: list[dict[str, Any]] | None = None,
        metadata: dict[str, Any] | None = None,
        version: int = FORMAT_VERSION,
    ) -> None:
        self.path = path
        self.entries: list[dict[str, Any]] = entries or []
        self.judgments: list[dict[str, Any]] = judgments or []
        self.metadata: dict[str, Any] = metadata or {}
        self.version = version
        self._served: set[int] = set()
        self._served_judgments: set[int] = set()

    @classmethod
    def load(cls, path: Path) -> Cassette | None:
        """The cassette stored at ``path``, or None when the file does not exist.

        Version 1 files have no judgments and no metadata.
        """
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            entries = data["executions"]
            judgments = data.get("judgments", [])
            metadata = data.get("metadata", {})
            version = int(data.get("version", 1))
            if not isinstance(judgments, list) or not isinstance(metadata, dict):
                raise TypeError("'judgments' must be a list and 'metadata' an object")
        except (ValueError, KeyError, TypeError) as exc:
            raise CassetteError(f"Cassette {path} is not readable: {exc}") from exc
        return cls(path, entries, judgments, metadata, version)

    def describe(self) -> str:
        """A short sentence on how the cassette was recorded, empty when unknown."""
        if not self.metadata:
            return ""
        facts = ", ".join(f"{key}={value}" for key, value in sorted(self.metadata.items()))
        return f"It was recorded with {facts}."

    def stamp(self, extra: dict[str, Any] | None = None) -> None:
        """Set the recording date and merge the metadata given by the project."""
        self.metadata.update(extra or {})
        self.metadata["recorded_at"] = date.today().isoformat()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        document = {
            "version": FORMAT_VERSION,
            "metadata": self.metadata,
            "executions": self.entries,
            "judgments": self.judgments,
        }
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

    def next_verdict(self, key: str) -> Judgment | None:
        """The next unserved verdict recorded under ``key``, or None when there is none."""
        for index, entry in enumerate(self.judgments):
            if entry["key"] == key and index not in self._served_judgments:
                self._served_judgments.add(index)
                return Judgment(**entry["judgment"])
        return None

    def add_verdict(self, key: str, judgment: Judgment) -> None:
        """Append a verdict; it counts as served, so the same call is not replayed twice."""
        data = judgment_to_json_dict(judgment)
        self.judgments.append({"key": key, "judgment": data})
        self._served_judgments.add(len(self.judgments) - 1)

    def clear_verdicts(self) -> None:
        """Forget every verdict, to record them again."""
        self.judgments = []
        self._served_judgments = set()
