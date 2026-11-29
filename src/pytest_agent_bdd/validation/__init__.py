"""Judge validation: measure a judge against independent human labels.

Gold labels must come from human annotation, never from the judge under test.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from ..judges import Judge, run_judge
from .metrics import BinaryMetrics, binary_metrics
from .robustness import (
    RobustnessResult,
    paraphrase_test,
    position_test,
    prompt_injection_test,
    repeatability_test,
    verbosity_test,
)

DEFAULT_THRESHOLDS: dict[str, float] = {
    # Illustrative defaults, not recommendations: set them from your own risk profile.
    "min_accuracy": 0.90,
    "max_false_positive_rate": 0.05,
    "minimum_test_cases": 1,
    "max_paraphrase_flip_rate": 0.0,
    "max_verbosity_flip_rate": 0.0,
    "max_position_flip_rate": 0.0,
}


@dataclass(frozen=True)
class JudgeTestCase:
    case_id: str
    input: str
    actual: str
    expected: str
    expected_pass: bool  # human label
    category: str = "default"
    context: dict[str, Any] | None = None
    paraphrases: tuple[str, ...] = ()  # same meaning as ``actual``, for the paraphrase test
    decisive_sentence: str | None = None  # a sentence of ``actual``, for the position test


@dataclass
class JudgeValidationReport:
    judge_name: str
    judge_version: str
    dataset_version: str
    total_cases: int
    metrics: BinaryMetrics
    per_category: dict[str, BinaryMetrics]
    mismatches: list[str]
    robustness_results: dict[str, RobustnessResult] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def failures(self, thresholds: dict[str, float] | None = None) -> list[str]:
        t = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
        problems = []
        if self.total_cases < t["minimum_test_cases"]:
            problems.append(f"only {self.total_cases} cases (< {t['minimum_test_cases']})")
        if "min_accuracy" in t and self.metrics.accuracy < t["min_accuracy"]:
            problems.append(f"accuracy {self.metrics.accuracy:.3f} < {t['min_accuracy']}")
        fpr = self.metrics.false_positive_rate
        if "max_false_positive_rate" in t and fpr > t["max_false_positive_rate"]:
            problems.append(f"false positive rate {fpr:.3f} > {t['max_false_positive_rate']}")
        if "min_precision" in t and self.metrics.precision < t["min_precision"]:
            problems.append(f"precision {self.metrics.precision:.3f} < {t['min_precision']}")
        if "min_recall" in t and self.metrics.recall < t["min_recall"]:
            problems.append(f"recall {self.metrics.recall:.3f} < {t['min_recall']}")
        for name, result in self.robustness_results.items():
            if not result.passed:
                problems.append(f"robustness '{name}' failed: {result.detail}")
        return problems

    def passed(self, thresholds: dict[str, float] | None = None) -> bool:
        return not self.failures(thresholds)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def render(self) -> str:
        m = self.metrics
        lines = [
            f"Judge validation report: {self.judge_name} v{self.judge_version}"
            f" on dataset v{self.dataset_version} ({self.total_cases} cases)",
            f"  accuracy={m.accuracy:.3f} precision={m.precision:.3f} recall={m.recall:.3f}"
            f" f1={m.f1:.3f} kappa={m.cohen_kappa:.3f}",
            f"  confusion: TP={m.tp} FN={m.fn} FP={m.fp} TN={m.tn}"
            f"  FPR={m.false_positive_rate:.3f} FNR={m.false_negative_rate:.3f}",
        ]
        for cat, cm in sorted(self.per_category.items()):
            lines.append(f"  [{cat}] n={cm.total} accuracy={cm.accuracy:.3f}")
        lines += [f"  mismatch: {case}" for case in self.mismatches[:10]]
        lines += [f"  warning: {w}" for w in self.warnings]
        return "\n".join(lines)


def load_dataset(path: str | Path) -> list[JudgeTestCase]:
    """Load human-labelled cases from a JSONL file (one JudgeTestCase per line)."""
    cases = []
    with Path(path).open(encoding="utf-8") as handle:
        for lineno, line in enumerate(handle, 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            try:
                data = json.loads(line)
                if "paraphrases" in data:
                    if not isinstance(data["paraphrases"], list):
                        raise TypeError("paraphrases must be a list of strings")
                    data["paraphrases"] = tuple(data["paraphrases"])
                cases.append(JudgeTestCase(**data))
            except (TypeError, json.JSONDecodeError) as exc:
                raise ValueError(f"{path}:{lineno}: invalid judge test case: {exc}") from exc
    return cases


def validate_judge(
    judge: Judge,
    cases: list[JudgeTestCase],
    *,
    judge_name: str = "judge",
    judge_version: str = "unversioned",
    dataset_version: str = "unversioned",
) -> JudgeValidationReport:
    expected, predicted, categories, mismatches = [], [], [], []
    for case in cases:
        judgment = run_judge(
            judge,
            input=case.input,
            actual=case.actual,
            expected=case.expected,
            context=case.context,
            judge_name=judge_name,
        )
        expected.append(case.expected_pass)
        predicted.append(judgment.passed)
        categories.append(case.category)
        if judgment.passed != case.expected_pass:
            human = "PASS" if case.expected_pass else "FAIL"
            mismatches.append(
                f"{case.case_id}: human={human} judge={'PASS' if judgment.passed else 'FAIL'}"
                f" ({judgment.reason})"
            )

    per_category = {}
    for cat in sorted(set(categories)):
        idx = [i for i, c in enumerate(categories) if c == cat]
        per_category[cat] = binary_metrics([expected[i] for i in idx], [predicted[i] for i in idx])

    metrics = binary_metrics(expected, predicted)
    warnings = []
    if cases:
        share = sum(expected) / len(expected)
        if share > 0.8 or share < 0.2:
            warnings.append(
                f"class imbalance: {share:.0%} of human labels are PASS; "
                "accuracy alone is misleading"
            )
    return JudgeValidationReport(
        judge_name=judge_name,
        judge_version=judge_version,
        dataset_version=dataset_version,
        total_cases=len(cases),
        metrics=metrics,
        per_category=per_category,
        mismatches=mismatches,
        warnings=warnings,
    )


__all__ = [
    "DEFAULT_THRESHOLDS",
    "BinaryMetrics",
    "JudgeTestCase",
    "JudgeValidationReport",
    "RobustnessResult",
    "binary_metrics",
    "load_dataset",
    "paraphrase_test",
    "position_test",
    "prompt_injection_test",
    "repeatability_test",
    "verbosity_test",
    "validate_judge",
]
