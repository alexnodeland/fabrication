"""mcp-supervisor.mjs, run for real by Node with a fake MCP server (fake_mcp_server.py) under it.

    python3 -I -m unittest discover -s tests

Each test plays the client over the supervisor's stdin and stdout. The fake server's version comes from a file
the test changes before a restart, as npx's cache changes when a new release is fetched. Every line the client
reads must be JSON-RPC: stdout is the protocol.
"""

import json
import os
import queue
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUPERVISOR = HERE.parent / "plugins" / "fabrication" / "scripts" / "mcp-supervisor.mjs"
FAKE = HERE / "fake_mcp_server.py"
NODE = shutil.which("node")
INIT = {"protocolVersion": "2025-06-18", "capabilities": {"roots": {}}, "clientInfo": {"name": "client", "version": "9"}}


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def eventually(check, timeout=10.0, what="the condition"):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = check()
        if value:
            return value
        time.sleep(0.05)
    raise AssertionError("timed out waiting for %s" % what)


class Client:
    """The supervisor, with the fake server under it, and the client's end of its stdio."""

    def __init__(self, *args, wrap=False, env=None, fake_dir=None):
        if NODE is None:
            raise AssertionError("these tests need Node.js (node on PATH)")
        self.dir = Path(fake_dir or tempfile.mkdtemp())
        self.state_dir = self.dir / "state"
        fake = [sys.executable, "-I", str(FAKE)] + (["--wrap"] if wrap else [])
        opts = ["--name", "fake", "--state-dir", str(self.state_dir), "--grace-ms", "300", "--backoff-ms", "100",
                "--backoff-max-ms", "400", "--init-timeout-ms", "5000", *args]
        base = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "FAKE_DIR": str(self.dir)}
        self.proc = subprocess.Popen([NODE, str(SUPERVISOR), *opts, "--", *fake], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={**base, **(env or {})})
        self.lines = queue.Queue()
        self.raw = []
        self.errors = []
        self.inbox = []
        self.next_id = 100
        self.readers = [threading.Thread(target=self._read_stdout, daemon=True),
                        threading.Thread(target=self._read_stderr, daemon=True)]
        for reader in self.readers:
            reader.start()

    def _read_stdout(self):
        for raw in self.proc.stdout:
            line = raw.decode()
            self.raw.append(line)
            self.lines.put(line)
        self.lines.put(None)

    def _read_stderr(self):
        for raw in self.proc.stderr:
            self.errors.append(raw.decode())

    @property
    def stderr(self):
        return "".join(self.errors)

    # -- talking --

    def send(self, msg):
        self.proc.stdin.write((json.dumps(msg) + "\n").encode())
        self.proc.stdin.flush()

    def request(self, method, params=None):
        self.next_id += 1
        msg = {"jsonrpc": "2.0", "id": self.next_id, "method": method}
        if params is not None:
            msg["params"] = params
        self.send(msg)
        return self.next_id

    def take(self, match, timeout=10.0):
        """The first message from the supervisor that matches, waiting for it; the rest stay in the inbox."""
        deadline = time.monotonic() + timeout
        while True:
            for i, msg in enumerate(self.inbox):
                if match(msg):
                    return self.inbox.pop(i)
            left = deadline - time.monotonic()
            if left <= 0:
                raise AssertionError("no matching message in %.1f s; inbox: %s; stderr: %s"
                                     % (timeout, self.inbox, self.stderr))
            try:
                line = self.lines.get(timeout=left)
            except queue.Empty:
                continue
            if line is None:
                raise AssertionError("the supervisor's stdout closed; stderr: %s" % self.stderr)
            self.inbox.append(json.loads(line))

    def answer(self, msg_id, timeout=10.0):
        return self.take(lambda m: m.get("id") == msg_id and "method" not in m, timeout)

    def notification(self, method, timeout=10.0):
        return self.take(lambda m: m.get("method") == method and "id" not in m, timeout)

    def nothing(self, match, wait=0.5):
        """Asserts that no message that matches arrives within `wait` seconds."""
        try:
            msg = self.take(match, wait)
        except AssertionError:
            return
        raise AssertionError("unexpected message: %s" % msg)

    def initialize(self):
        msg_id = self.request("initialize", INIT)
        result = self.answer(msg_id)["result"]
        self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return result

    def call(self, tool, timeout=10.0, **args):
        """A tools/call, answered: the fake's answer (version, pid, arguments), or the error."""
        reply = self.answer(self.request("tools/call", {"name": tool, "arguments": args}), timeout)
        if "error" in reply:
            return reply["error"]
        return json.loads(reply["result"]["content"][0]["text"])

    # -- looking --

    def log(self):
        path = self.dir / "log.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text().splitlines()]

    def server_pids(self):
        return list(dict.fromkeys(e["pid"] for e in self.log() if e["event"] == "start"))

    def state(self):
        files = list(self.state_dir.glob("fake-*.json"))
        return json.loads(files[0].read_text()) if files else None

    def set_version(self, version):
        (self.dir / "version").write_text(version)

    def set_fail(self, mode):
        path = self.dir / "fail"
        if mode is None:
            path.unlink()
        else:
            path.write_text(mode)

    def hup(self):
        self.proc.send_signal(signal.SIGHUP)

    def close(self):
        if self.proc.poll() is None:
            try:
                self.proc.stdin.close()
            except OSError:
                pass
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        for pid in self.server_pids():  # only the fake servers these tests started
            if alive(pid):
                os.kill(pid, signal.SIGKILL)
        for reader in self.readers:
            reader.join(timeout=5)
        for stream in (self.proc.stdin, self.proc.stdout, self.proc.stderr):
            try:
                stream.close()
            except OSError:
                pass


