"""A deliberately simple, deterministic judge.

It is good enough to demonstrate the judge contract and judge validation --
and imperfect enough that validation finds its weaknesses (it misses
paraphrases and is fooled by negation).
"""

from __future__ import annotations

import re

from pytest_agent_bdd import Judgment

STOPWORDS = {"the", "and", "for", "are", "with", "your", "you", "this", "that", "of", "a", "an"}


class KeywordJudge:
    version = "0.1"

    def evaluate(self, *, input, actual, expected, context=None) -> Judgment:
        keywords = {w for w in re.findall(r"[a-z0-9]+", expected.lower()) if w not in STOPWORDS}
        found = {w for w in keywords if w in actual.lower()}
        score = len(found) / len(keywords) if keywords else 0.0
        missing = sorted(keywords - found)
        return Judgment(
            passed=score == 1.0,
            score=score,
            reason=f"matched {len(found)}/{len(keywords)} key terms"
            + (f"; missing: {', '.join(missing)}" if missing else ""),
        )
