# Import report — nightly replay digest

**Run**: 2026-12-02, on `fixtures/spec-kit/backlog/` (contract fixture for the importer).

**Sources in scope**: two GitHub issue bodies and one documentation page.

## Sources ingested

| Source | Spec(s) | Note |
| --- | --- | --- |
| `issues/41-closed.md` | `specs/012-nightly-replay-digest/spec.md` | Closed, but DoD item "Add a link to the failing cassette" is unchecked — carried to `[NEEDS CLARIFICATION]`, not guessed |
| `issues/42-open-shipped.md` | `specs/012-nightly-replay-digest/spec.md` | Open but shipped on `main` — a closed-only filter would have dropped it |
| `documentation-page.md` | `specs/012-nightly-replay-digest/spec.md` | Documentation page; the stale `docs/` path is quoted but written as `documentation/` in the draft |

## Features drafted

| Spec | Title | Sources |
| --- | --- | --- |
| `specs/012-nightly-replay-digest/spec.md` | Nightly replay digest | #41, #42, `documentation-page.md` |

## Skipped sources

| Source / area | Reason |
| --- | --- |
| `issues/42-open-shipped.md` → "Release checklist" | Suite layout and workflow file paths, not agent behaviour — no scenario to quote |

## What the sweep got wrong or could not resolve

- Closed does not mean finished: #41's unchecked cassette-link item is recorded as `[NEEDS CLARIFICATION]` instead of being treated as a requirement.
- Open does not mean unfinished: #42's shipped intent is quoted even though the issue is open.
- Stale paths: the doc page cites `docs/guides/record-replay.md`; the draft uses `documentation/guides/record-replay.md`.
- Structure-only content: #42's release checklist is skipped with the reason above.
