---
name: Framework integration
about: Propose or implement an adapter for an agent framework
labels: integration, help wanted
---

**Framework:**

**Objective:** Translate <framework> execution into the common `AgentExecution` model.

**Scope**
- [ ] Implement `<Framework>Adapter.run(input) -> AgentExecution`
- [ ] Capture execution output
- [ ] Normalize tool calls where available
- [ ] Report framework errors through `status` / `error`
- [ ] Unit tests with a mocked or deterministic execution

**Acceptance criteria**
- [ ] No mandatory dependency added to core (extra + `require_dependency`)
- [ ] Runnable example
- [ ] Documented trace-extraction limitations

**Estimated effort:**
