# Coverage fixture

A small spec with one gap of each kind, read by `tests/test_spec_coverage.py`:

| Requirement or tag | Expected verdict |
| --- | --- |
| `FR-001` | covered by a scenario tag in `order-status.feature` |
| `FR-002` | covered by a feature tag in `unknown-orders.feature`, inherited through a `Rule:` |
| `FR-003` | uncovered: no scenario carries the tag |
| `FR-004` | awaiting clarification: its definition carries `[NEEDS CLARIFICATION]` |
| `@FR-009` | orphan: the spec defines no such requirement |
