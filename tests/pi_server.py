"""A scripted OpenAI-compatible chat server, so a real Pi runs without credentials.

Each request answers with the next scripted turn. A turn is either ``("text", "...")`` or
``("tool", name, arguments, call_id)``. The last turn is repeated when the script runs out.
Requests are kept in ``requests`` so tests can assert on what Pi sent.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

MODEL_ID = "scripted"


class ScriptedServer:
    def __init__(self, turns: list[tuple[Any, ...]]) -> None:
        self.turns = turns
        self.requests: list[dict[str, Any]] = []
        self._next = 0
        self._lock = threading.Lock()
        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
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

    def _take(self, body: dict[str, Any]) -> tuple[Any, ...]:
        with self._lock:
            self.requests.append(body)
            turn = self.turns[min(self._next, len(self.turns) - 1)]
            self._next += 1
            return turn

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args: object) -> None:
                return

            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length) or b"{}")
                turn = server._take(body)
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                for chunk in _chunks(turn):
                    self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
                self.wfile.write(b"data: [DONE]\n\n")

        return Handler


def _base(choices: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    return {
        "id": "x",
        "object": "chat.completion.chunk",
        "model": MODEL_ID,
        "choices": choices,
        **extra,
    }


def _chunk(delta: dict[str, Any], finish: str | None = None) -> dict[str, Any]:
    return _base([{"index": 0, "delta": delta, "finish_reason": finish}])


def _chunks(turn: tuple[Any, ...]) -> list[dict[str, Any]]:
    usage = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
    if turn[0] == "text":
        return [
            _chunk({"role": "assistant", "content": turn[1]}),
            _chunk({}, "stop"),
            _base([], usage=usage),
        ]
    _, name, arguments, call_id = turn
    call = {
        "index": 0,
        "id": call_id,
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(arguments)},
    }
    return [
        _chunk({"role": "assistant", "tool_calls": [call]}),
        _chunk({}, "tool_calls"),
        _base([], usage=usage),
    ]


def models_json(base_url: str) -> dict[str, Any]:
    """The ``models.json`` that makes Pi use the scripted server."""
    return {
        "providers": {
            "scripted": {
                "baseUrl": base_url,
                "api": "openai-completions",
                "apiKey": "scripted",
                "models": [{"id": MODEL_ID}],
            }
        }
    }


def write_agent_dir(agent_dir: Any, base_url: str) -> Any:
    """Create a Pi configuration folder whose only model is the scripted server."""
    folder = Path(agent_dir)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "models.json").write_text(json.dumps(models_json(base_url)), encoding="utf-8")
    return folder
