# Check a coding agent through its tool calls

I want to check what a coding agent does in a working folder: which files it reads and which tools it uses, before it answers.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. Tool steps check which tools the agent called and with which arguments. Pi is a coding agent that an adapter runs for the steps. See the [Gherkin workbook](../gherkin-workbook.md) for the format and [Getting started](../getting-started.md) for a first test.

## The scenarios

<<< @/../examples/pi/features/pi_agent.feature{gherkin}

The agent is Pi, a command-line coding agent. The adapter runs the `pi` program and reads its event stream. The steps check the tool calls found in that stream, not the text of the answer alone.

## The setup

Each scenario runs in a throwaway working folder that holds `notes.txt`. The example plays a scripted model, so the run is deterministic. With a real model, drop the scripted server and name your provider and model.

<<< @/../examples/pi/conftest.py{python}

The Given steps write the turns that the scripted model will play.

<<< @/../examples/pi/test_pi_agent.py{python}

## Run it

Install Pi first (`npm install -g --ignore-scripts @earendil-works/pi-coding-agent`), or set `PI_EXECUTABLE` to its path. Without it, the example is not collected.

```shell
$ pytest examples/pi
```

## What a failure looks like

I could not run the real `pi` program here. I replayed a recorded stream in which the agent answered without reading, using the fake `pi` script of the test suite, and ran "Read a file before answering".

```text
    pytest_agent_bdd.assertions.AgentBehaviorError: Expected tool 'read' to be called, but it was not.

    --- agent execution ---
    status: completed
    input: {"message": "When is the launch? Look in notes.txt"}
    output: Hello from Pi.
    tool calls: (none)
    trace (first 3 of 3):
      - {"event": "run_started", "t": 761250.730084458}
      - {"event": "message", "t": 761250.730100083, "stop_reason": "stop"}
      - {"event": "run_finished", "t": 761250.730114958, "status": "completed"}
```

## Next

- [Writing an adapter](../guides/adapters.md) describes the Pi options in full.
