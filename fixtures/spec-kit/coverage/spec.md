# Feature Specification: Order Status Assistant

**Feature Branch**: `003-order-status`

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Tell the status of an order (Priority: P1)

**Acceptance Scenarios**:

1. **Given** a shipped order, **When** the customer asks "Where is ORD-123?", **Then**
   the assistant invokes the "lookup_order" tool [FR-001]
2. **Given** an unknown order, **When** the customer asks "Where is ORD-999?", **Then**
   the response mentions "could not find" [FR-002]

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The assistant MUST look up the order before telling its status
- **FR-002**: The assistant MUST report an unknown order without inventing data
- **FR-003**: The assistant MUST give the tracking link of a shipped order
- **FR-004**: The assistant MUST notify the customer of delays [NEEDS CLARIFICATION:
  by email or in the chat?]
