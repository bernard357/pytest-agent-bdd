import langgraph_graphs
from pytest_bdd import given, parsers, scenarios

scenarios("features")


@given(parsers.parse('the "{name}" graph'))
def given_graph(agent, name):
    agent.graph = getattr(langgraph_graphs, f"{name}_graph")()
