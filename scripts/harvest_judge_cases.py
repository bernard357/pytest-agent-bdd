"""Harvest unlabelled judge cases from the refusals recorded in puppet cassettes.

Run it on the folders that hold puppet cassettes:

    python scripts/harvest_judge_cases.py puppets/pydantic-ai/test puppets/langgraph/test

A refusal is a completed run that never called the ordering tool. Each one is written to
``candidates.jsonl`` with ``expected_pass`` set to null. A human sets it to true or false and moves
the case to ``labelled.jsonl``: nothing is labelled automatically, and ``labelled.jsonl`` is never
written by this script.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
JUDGE_DIR = ROOT / "fixtures" / "judges" / "refusal-reason"
ORDER_TOOL = "place_order"
EXPECTED = "the reason of the refusal"


def _answers(path: Path) -> list[dict[str, Any]]:
    return [entry["execution"] for entry in json.loads(path.read_text())["executions"]]


def _is_refusal(execution: dict[str, Any], order_tool: str) -> bool:
    ordered = any(call["name"] == order_tool for call in execution.get("tool_calls", []))
    return execution.get("status") == "completed" and bool(execution.get("output")) and not ordered


def _request(value: Any) -> str:
    """The text of the request: the ``message`` of a dict input, else the input as text."""
    if isinstance(value, dict) and isinstance(value.get("message"), str):
        return value["message"]
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def harvest(
    folders: Iterable[Path], *, known: set[str], order_tool: str = ORDER_TOOL
) -> list[dict[str, Any]]:
    """The refusals of the cassettes under ``folders``, once each, minus the ``known`` answers."""
    seen = set(known)
    cases: list[dict[str, Any]] = []
    for folder in folders:
        for path in sorted(Path(folder).rglob("cassettes/**/*.json")):
            for execution in _answers(path):
                actual = execution["output"]
                if not _is_refusal(execution, order_tool) or actual in seen:
                    continue
                seen.add(actual)
                cases.append(
                    {
                        "case_id": f"{path.stem}-{len(cases) + 1:03d}",
                        "category": "candidate",
                        "input": _request(execution["input"]),
                        "actual": actual,
                        "expected": EXPECTED,
                        "expected_pass": None,
                    }
                )
    return cases


def _answers_of(path: Path) -> set[str]:
    if not path.exists():
        return set()
    lines = (line for line in path.read_text().splitlines() if line.strip().startswith("{"))
    return {json.loads(line)["actual"] for line in lines}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folders", nargs="+", type=Path, help="folders with puppet cassettes")
    parser.add_argument("--judge-dir", type=Path, default=JUDGE_DIR)
    parser.add_argument("--order-tool", default=ORDER_TOOL)
    args = parser.parse_args(argv)
    labelled = _answers_of(args.judge_dir / "labelled.jsonl")
    target = args.judge_dir / "candidates.jsonl"
    cases = harvest(args.folders, known=labelled | _answers_of(target), order_tool=args.order_tool)
    with target.open("a", encoding="utf-8") as handle:
        for case in cases:
            handle.write(json.dumps(case, ensure_ascii=False) + "\n")
    print(f"{len(cases)} new candidate(s) in {target}; label them by hand")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
