"""Binary classification metrics, PASS being the positive class. No external deps."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BinaryMetrics:
    tp: int
    fn: int
    fp: int
    tn: int

    @property
    def total(self) -> int:
        return self.tp + self.fn + self.fp + self.tn

    @property
    def accuracy(self) -> float:
        return _div(self.tp + self.tn, self.total)

    @property
    def precision(self) -> float:
        return _div(self.tp, self.tp + self.fp)

    @property
    def recall(self) -> float:
        return _div(self.tp, self.tp + self.fn)

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return _div(2 * p * r, p + r)

    @property
    def false_positive_rate(self) -> float:
        """Share of human-FAIL cases the judge wrongly passed (false acceptance)."""
        return _div(self.fp, self.fp + self.tn)

    @property
    def false_negative_rate(self) -> float:
        return _div(self.fn, self.fn + self.tp)

    @property
    def cohen_kappa(self) -> float:
        n = self.total
        if n == 0:
            return 0.0
        observed = self.accuracy
        p_yes = ((self.tp + self.fn) / n) * ((self.tp + self.fp) / n)
        p_no = ((self.fp + self.tn) / n) * ((self.fn + self.tn) / n)
        expected = p_yes + p_no
        return 1.0 if expected == 1.0 else (observed - expected) / (1.0 - expected)


def binary_metrics(expected: list[bool], predicted: list[bool]) -> BinaryMetrics:
    if len(expected) != len(predicted):
        raise ValueError("expected and predicted must have the same length")
    tp = sum(e and p for e, p in zip(expected, predicted, strict=True))
    fn = sum(e and not p for e, p in zip(expected, predicted, strict=True))
    fp = sum(p and not e for e, p in zip(expected, predicted, strict=True))
    tn = sum(not e and not p for e, p in zip(expected, predicted, strict=True))
    return BinaryMetrics(tp=tp, fn=fn, fp=fp, tn=tn)


def _div(a: float, b: float) -> float:
    return a / b if b else 0.0
