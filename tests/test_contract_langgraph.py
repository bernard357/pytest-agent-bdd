"""The adapter contract applied to LangGraphAdapter, with a deterministic fake graph."""

from types import SimpleNamespace

import pytest

pytest.importorskip("langgraph.graph")

from pytest_agent_bdd import AdapterContract  # noqa: E402
from pytest_agent_bdd.integrations.langgraph import LangGraphAdapter  # noqa: E402


class FakeGraph:
    """Stands in for a compiled graph: same stream() protocol, no model, no API key."""

    def stream(self, payload, stream_mode=None):
        text = payload["messages"][0][1]
        if text == "fail":
            raise RuntimeError("node crashed")
        history = [SimpleNamespace(content=text)]
        if text == "tools":
            calls = [
                {"name": "lookup_order", "args": {"order_id": "ORD-1"}, "id": "c1"},
                {"name": "process_refund", "args": {"order_id": "ORD-1"}, "id": "c2"},
            ]
            requested = SimpleNamespace(content="", tool_calls=calls)
            replies = [
                SimpleNamespace(content="found", tool_call_id="c1", status="success"),
                SimpleNamespace(content="done", tool_call_id="c2", status="success"),
            ]
            yield "updates", {"agent": {"messages": [requested]}}
            yield "updates", {"tools": {"messages": replies}}
            history += [requested, *replies]
        answer = SimpleNamespace(content="ok")
        yield "updates", {"agent": {"messages": [answer]}}
        yield "values", {"messages": [*history, answer]}


class TestLangGraphAdapterContract(AdapterContract):
    @pytest.fixture
    def adapter(self):
        return LangGraphAdapter(FakeGraph())

    @pytest.fixture
    def succeeding_input(self):
        return "hello"

    @pytest.fixture
    def failing_input(self):
        return "fail"

    @pytest.fixture
    def tool_calling_input(self):
        return "tools"
