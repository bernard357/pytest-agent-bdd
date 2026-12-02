# Feature Specification: Nightly replay digest

**Feature Branch**: `012-nightly-replay-digest`

**Created**: 2026-12-02

**Status**: Draft

**Input**: Existing intent in `documentation-page.md`, `issues/41-closed.md` and
`issues/42-open-shipped.md` (fixture sources).

**Sources**: #41 (closed), #42 (open but shipped on `main`), `documentation-page.md`

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish a nightly replay digest (Priority: P1)

A maintainer wants one message each morning that says whether the offline replays passed.
The job posts a digest to the team channel with the pass count, the fail count and the
frameworks involved. It quotes the counts from the nightly run and never guesses an outcome.

**Why this priority**: Without the digest the team only learns about a broken replay when
someone opens CI; the sources agree this is the first thing the job must do (#41, doc page).

**Independent Test**: Feed the job one synthetic nightly run and read the message posted to
the team channel; no live agent run is needed.

**Acceptance Scenarios**:

1. **Given** a completed nightly replay of the agent tests, **When** the job publishes the digest, **Then** the response mentions "passing" and "failing" counts and the digest is posted to the team channel [FR-001] [FR-002]
2. **Given** a replay failure in one framework, **When** the digest is published, **Then** it names the framework and the failing scenario [FR-003]
3. **Given** a cassette holding customer data, **When** the digest is published, **Then** the digest does not include tool arguments [FR-005]

---

### User Story 2 - Group results by framework (Priority: P2)

The digest groups results by framework — pydantic-ai, langgraph, strands, openai-agents and
pi — and names the failing scenario inside each group. Issue #42 shipped this on `main`
while remaining open, so it is quoted as intent that exists, not as unfinished work.

**Why this priority**: The team reads the digest by framework; grouping is what makes the
message actionable (#42).

**Independent Test**: Feed the job failures in two frameworks and check that each failure
appears under its own framework heading.

**Acceptance Scenarios**:

1. **Given** failures in two frameworks, **When** the digest is published, **Then** each failure appears under its own framework heading and names its failing scenario [FR-004]

---

### Edge Cases

- A replay run with no failures: the digest reports zero failing scenarios rather than
  omitting the count (source: `issues/41-closed.md`).
- The digest would include tool arguments from a cassette: omit them, since cassettes can
  hold customer data (source: `documentation-page.md`).
- [NEEDS CLARIFICATION: #41 left "Add a link to the failing cassette" unchecked — should the digest link to the failing cassette?] — not drafted.
- The documentation page cites `docs/guides/record-replay.md`; the current path is
  `documentation/guides/record-replay.md`, quoted from the source but written correctly here.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The nightly job MUST post one digest to the team channel per replay run (#41)
- **FR-002**: The digest MUST state the passing and failing counts of the run (#41, doc page)
- **FR-003**: A failure MUST name its framework and its failing scenario (#41)
- **FR-004**: The digest MUST group results by framework and place each failure in its group (#42)
- **FR-005**: The digest MUST NOT include tool arguments from a cassette (doc page)
- **FR-006**: [NEEDS CLARIFICATION: #41 left "Add a link to the failing cassette" unchecked — should the digest link to the failing cassette?]

### Key Entities

- **Replay run**: one nightly execution of the agent tests against their cassettes
- **Digest**: the single message posted to the team channel after a replay run

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every nightly run produces one digest with both counts
- **SC-002**: No digest contains tool arguments from a cassette

## Assumptions

- The team channel is the destination agreed in #41; no other destination is drafted.
- The five framework names are quoted verbatim from #42.
