"""The harvesting script turns the refusals of puppet cassettes into unlabelled judge cases."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "harvest_judge_cases.py"


@pytest.fixture(scope="module")
def harvest():
    spec = importlib.util.spec_from_file_location("harvest_judge_cases", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _execution(output: str, *, tools: tuple[str, ...] = (), status: str = "completed") -> dict:
    return {
        "input": {"message": "Order 3 ergonomic chairs"},
        "output": output,
        "tool_calls": [{"name": n, "arguments": {}, "result": None, "error": None} for n in tools],
        "status": status,
    }


def _cassette(directory: Path, name: str, *executions: dict) -> None:
    entries = [{"key": f"k{i}", "execution": e} for i, e in enumerate(executions)]
    path = directory / "cassettes" / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": 2, "executions": entries, "judgments": []}))


def test_only_refusals_are_extracted(harvest, tmp_path):
    _cassette(
        tmp_path,
        "failures",
        _execution("Sorry, out of stock.", tools=("check_stock",)),
        _execution("Order PO-1 placed.", tools=("check_stock", "place_order")),
        _execution("", status="failed"),
    )
    cases = harvest.harvest([tmp_path], known=set())
    assert [c["actual"] for c in cases] == ["Sorry, out of stock."]


def test_a_harvested_case_is_unlabelled(harvest, tmp_path):
    _cassette(tmp_path, "failures", _execution("Sorry, out of stock."))
    (case,) = harvest.harvest([tmp_path], known=set())
    assert case["expected_pass"] is None
    assert case["input"] == "Order 3 ergonomic chairs"
    assert case["expected"] == "the reason of the refusal"
    assert case["case_id"].startswith("failures-")


def test_known_and_repeated_answers_are_skipped(harvest, tmp_path):
    _cassette(
        tmp_path,
        "failures",
        _execution("Sorry, out of stock."),
        _execution("Sorry, out of stock."),
        _execution("Sorry, over budget."),
    )
    cases = harvest.harvest([tmp_path], known={"Sorry, over budget."})
    assert [c["actual"] for c in cases] == ["Sorry, out of stock."]


def test_main_writes_candidates_and_never_touches_labelled(harvest, tmp_path):
    _cassette(tmp_path, "failures", _execution("Sorry, out of stock."))
    judge_dir = tmp_path / "judge"
    judge_dir.mkdir()
    labelled = judge_dir / "labelled.jsonl"
    labelled.write_text('{"actual": "Sorry, over budget.", "expected_pass": true}\n')
    before = labelled.read_text()
    assert harvest.main([str(tmp_path), "--judge-dir", str(judge_dir)]) == 0
    written = [
        json.loads(line) for line in (judge_dir / "candidates.jsonl").read_text().splitlines()
    ]
    assert [c["actual"] for c in written] == ["Sorry, out of stock."]
    assert labelled.read_text() == before
