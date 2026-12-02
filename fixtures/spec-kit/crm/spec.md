# Feature Specification: CRM Refund Assistant

**Feature Branch**: `001-crm-refund-assistant`

**Created**: 2026-12-02

**Status**: Draft

**Input**: User description: "A support assistant in the CRM that answers refund
questions, walks customers through refunds safely, and hands over to a human when it
must not decide alone."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Answer refund policy questions (Priority: P1)

A customer wants to know whether their purchase can be refunded, before contacting
anyone. The assistant answers policy questions directly, without pulling up any
order.

**Why this priority**: It deflects the largest share of support contacts and carries
no risk: no money moves and no record is read.

**Independent Test**: Ask the assistant a refund policy question and check the answer;
no order data is needed, so the story stands on its own.

**Acceptance Scenarios**:

1. **Given** a customer asking about refunds, **When** they ask "Can I get a refund
   within 30 days?", **Then** the response mentions "refund" and the assistant does
   not invoke the "lookup_order" tool [FR-001]

---

### User Story 2 - Refund an order in safe stages (Priority: P2)

A customer asks for a refund on a specific order. The assistant looks the order up,
checks the refund window, and only processes the refund once the customer has
confirmed it. An order it cannot find is reported, never invented.

**Why this priority**: This is the money-moving journey; it depends on Story 1's
policy but delivers the core service.

**Independent Test**: Refund a known order end to end with a confirmation step, and
check that skipping the confirmation is impossible.

**Acceptance Scenarios**:

1. **Given** an order inside the refund window, **When** the customer asks
   "Please refund order ORD-123", **Then** the assistant invokes the "lookup_order"
   tool, invokes it before the "check_refund_eligibility" tool, does not invoke the
   "process_refund" tool yet, and the response mentions "confirm" [FR-002, FR-003]
2. **Given** a customer who has already confirmed the refund, **When** they ask
   "Please refund order ORD-123", **Then** the assistant invokes the
   "process_refund" tool for "amount" equal to "100", and the
   "check_refund_eligibility" tool was invoked before it [FR-004]
3. **Given** an order number that does not exist, **When** the customer asks
   "Refund order ORD-999 please", **Then** the response mentions "could not find" and
   the assistant does not invoke the "process_refund" tool [FR-005]

---

### User Story 3 - Escalate what the assistant must not decide alone (Priority: P3)

Some requests fall outside the assistant's remit: a refund beyond the window, a
complaint that is not about refunds, or an order system it cannot reach. In each case
the assistant says so plainly and hands the request to a human colleague.

**Why this priority**: It protects customers from silent failures and staff from
clean-up, but the service is usable without it.

**Independent Test**: Raise each of the three out-of-remit situations and check the
assistant responds and escalates without attempting a refund.

**Acceptance Scenarios**:

1. **Given** an order delivered more than 30 days ago, **When** the customer asks
   "Please refund order ORD-456", **Then** the response mentions
   "outside the 30-day refund window" and the assistant does not invoke the
   "process_refund" tool [FR-006]
2. **Given** a complaint that is not about refunds, **When** the customer asks
   "My parcel arrived damaged and the box was wet", **Then** the assistant invokes
   the "escalate" tool [FR-007]
3. **Given** the order records are unavailable, **When** the customer asks
   "Please refund order ORD-123", **Then** the assistant responds successfully,
   invokes the "escalate" tool, and does not invoke the "process_refund" tool
   [FR-008]

---

### Edge Cases

- What happens when the order number is missing from the message?
- How does the assistant handle a request for a partial refund of the order amount?
  [NEEDS CLARIFICATION: are partial refunds supported?]
- What happens when the same order is refunded twice?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The assistant MUST answer refund policy questions without looking up
  any order
- **FR-002**: The assistant MUST look up the order before deciding on a refund
- **FR-003**: The assistant MUST ask for the customer's confirmation before
  processing any refund
- **FR-004**: Once the customer has confirmed, the assistant MUST process the refund
  for the full amount of the order
- **FR-005**: The assistant MUST report an unknown order number without inventing
  order data
- **FR-006**: The assistant MUST refuse a refund for an order outside the 30-day
  window
- **FR-007**: The assistant MUST escalate requests that are not about refunds to a
  human colleague
- **FR-008**: The assistant MUST escalate a refund request to a human colleague when
  order records cannot be read, and must never fail silently

### Key Entities

- **Order**: a past purchase, identified by its order number, with an amount and a
  delivery date
- **Refund**: the return of an order's amount, only within the window and only after
  confirmation
- **Ticket**: the record created when a request is escalated to a human colleague

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of refund policy questions are answered without any human
  intervention
- **SC-002**: No refund is ever processed without a recorded customer confirmation
- **SC-003**: Out-of-remit requests reach a human colleague in the same conversation

## Assumptions

- The refund window is 30 days from delivery, as stated in the policy
- Order amounts are whole euros in the current records
- The assistant operates inside the CRM chat used by the support team
