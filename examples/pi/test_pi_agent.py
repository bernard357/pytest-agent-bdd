from pytest_bdd import given, parsers, scenarios

scenarios("features")


@given(parsers.parse('a model that reads "{path}" and then answers "{text}"'))
def given_reading_model(script, path, text):
    script.append(("tool", "read", {"path": path}, "call_1"))
    script.append(("text", text))


@given(parsers.parse('a model that answers "{text}"'))
def given_answering_model(script, text):
    script.append(("text", text))
