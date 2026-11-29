class FlakyAgent:
    """Deterministic agent that fails on every ``period``-th call (3rd, 6th, ...)."""

    def __init__(self, period: int = 3) -> None:
        self.period = period
        self.calls = 0

    def __call__(self, input, tools):
        self.calls += 1
        if self.calls % self.period == 0:
            raise RuntimeError(f"simulated failure on call {self.calls}")
        tools.record("check_refund_eligibility", result=True)
        return "Eligible, please confirm the refund."
