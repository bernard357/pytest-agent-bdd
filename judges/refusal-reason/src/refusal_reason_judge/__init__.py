"""The refusal-reason judge: a refusal passes only when it states the reason.

Two variants share one contract: a rule-based judge, the default, and a judge that calls an
LLM on Amazon Bedrock. ``build_judge`` is the one place that turns ``--judge-model`` into a judge.
"""

from typing import Any

from .bedrock import BedrockRefusalReasonJudge
from .rules import RefusalReasonJudge

JUDGE_MODELS = ("rules", "bedrock")


def build_judge(
    judge_model: str = "rules",
    *,
    bedrock_model_id: str | None = None,
    region_name: str | None = None,
    session: Any = None,
) -> RefusalReasonJudge | BedrockRefusalReasonJudge:
    """Build the judge chosen by ``--judge-model``: ``rules`` or ``bedrock``."""
    if judge_model == "rules":
        return RefusalReasonJudge()
    if judge_model == "bedrock":
        if not bedrock_model_id:
            raise ValueError("the bedrock judge needs a model id (JUDGE_BEDROCK_MODEL)")
        return BedrockRefusalReasonJudge(bedrock_model_id, region_name=region_name, session=session)
    raise ValueError(f"unknown judge model {judge_model!r}, expected one of {JUDGE_MODELS}")


__all__ = ["JUDGE_MODELS", "BedrockRefusalReasonJudge", "RefusalReasonJudge", "build_judge"]
