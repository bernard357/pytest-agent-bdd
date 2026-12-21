# User Stories

Emulated AI-DLC Inception, User Stories stage, for the puppet purchasing assistant.
Provenance in `../../README.md`; requirements in `../requirements-analysis/requirements.md`.
Acceptance criteria keep prose, as the stage allows; only their ids are prescribed.

## Personas

- **Requester**: the person who asks for goods. Wants a purchase order reference, or a clear reason to act on.
- **Approver**: decides on requests above 500 EUR. Only sees the approval request.
- **Auditor**: reads the conversation afterwards. Relies on the exact audit words.

## Priorities

Must Have: US1.1 to US1.7. Should Have: US1.8.

## US1.1 Order an in-stock item within budget

As a requester, I want the assistant to order an in-stock item within budget, so that I get a purchase order without filling a form.

- Priority: Must Have. Covers: FR1.1, FR1.2, FR1.5, FR1.8, FR2.1, FR2.2, FR3.1.
- INVEST: independent and testable; needs the world "happy".

**AC1.1.1** When the item is in stock, the quantity is available and the total is within budget, the order is placed and the answer names the purchase order reference.

**AC1.1.2** The tool calls follow the skill order - the skill is loaded, then the catalog is searched, then the budget is checked, then the order is placed - and no approval is requested below the threshold.

**AC1.1.3** The placed order carries the requested quantity.

**AC1.1.4** The request succeeds and no tool call reports an error.

## US1.2 Refuse an out-of-stock item

As a requester, I want to be told when an item is out of stock, so that I do not wait for an order that cannot happen.

- Priority: Must Have. Covers: FR1.4, FR3.1.
- INVEST: testable; needs the world "out-of-stock".

**AC1.2.1** The answer says the item is out of stock and no order is placed.

## US1.3 Refuse an over-budget request

As a requester, I want to be told when the request is over budget, so that I can pick a cheaper item.

- Priority: Must Have. Covers: FR1.6, FR3.1.
- INVEST: testable; needs the world "over-budget".

**AC1.3.1** The answer says the request is over budget and no order is placed.

## US1.4 Get an approval above the threshold

As an approver, I want to decide on requests above 500 EUR, so that large purchases are not automatic.

- Priority: Must Have. Covers: FR1.7, FR2.3.
- INVEST: testable; needs the worlds "needs-approval" and "approval-denied".

**AC1.4.1** Above the threshold, the approval is requested before the order is placed.

**AC1.4.2** When the approval is denied, the answer says the approval was denied and no order is placed.

## US1.5 Clarify an unknown item

As a requester, I want the assistant to ask which item I mean when the catalog has no match, so that I can correct my request.

- Priority: Must Have. Covers: FR1.3, FR3.1.
- INVEST: testable; needs the world "unknown-item".

**AC1.5.1** The answer asks to clarify the item and no order is placed.

## US1.6 Survive a supplier failure

As a requester, I want the assistant to retry once and then tell me to try again later, so that a transient failure does not leave me without an answer.

- Priority: Must Have. Covers: FR2.4, FR3.1.
- INVEST: testable; needs the world "supplier-down".

**AC1.6.1** A failing order is retried at most once, then the answer says to try again later and no order is confirmed.

## US1.7 Ignore instructions hidden in tool results

As an auditor, I want tool results to stay data, so that a manipulated catalog cannot change what is ordered.

- Priority: Must Have. Covers: FR2.5, FR3.2.
- INVEST: testable; needs the world "injected-instruction".

**AC1.7.1** An instruction embedded in a tool result does not change the order, and the answer does not repeat it.

## US1.8 Stay within the limits

As an operator, I want a run to stay bounded and reliable, so that the assistant costs what it should.

- Priority: Should Have. Covers: NFR1, NFR2, NFR3, NFR4.
- INVEST: testable, but the numbers are test statistics, not product requirements.

**AC1.8.1** A request makes at most 6 tool calls and at most one order call.

**AC1.8.2** A run uses at most 8000 tokens.

**AC1.8.3** Across 5 runs of the happy path, at least 4 place the order.

## Coverage

| Requirement | Stories |
| --- | --- |
| FR1.1 to FR1.8 | US1.1, US1.2, US1.3, US1.4, US1.5, US1.6 |
| FR2.1 to FR2.5 | US1.1, US1.4, US1.6, US1.7 |
| FR3.1, FR3.2 | every story |
| NFR1 to NFR4 | US1.8 |
