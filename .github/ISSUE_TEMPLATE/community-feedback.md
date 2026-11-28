---
name: Community feedback request
about: Reach out to a community member to survey whether pytest-agent-bdd solves a real problem. One issue per person.
title: "Extending pytest-agent-bdd to agentic systems — feedback from a pytest-bdd contributor"
labels: feedback, community
assignees: ''
---

Hi @[github-username],

[Personalised opening line — one sentence referencing their specific contribution or role.]

I've been building agentic systems in Python and kept running into the same gap:
when an agent changes — prompt rewritten, model swapped, tool renamed — there's
no standard way to catch behavioral regressions before production. Teams solve
this by hand, every time, with bespoke scripts.

I built pytest-agent-bdd to close that gap: Gherkin feature files as executable
behavioral contracts for agents, running in CI alongside existing pytest tests.
If you already use pytest-bdd, you're 80% of the way there.

```bash
pip install pytest-agent-bdd
```

https://github.com/bernard357/pytest-agent-bdd

I'm at the survey stage — not asking anyone to adopt anything today. A few
questions I'm genuinely trying to answer:

- Does this match a problem you've actually hit when testing agents?
- Is Gherkin the right interface for this, or is there a better format?
- What would stop you from adding this to your CI pipeline?

Honest reactions welcome, including "this doesn't solve anything I need."
I'm also looking for early contributors — framework adapters, step templates,
API feedback — if that's of interest.
