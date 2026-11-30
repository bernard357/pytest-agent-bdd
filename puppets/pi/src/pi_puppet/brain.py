"""The scripted model of the puppet, served to Pi as an OpenAI-compatible endpoint.

Pi sends the whole conversation with every request, so the server keeps no state: it reads the
request and the tool results from the messages, asks ``decide`` for the next turn, and streams
it back as chat completion chunks. The real Pi runs, with the extension and its event stream.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from puppet_brain import Call, decide

PROVIDER = "scripted"
MODEL_ID = "scripted-puppet"

# Fixed usage of each scripted response, so that the token budget is checked offline too.
USAGE = {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120}


def _text(content: Any) -> str:
    """The text of a message: a string, or a list of content parts."""
    if isinstance(content, list):
        return "".join(p.get("text", "") for p in content if isinstance(p, dict))
    return str(content or "")


def _value(text: str) -> Any:
    try:
        return json.loads(text)
    except ValueError:
        return text


def history(messages: list[dict[str, Any]]) -> tuple[str, list[tuple[str, Any]], int, int]:
    """The request, the tool returns in order, the failed orders and the tool calls so far.

    OpenAI tool messages carry no error flag, so a ``place_order`` result without an order
    reference is a failed order: the extension sends the error text of the supplier instead.
    """
    prompt, returns, failed_orders = "", [], 0
    names: dict[str, str] = {}
    for message in messages:
        role = message.get("role")
        if role == "user" and not prompt:
            prompt = _text(message.get("content"))
        elif role == "assistant":
            for call in message.get("tool_calls") or []:
                names[call["id"]] = call["function"]["name"]
        elif role == "tool":
            name = names.get(message.get("tool_call_id", ""), "")
            value = _value(_text(message.get("content")))
            if name == "place_order" and not (
                isinstance(value, dict) and "order_reference" in value
            ):
                failed_orders += 1
            else:
                returns.append((name, value))
    return prompt, returns, failed_orders, len(names)


def respond(body: dict[str, Any]) -> list[dict[str, Any]]:
    """The chat completion chunks of the next turn."""
    prompt, returns, failed_orders, calls = history(body.get("messages") or [])
    turn = decide(prompt, returns, failed_orders)
    if isinstance(turn, Call):
        call = {
            "index": 0,
            "id": f"call-{calls + 1}",
            "type": "function",
            "function": {"name": turn.tool, "arguments": json.dumps(turn.arguments)},
        }
        delta, finish = {"role": "assistant", "tool_calls": [call]}, "tool_calls"
    else:
        delta, finish = {"role": "assistant", "content": turn.text}, "stop"
    return [_chunk([_choice(delta)]), _chunk([_choice({}, finish)]), _chunk([], usage=USAGE)]


def _choice(delta: dict[str, Any], finish: str | None = None) -> dict[str, Any]:
    return {"index": 0, "delta": delta, "finish_reason": finish}


def _chunk(choices: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    return {
        "id": "puppet",
        "object": "chat.completion.chunk",
        "model": MODEL_ID,
        "choices": choices,
        **extra,
    }


class ScriptedServer:
    """A local HTTP server that answers every chat completion with ``respond``."""

    def __init__(self) -> None:
        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self._httpd.server_address[1]}/v1"

    def __enter__(self) -> ScriptedServer:
        self._thread.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args: object) -> None:
        return

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length") or 0)
        chunks = respond(json.loads(self.rfile.read(length) or b"{}"))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for chunk in chunks:
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")


def write_models(agent_dir: str | Path, base_url: str) -> Path:
    """Write the ``models.json`` that makes the scripted server the only model of Pi."""
    folder = Path(agent_dir)
    folder.mkdir(parents=True, exist_ok=True)
    models = {
        "providers": {
            PROVIDER: {
                "baseUrl": base_url,
                "api": "openai-completions",
                "apiKey": "scripted",
                "models": [{"id": MODEL_ID}],
            }
        }
    }
    (folder / "models.json").write_text(json.dumps(models), encoding="utf-8")
    return folder
