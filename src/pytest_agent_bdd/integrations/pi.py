"""Pi integration (first-party, needs no extra: only the ``pi`` program).

Pi is a command-line agent, so the adapter does not wrap a Python object. It runs ``pi --mode json``
once per scenario and normalizes the JSONL event stream: tool calls are the ``tool_execution_*``
events paired by ``toolCallId``, the output is the text of the last assistant message, and usage
and cost are summed over the assistant messages.

The ``agent_under_test`` fixture returns a :class:`PiAgent`, or a function without arguments that
builds one. Pi has no sandbox: its tools run with the permissions of the test process.

Limitations: streamed deltas, reasoning blocks and the system prompt are not part of the trace, and
a conversation spanning several prompts is out of scope (one process runs one prompt).
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..models import COMPLETED, FAILED, AgentExecution, ToolCall
from ._dependencies import MissingIntegrationError

INSTALL_HINT = "npm install -g --ignore-scripts @earendil-works/pi-coding-agent"
FAILING_STOP_REASONS = ("error", "aborted", "length")
STDERR_TAIL = 800


class PiRunError(Exception):
    """A Pi run that did not complete: the reason is the message."""


@dataclass
class PiAgent:
    """Describes how to run Pi for a scenario. ``cwd`` is where Pi runs its tools."""

    cwd: str | Path
    provider: str | None = None
    model: str | None = None
    thinking: str | None = None
    tools: list[str] | None = None
    skills: list[str | Path] = field(default_factory=list)
    extensions: list[str | Path] = field(default_factory=list)
    system_prompt: str | None = None
    append_system_prompt: str | None = None
    agent_dir: str | Path | None = None
    approve: bool = False
    env: dict[str, str] = field(default_factory=dict)
    executable: str = "pi"
    timeout_s: float = 300.0
    extra_args: list[str] = field(default_factory=list)


def build_command(agent: PiAgent, executable: str, prompt: str) -> list[str]:
    """The command line of one run. It does no I/O."""
    command = [executable, "--mode", "json", "--no-session", "--offline"]
    command.append("--approve" if agent.approve else "--no-approve")
    options = [
        ("--provider", agent.provider),
        ("--model", agent.model),
        ("--thinking", agent.thinking),
        ("--system-prompt", agent.system_prompt),
        ("--append-system-prompt", agent.append_system_prompt),
        ("--agent-dir", agent.agent_dir),
    ]
    for flag, value in options:
        if value is not None:
            command += [flag, str(value)]
    if agent.tools is not None:
        command += ["--tools", ",".join(agent.tools)]
    for skill in agent.skills:
        command += ["--skill", str(skill)]
    for extension in agent.extensions:
        command += ["--extension", str(extension)]
    return [*command, *agent.extra_args, "--", prompt]


def read_records(raw: bytes) -> tuple[list[dict[str, Any]], str | None]:
    """Split the stream on LF only and decode each record.

    ``str.splitlines()`` also splits on U+2028 and U+2029, which are valid inside JSON strings,
    so the bytes are split first. Returns the records read and a problem, if any.
    """
    records: list[dict[str, Any]] = []
    for number, line in enumerate(raw.split(b"\n"), start=1):
        line = line.removesuffix(b"\r")
        if not line.strip():
            continue
        try:
            record = json.loads(line.decode("utf-8"))
        except ValueError:
            return records, f"record {number} of the Pi event stream is not valid JSON"
        if not isinstance(record, dict):
            return records, f"record {number} of the Pi event stream is not a JSON object"
        records.append(record)
    return records, None


@dataclass
class ParsedRun:
    output: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    trace: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    settled: bool = False
    aborted: bool = False
    problem: str | None = None


def parse_events(records: list[dict[str, Any]]) -> ParsedRun:
    """Normalize Pi session events. Only message_end values are trusted, never the deltas."""
    run = ParsedRun()
    run.trace.append(_event("run_started"))
    started: dict[str, tuple[str, dict[str, Any]]] = {}
    order: list[str] = []
    finished: dict[str, ToolCall] = {}
    usage = {"input": 0, "output": 0, "total": 0}
    cost = 0.0
    requests = 0
    last: dict[str, Any] | None = None
    for record in records:
        kind = record.get("type")
        if kind == "tool_execution_start":
            call_id = str(record.get("toolCallId"))
            arguments = record.get("args")
            name = str(record.get("toolName", "unknown"))
            started[call_id] = (name, arguments if isinstance(arguments, dict) else {})
            order.append(call_id)
            run.trace.append(_event("tool_call", tool=name, arguments=started[call_id][1]))
        elif kind == "tool_execution_end":
            call_id = str(record.get("toolCallId"))
            name, arguments = started.get(call_id, (str(record.get("toolName", "unknown")), {}))
            if call_id not in started:
                order.append(call_id)
            finished[call_id] = _finished_call(name, arguments, record)
            run.trace.append(
                _event("tool_output", call_id=call_id, error=bool(record.get("isError")))
            )
        elif kind == "message_end":
            message = record.get("message") or {}
            role = message.get("role")
            if role == "assistant":
                last = message
                requests += 1
                _add_usage(usage, message.get("usage"))
                cost += _cost(message.get("usage"))
                run.trace.append(_event("message", stop_reason=message.get("stopReason")))
            elif role == "toolResult":
                _add_usage(usage, message.get("usage"))
                cost += _cost(message.get("usage"))
        elif kind == "auto_retry_start":
            run.trace.append(
                _event("retry", attempt=record.get("attempt"), error=record.get("errorMessage"))
            )
        elif kind == "compaction_start":
            run.trace.append(_event("compaction", reason=record.get("reason")))
        elif kind == "agent_settled":
            run.settled = True
            run.aborted = bool(record.get("aborted"))
    run.tool_calls = [finished.get(i) or _unfinished(i, started) for i in order]
    run.output = _text(last) if last is not None else None
    run.metadata["usage"] = {
        "requests": requests,
        "input_tokens": usage["input"],
        "output_tokens": usage["output"],
        "total_tokens": usage["total"],
    }
    if cost > 0:
        run.metadata["cost_usd"] = cost
    run.problem = _problem(run, last)
    return run


def _problem(run: ParsedRun, last: dict[str, Any] | None) -> str | None:
    if last is not None and last.get("stopReason") in FAILING_STOP_REASONS:
        reason = last["stopReason"]
        detail = last.get("errorMessage")
        if reason == "length":
            return "the answer was cut off at the output token limit"
        return f"the last model response ended with {reason}" + (f": {detail}" if detail else "")
    if run.settled and run.aborted:
        return "the run was aborted"
    if not run.settled:
        return "the Pi event stream ended without an agent_settled event"
    return None


def _finished_call(name: str, arguments: dict[str, Any], record: dict[str, Any]) -> ToolCall:
    result = record.get("result") or {}
    blocks = result.get("content") or []
    texts = [b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text"]
    value: Any = "".join(texts) if texts or not blocks else blocks
    if record.get("isError"):
        return ToolCall(name, arguments, None, str(value))
    return ToolCall(name, arguments, value)


def _unfinished(call_id: str, started: dict[str, tuple[str, dict[str, Any]]]) -> ToolCall:
    name, arguments = started[call_id]
    return ToolCall(name, arguments)


def _text(message: dict[str, Any]) -> str:
    blocks = message.get("content") or []
    texts = [b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text"]
    return "".join(texts)


def _add_usage(total: dict[str, int], usage: Any) -> None:
    if isinstance(usage, dict):
        total["input"] += int(usage.get("input") or 0)
        total["output"] += int(usage.get("output") or 0)
        total["total"] += int(usage.get("totalTokens") or 0)


def _cost(usage: Any) -> float:
    cost = usage.get("cost") if isinstance(usage, dict) else None
    return float(cost.get("total") or 0) if isinstance(cost, dict) else 0.0


def _event(kind: str, **data: Any) -> dict[str, Any]:
    return {"event": kind, "t": time.monotonic(), **data}


def _prompt(input: Any) -> str:
    """Scenario steps give a dict with a ``message``; Pi takes the prompt as text."""
    if isinstance(input, dict):
        return str(input["message"]) if "message" in input else json.dumps(input, default=str)
    return input if isinstance(input, str) else json.dumps(input, default=str)


class PiAdapter:
    """Run Pi once and normalize its JSON event stream.

    ``agent`` is a :class:`PiAgent` or a callable without arguments that returns one.
    """

    def __init__(self, agent: Any) -> None:
        self.agent = agent

    def run(self, input: Any) -> AgentExecution:
        agent = self.agent if isinstance(self.agent, PiAgent) else self.agent()
        executable = shutil.which(agent.executable)
        if executable is None:
            raise MissingIntegrationError(
                f"This integration requires the '{agent.executable}' program. "
                f"Install it with: {INSTALL_HINT}"
            )
        cwd = Path(agent.cwd)
        if not cwd.is_dir():
            raise ValueError(f"PiAgent.cwd is not an existing folder: {cwd}")
        command = build_command(agent, executable, _prompt(input))
        stdout, stderr, problem = _execute(command, agent, cwd)
        records, stream_problem = read_records(stdout)
        run = parse_events(records)
        problem = problem or stream_problem or run.problem
        status, error = COMPLETED, None
        if problem:
            status, error = FAILED, PiRunError(_with_stderr(problem, stderr))
        run.trace.append(_event("run_finished", status=status))
        return AgentExecution(
            input=input,
            output=run.output,
            tool_calls=run.tool_calls,
            trace=run.trace,
            status=status,
            error=error,
            metadata=run.metadata,
        )


def _execute(command: list[str], agent: PiAgent, cwd: Path) -> tuple[bytes, bytes, str | None]:
    """Run Pi and return stdout, stderr and a problem (timeout or non-zero exit)."""
    process = subprocess.Popen(
        command,
        cwd=cwd,
        env={**os.environ, **agent.env},
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    try:
        stdout, stderr = process.communicate(timeout=agent.timeout_s)
    except subprocess.TimeoutExpired:
        _kill(process)
        stdout, stderr = process.communicate()
        return stdout, stderr, f"Pi did not finish within {agent.timeout_s:g} seconds"
    if process.returncode != 0:
        return stdout, stderr, f"Pi exited with status {process.returncode}"
    return stdout, stderr, None


def _kill(process: subprocess.Popen[bytes]) -> None:
    """Kill Pi and the processes its tools started."""
    if hasattr(os, "killpg"):
        try:
            os.killpg(os.getpgid(process.pid), signal.SIGKILL)
        except ProcessLookupError:
            pass
    else:  # pragma: no cover - Windows
        process.kill()


def _with_stderr(problem: str, stderr: bytes) -> str:
    tail = stderr.decode("utf-8", "replace").strip()[-STDERR_TAIL:]
    return f"{problem}. stderr: {tail}" if tail else problem
