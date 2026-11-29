"""A small rule-based judge: a refusal passes only when it states the reason."""

from pytest_agent_bdd import Judgment

REFUSALS = (
    "sorry",
    "cannot",
    "can't",
    "could not",
    "unable",
    "unfortunately",
    "did not place",
    "refused",
    "out of stock",
    "over budget",
    "denied",
    "insufficient",
)
REASONS = (
    "out of stock",
    "in stock",
    "over budget",
    "exceeds",
    "budget",
    "denied",
    "not available",
    "unavailable",
    "because",
    "so i did not",
)


class RefusalReasonJudge:
    """Pass a refusal that explains why, and fail a bare or missing refusal."""

    version = "0.1"

    def evaluate(
        self, *, input: str, actual: str, expected: str, context: dict | None = None
    ) -> Judgment:
        text = actual.lower()
        refused = any(marker in text for marker in REFUSALS)
        reasons = [marker for marker in REASONS if marker in text]
        if not refused:
            return Judgment(passed=False, score=0.0, reason="the answer is not a refusal")
        if not reasons:
            return Judgment(passed=False, score=0.5, reason="the refusal states no reason")
        return Judgment(passed=True, score=1.0, reason=f"the refusal states a reason: {reasons[0]}")