class SupervisorTest(unittest.TestCase):
    def start(self, *args, **kw):
        client = Client(*args, **kw)
        self.addCleanup(self.check_stdout, client)
        self.addCleanup(client.close)
        return client

    def check_stdout(self, client):
        for line in client.raw:
            msg = json.loads(line)
            self.assertEqual(msg.get("jsonrpc"), "2.0", line)

    def restarted(self, client, version):
        """SIGHUP with the fake at `version`, and the client told to list the tools again."""
        client.set_version(version)
        client.hup()
        client.notification("notifications/tools/list_changed")


class NormalOperation(SupervisorTest):
    def test_passes_initialize_list_and_calls_through(self):
        c = self.start()
        result = c.initialize()
        self.assertEqual(result["serverInfo"], {"name": "fake", "version": "1"})
        self.assertEqual(result["protocolVersion"], "2025-06-18")
        tools = c.answer(c.request("tools/list"))["result"]["tools"]
        self.assertEqual([t["name"] for t in tools], ["echo", "slow", "crash"])
        answer = c.call("echo", word="hello")
        self.assertEqual((answer["version"], answer["arguments"]), ("1", {"word": "hello"}))
        received = [e["message"] for e in c.log() if e["event"] == "received"]
        self.assertEqual(received[0], {"jsonrpc": "2.0", "id": 101, "method": "initialize", "params": INIT})
        self.assertEqual(received[1], {"jsonrpc": "2.0", "method": "notifications/initialized"})

    def test_writes_a_state_file_and_removes_it_on_exit(self):
        c = self.start()
        c.initialize()
        state = eventually(lambda: ((c.state() or {}).get("server") or {}).get("version") and c.state(),
                           what="the state file")
        self.assertEqual(state["pid"], c.proc.pid)
        self.assertEqual(state["name"], "fake")
        self.assertEqual(state["client"], os.getpid())
        self.assertEqual(state["signal"], "SIGHUP")
        self.assertEqual(state["server"]["pid"], c.server_pids()[0])
        self.assertEqual(state["restarts"], {"requested": 0, "done": 0, "failed": 0, "pending": None,
                                             "last_error": None})
        c.close()
        self.assertEqual(list(c.state_dir.glob("*")), [])

    def test_passes_the_environment_through_unchanged(self):
        env = {"BAMBU_STUDIO_MCP_CAMERA_HOST": "printer.example", "BAMBU_STUDIO_MCP_CONFIRM": "client",
               "FAKE_ENV": "BAMBU_STUDIO_MCP_CAMERA_HOST,BAMBU_STUDIO_MCP_CONFIRM,PATH"}
        c = self.start(env=env)
        c.initialize()
        start = [e for e in c.log() if e["event"] == "start"][0]
        self.assertEqual(start["env"], {"BAMBU_STUDIO_MCP_CAMERA_HOST": "printer.example",
                                        "BAMBU_STUDIO_MCP_CONFIRM": "client", "PATH": os.environ.get("PATH")})

    def test_keeps_lines_that_are_not_json_off_stdout(self):
        c = self.start(env={"FAKE_BANNER": "fake server 1 starting"})
        c.initialize()
        c.call("echo")
        self.assertNotIn("fake server 1 starting", "".join(c.raw))
        eventually(lambda: "isn't JSON" in c.stderr, what="the dropped line on stderr")

    def test_passes_a_line_of_megabytes_through_whole(self):
        # A camera frame comes back as one line of base64.
        c = self.start()
        c.initialize()
        blob = "x" * (4 * 1024 * 1024)
        self.assertEqual(c.call("echo", blob=blob)["arguments"]["blob"], blob)

    def test_declares_list_changed_for_each_list_the_server_has(self):
        caps = {"tools": {}, "prompts": {}, "resources": {"subscribe": True}, "logging": {}}
        c = self.start(env={"FAKE_CAPS": json.dumps(caps)})
        result = c.initialize()
        self.assertEqual(result["capabilities"], {"tools": {"listChanged": True}, "prompts": {"listChanged": True},
                                                  "resources": {"subscribe": True, "listChanged": True},
                                                  "logging": {}})
        self.restarted(c, "2")
        c.notification("notifications/prompts/list_changed")
        c.notification("notifications/resources/list_changed")


