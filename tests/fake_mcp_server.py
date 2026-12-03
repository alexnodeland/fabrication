"""A fake MCP server over stdio, for the supervisor's tests. Standard library only.

    python3 -I fake_mcp_server.py           # serve
    python3 -I fake_mcp_server.py --wrap    # run the server as a child, as npx does, and wait for it

Its behaviour comes from files in $FAKE_DIR, read when it starts:

- `version`: the version it reports (serverInfo.version and every tool answer); "1" when absent;
- `fail`: "exit" exits at once with code 3, "error" answers initialize with an error, "silent" never answers it;
- `protocol`: the protocol version it answers initialize with; the one asked for when absent;
- `log.jsonl`: it appends what it received, with its pid and version, one JSON object a line.

And from the environment: FAKE_CAPS (its capabilities, as JSON), FAKE_BANNER (a line that isn't JSON, written to
stdout first), FAKE_IGNORE_EOF (keeps running after stdin ends), FAKE_ENV (names of variables to log at start).

Tools: `echo` answers with its version, pid and arguments; `slow` does the same after `ms` milliseconds; `crash`
exits without answering.
"""

import json
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

DIR = Path(os.environ.get("FAKE_DIR", "."))
LOCK = threading.Lock()


def read(name, default=None):
    try:
        return (DIR / name).read_text().strip()
    except OSError:
        return default


VERSION = read("version", "1")
FAIL = read("fail")
PROTOCOL = read("protocol")


def log(**entry):
    with LOCK, open(DIR / "log.jsonl", "a") as f:
        f.write(json.dumps({"pid": os.getpid(), "version": VERSION, **entry}) + "\n")


def send(msg):
    with LOCK:
        sys.stdout.write(json.dumps(msg) + "\n")
        sys.stdout.flush()


def answer(msg_id, result):
    send({"jsonrpc": "2.0", "id": msg_id, "result": result})


def text(result):
    return {"content": [{"type": "text", "text": json.dumps(result)}]}


TOOLS = [
    {"name": "echo", "inputSchema": {"type": "object"}},
    {"name": "slow", "inputSchema": {"type": "object", "properties": {"ms": {"type": "number"}}}},
    {"name": "crash", "inputSchema": {"type": "object"}},
]


def handle(msg):
    method, msg_id, params = msg.get("method"), msg.get("id"), msg.get("params") or {}
    if method == "initialize":
        if FAIL == "error":
            send({"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32603, "message": "fake: broken release"}})
        elif FAIL != "silent":
            caps = json.loads(os.environ.get("FAKE_CAPS", '{"tools": {"listChanged": true}}'))
            answer(msg_id, {"protocolVersion": PROTOCOL or params.get("protocolVersion"), "capabilities": caps,
                            "serverInfo": {"name": "fake", "version": VERSION}})
    elif method == "tools/list":
        answer(msg_id, {"tools": TOOLS})
    elif method == "tools/call":
        name, args = params.get("name"), params.get("arguments") or {}
        if name == "crash":
            log(event="crash")
            os._exit(5)
        if name == "slow":
            def later():
                time.sleep(args.get("ms", 1000) / 1000)
                answer(msg_id, text({"version": VERSION, "pid": os.getpid(), "arguments": args}))
            threading.Thread(target=later, daemon=True).start()
        else:
            answer(msg_id, text({"version": VERSION, "pid": os.getpid(), "arguments": args}))
    elif method == "ping":
        answer(msg_id, {})
    elif msg_id is not None:
        send({"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": "no such method: %s" % method}})


def serve():
    if FAIL == "exit":
        sys.stderr.write("fake: this release is broken\n")
        sys.exit(3)
    log(event="start", env={k: os.environ.get(k) for k in os.environ.get("FAKE_ENV", "").split(",") if k})
    if os.environ.get("FAKE_BANNER"):
        sys.stdout.write(os.environ["FAKE_BANNER"] + "\n")
        sys.stdout.flush()
    for line in sys.stdin:
        msg = json.loads(line)
        log(event="received", message=msg)
        handle(msg)
    log(event="eof")
    if os.environ.get("FAKE_IGNORE_EOF"):
        while True:
            time.sleep(1)


def wrap():
    """Like npx: the server is a child that shares our stdio; we wait for it and pass on its exit code."""
    child = subprocess.Popen([sys.executable, "-I", __file__])
    signal.signal(signal.SIGTERM, signal.SIG_IGN)  # worse than npm, which passes SIGTERM on to its child
    sys.exit(child.wait())


if __name__ == "__main__":
    wrap() if sys.argv[1:] == ["--wrap"] else serve()
