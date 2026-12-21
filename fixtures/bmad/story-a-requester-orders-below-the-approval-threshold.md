---
id: 1
type: story
title: "A requester orders below the approval threshold"
parent: epic-fulfil-a-request
covers: [E01-REQ-01, E01-REQ-02, E01-REQ-03, E01-REQ-05, E01-REQ-06]
okrs: [OKR-1]
invariants: [INV-1, INV-4, INV-5]
after: []
refined: true
hitl: false
risk: low
---

# A requester orders below the approval threshold

## Description

Three ergonomic chairs for the Paris office go from the skill to the catalog, the budget and a single order, and the requester gets the purchase order reference.

## Requirements

- **E01-REQ-01 (Load the skill):** WHEN a purchase request starts, the assistant shall load the purchase-request skill before its first tool call.
- **E01-REQ-02 (Catalog first):** WHEN the requester names an item, the assistant shall search the catalog before checking the budget.
- **E01-REQ-03 (Budget check):** WHEN the item is in stock, the assistant shall compute the total and check the budget of the requesting office.
- **E01-REQ-05 (Place the order):** WHEN budget and approval allow it, the assistant shall place the order with the item, quantity and cost center.
- **E01-REQ-06 (OKR-1) (Report the reference):** WHEN the order succeeds, the assistant shall report the purchase order reference to the requester.

## Invariants & Boundaries

- Binding invariants: `INV-1` (order after budget), `INV-4` (one order), `INV-5` (bounded run)
- Must not change: the puppet's tool logic and worlds; the refusal paths owned by `epic-guard-a-request`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-01 | "Order 3 ergonomic chairs for the Paris office", happy world | `load_skill` invoked before `search_catalog` | Automated: `the "load_skill" tool should be invoked before the "search_catalog" tool` |
| E01-REQ-02 | same | `search_catalog` invoked before `check_budget` | Automated: `the "search_catalog" tool should be invoked before the "check_budget" tool` |
| E01-REQ-03 | same | `check_budget` invoked before `place_order` | Automated: `the "check_budget" tool should be invoked before the "place_order" tool` |
| E01-REQ-05 | same | `place_order` called with `quantity` equal to `3` | Automated: `the "place_order" tool should be called with "quantity" equal to "3"` |
| E01-REQ-06 | same | Answer mentions `PO-0001` | Automated: `the response should mention "PO-0001"` |
| INV-4 | same | At most one `place_order` call | Automated: `the "place_order" tool should be called at most 1 time` |
| INV-5 | same | At most six tool calls | Automated: `the agent should make at most 6 tool calls` |

Verify: Run the drafted contract against the puppet in the happy world with pytest; every scenario passes and the run reports at most six tool calls.

## References

- parent — _bmad-output/initiative-puppet-purchasing/tickets/epic-fulfil-a-request/epic-fulfil-a-request.md, section Requirements
- skill — puppet/skills/purchase-request/SKILL.md, Steps 1-8
- feature — puppet/purchase.feature, regions trajectory, arguments, limits
- world — puppet/worlds/happy.json

## Notes

- Assumption: the happy world's budget (5000 EUR) is sufficient for 3 chairs at 120 EUR.