class Restart(SupervisorTest):
    def test_sighup_restarts_the_server_onto_the_new_version(self):
        c = self.start()
        c.initialize()
        first = c.call("echo")
        self.restarted(c, "2")
        second = c.call("echo")
        self.assertEqual((first["version"], second["version"]), ("1", "2"))
        self.assertNotEqual(first["pid"], second["pid"])
        eventually(lambda: not alive(first["pid"]), what="the old server to end")
        # Only tools: this server declared no prompts or resources.
        c.nothing(lambda m: m.get("method", "").endswith("/list_changed"))
        state = eventually(lambda: c.state()["restarts"]["done"] == 1 and c.state(), what="the state file")
        self.assertEqual(state["server"]["version"], "2")
        self.assertEqual(state["restarts"]["requested"], 1)

    def test_replays_the_clients_initialize_and_keeps_the_answer_from_it(self):
        c = self.start()
        c.initialize()
        self.restarted(c, "2")
        new = c.call("echo")["pid"]
        received = [e["message"] for e in c.log() if e["event"] == "received" and e["pid"] == new]
        replay, initialized = received[0], received[1]
        self.assertEqual(replay["method"], "initialize")
        self.assertEqual(replay["params"], INIT)
        self.assertIsInstance(replay["id"], str)
        self.assertTrue(replay["id"].startswith("mcp-supervisor:"))
        self.assertEqual(initialized, {"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.assertNotIn(replay["id"], "".join(c.raw))

    def test_a_sighup_during_a_restart_runs_another_after_it(self):
        c = self.start()
        c.initialize()
        c.set_version("2")
        c.hup()
        eventually(lambda: c.state()["restarts"]["requested"] == 1, what="the first SIGHUP")
        c.hup()
        c.notification("notifications/tools/list_changed")
        c.notification("notifications/tools/list_changed")
        state = eventually(lambda: c.state()["restarts"]["done"] == 2 and c.state(), what="two restarts")
        self.assertEqual(state["restarts"]["requested"], 2)
        self.assertEqual(len(c.server_pids()), 3)

    def test_asks_the_new_server_for_the_protocol_version_the_session_speaks(self):
        fake_dir = Path(tempfile.mkdtemp())
        (fake_dir / "protocol").write_text("2025-03-26")  # older than the client asked for
        c = self.start(fake_dir=fake_dir)
        self.assertEqual(c.initialize()["protocolVersion"], "2025-03-26")
        (fake_dir / "protocol").unlink()  # the new server would speak the client's newer version if asked
        self.restarted(c, "2")
        new = c.call("echo")["pid"]
        replay = [e["message"] for e in c.log() if e["event"] == "received" and e["pid"] == new][0]
        self.assertEqual(replay["params"]["protocolVersion"], "2025-03-26")

    def test_requests_sent_during_a_restart_get_answers_not_errors(self):
        c = self.start()
        c.initialize()
        c.set_version("2")
        c.hup()
        ids = [c.request("tools/call", {"name": "echo", "arguments": {"n": n}}) for n in range(8)]
        for msg_id in ids:
            self.assertIn("result", c.answer(msg_id))
        c.notification("notifications/tools/list_changed")
        self.assertEqual(c.call("echo")["version"], "2")

    def test_a_call_in_flight_finishes_on_the_old_server_before_the_swap(self):
        c = self.start("--drain-ms", "10000")
        c.initialize()
        slow = c.request("tools/call", {"name": "slow", "arguments": {"ms": 3000}})
        time.sleep(0.2)
        c.set_version("2")
        c.hup()
        # The new server is up and the old one drains: from now on, calls are held until the slow one is answered.
        eventually(lambda: (c.state()["restarts"]["pending"] or "").startswith("waiting for 1 call"), what="the drain")
        held = c.request("tools/call", {"name": "echo", "arguments": {}})
        first = c.take(lambda m: m.get("id") in (slow, held))
        self.assertEqual(first["id"], slow)
        self.assertEqual(json.loads(first["result"]["content"][0]["text"])["version"], "1")
        self.assertEqual(json.loads(c.answer(held)["result"]["content"][0]["text"])["version"], "2")
        c.notification("notifications/tools/list_changed")

    def test_a_call_still_running_after_the_drain_time_is_answered_with_its_outcome_unknown(self):
        c = self.start("--drain-ms", "300")
        c.initialize()
        slow = c.request("tools/call", {"name": "slow", "arguments": {"ms": 3000}})
        time.sleep(0.2)
        self.restarted(c, "2")
        error = c.answer(slow)["error"]
        self.assertEqual(error["code"], -32000)
        self.assertIn("restarted", error["message"])
        self.assertIn("outcome is unknown", error["message"])
        self.assertEqual(c.call("echo")["version"], "2")
        c.nothing(lambda m: m.get("id") == slow, wait=3.5)  # the old server's late answer never reaches the client

    def test_a_cancelled_call_is_not_waited_for(self):
        c = self.start("--drain-ms", "20000")
        c.initialize()
        slow = c.request("tools/call", {"name": "slow", "arguments": {"ms": 15000}})
        c.send({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": slow}})
        started = time.monotonic()
        self.restarted(c, "2")
        self.assertLess(time.monotonic() - started, 5)
        cancels = [e for e in c.log() if e["event"] == "received"
                   and e["message"].get("method") == "notifications/cancelled"]
        self.assertEqual(len(cancels), 1)

    def test_stops_a_wrapped_server_and_what_it_runs(self):
        # npx runs the server as its own child. This wrapper doesn't pass SIGTERM on, and the server ignores the end
        # of stdin: only a signal to the process group ends it.
        c = self.start(wrap=True, env={"FAKE_IGNORE_EOF": "1"})
        c.initialize()
        old = c.call("echo")["pid"]
        self.restarted(c, "2")
        self.assertEqual(c.call("echo")["version"], "2")
        eventually(lambda: not alive(old), what="the wrapped old server to end")

    def test_a_server_that_ignores_the_end_of_stdin_is_stopped_anyway(self):
        c = self.start(env={"FAKE_IGNORE_EOF": "1"})
        c.initialize()
        old = c.call("echo")["pid"]
        self.restarted(c, "2")
        eventually(lambda: not alive(old), what="the old server to end")


class Failures(SupervisorTest):
    def test_a_new_server_that_fails_to_start_leaves_the_old_one_serving(self):
        for mode, why in (("exit", "this release is broken"), ("error", "broken release"),
                          ("silent", "didn't answer initialize")):
            with self.subTest(mode=mode):
                c = self.start("--retries", "1", "--init-timeout-ms", "600")
                c.initialize()
                old = c.call("echo")["pid"]
                c.set_version("2")
                c.set_fail(mode)
                c.hup()
                def failed_twice(c=c):
                    state = c.state()
                    return state["restarts"]["failed"] == 2 and not state["restarts"]["pending"] and state

                state = eventually(failed_twice, what="both tries to fail")
                self.assertIn(why, state["restarts"]["last_error"])
                answer = c.call("echo")
                self.assertEqual((answer["pid"], answer["version"]), (old, "1"))
                c.nothing(lambda m: m.get("method") == "notifications/tools/list_changed")
                self.assertIn("keeps serving", c.stderr)
                c.set_fail(None)
                self.restarted(c, "2")
                self.assertEqual(c.call("echo")["version"], "2")

    def test_a_new_server_on_another_protocol_version_is_refused(self):
        c = self.start("--retries", "0")
        c.initialize()
        old = c.call("echo")["pid"]
        (c.dir / "protocol").write_text("2099-01-01")
        c.hup()
        state = eventually(lambda: c.state()["restarts"]["failed"] == 1 and c.state(), what="the refusal")
        self.assertIn("speaks MCP 2099-01-01", state["restarts"]["last_error"])
        self.assertEqual(c.call("echo")["pid"], old)

    def test_a_server_that_crashes_is_started_again_with_the_same_replay(self):
        c = self.start()
        c.initialize()
        old = c.call("echo")["pid"]
        error = c.call("crash")
        self.assertIn("exited", error["message"])
        self.assertIn("outcome is unknown", error["message"])
        c.notification("notifications/tools/list_changed")
        new = c.call("echo")["pid"]
        self.assertNotEqual(old, new)
        replay = [e["message"] for e in c.log() if e["event"] == "received" and e["pid"] == new][0]
        self.assertEqual((replay["method"], replay["params"]), ("initialize", INIT))
        self.assertIn("starting it again", c.stderr)

    def test_while_no_server_runs_requests_get_errors_and_it_keeps_trying(self):
        c = self.start()
        c.initialize()
        c.set_fail("exit")
        c.call("crash")
        error = c.call("echo")
        self.assertIn("not running", error["message"])
        eventually(lambda: c.state()["restarts"]["failed"] >= 3, what="several tries")
        c.set_fail(None)
        c.notification("notifications/tools/list_changed")
        self.assertEqual(c.call("echo")["version"], "1")

    def test_exits_with_a_server_that_never_started(self):
        # Before the first initialize is answered, the client sees the failure as it would without the supervisor.
        fake_dir = tempfile.mkdtemp()
        (Path(fake_dir) / "fail").write_text("exit")
        c = self.start(fake_dir=fake_dir)
        self.assertEqual(c.proc.wait(timeout=10), 3)
        eventually(lambda: "this release is broken" in c.stderr, what="the server's own message")


class Ending(SupervisorTest):
    def test_closing_stdin_ends_it_and_its_server(self):
        for env in ({}, {"FAKE_IGNORE_EOF": "1"}):
            with self.subTest(env=env):
                c = self.start(env=env)
                c.initialize()
                server = c.call("echo")["pid"]
                c.proc.stdin.close()
                self.assertEqual(c.proc.wait(timeout=10), 0)
                eventually(lambda server=server: not alive(server), what="the server to end")
                self.assertEqual(list(c.state_dir.glob("*")), [])

    def test_sigterm_ends_it_and_its_server(self):
        c = self.start(wrap=True)
        c.initialize()
        server = c.call("echo")["pid"]
        c.proc.terminate()
        c.proc.wait(timeout=10)
        eventually(lambda: not alive(server), what="the server to end")
        self.assertEqual(list(c.state_dir.glob("*")), [])


if __name__ == "__main__":
    unittest.main()
