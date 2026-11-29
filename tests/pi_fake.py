#!/usr/bin/env python3
"""A fake ``pi`` program: it replays a recorded JSONL stream, so tests need no Pi and no model.

Environment variables, set through ``PiAgent.env``:

- ``PI_FAKE_FIXTURE``: the JSONL file to replay.
- ``PI_FAKE_MODE``: ``ok`` (default), ``exit`` (replay, then exit with status 3 and a message on
  stderr), ``hang`` (never answer), ``no_settled`` (drop the agent_settled record), ``malformed``
  (stop after three records with a line that is not JSON) or ``u2028`` (put U+2028 in the text).
- ``PI_FAKE_ARGV``: a file where the received arguments are written as JSON.
"""

import json
import os
import sys
import time
from pathlib import Path


def main() -> int:
    argv_file = os.environ.get("PI_FAKE_ARGV")
    if argv_file:
        Path(argv_file).write_text(json.dumps(sys.argv[1:]), encoding="utf-8")
    mode = os.environ.get("PI_FAKE_MODE", "ok")
    if mode == "hang":
        time.sleep(60)
        return 0
    lines = Path(os.environ["PI_FAKE_FIXTURE"]).read_text(encoding="utf-8").splitlines()
    if mode == "no_settled":
        lines = [line for line in lines if '"agent_settled"' not in line]
    if mode == "malformed":
        lines = [*lines[:3], "{not json"]
    out = sys.stdout.buffer
    for line in lines:
        if mode == "u2028":
            line = json.dumps(json.loads(line), ensure_ascii=False).replace("Pi.", "Pi.\u2028!")
        out.write(line.encode("utf-8") + b"\n")
    out.flush()
    if mode == "exit":
        sys.stderr.write("boom: pi crashed\n")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
