"""bambu_studio_mcp_update.py, run for real against fake ps, npm and npx: no network, no Claude Code.

    python3 -I -m unittest discover -s tests

The fake ps describes a process tree in which the script's own parent is a `claude` process, as it is when
Claude Code's shell tool runs it, and the server is that process's child, or its supervisor's. A supervisor in
the fake ps is always a real process these tests started (a fake one, or mcp-supervisor.mjs itself), since the
script signals it: never a made-up pid.
"""

import json
import os
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from test_supervisor import Client

SCRIPT = Path(__file__).resolve().parent.parent / "plugins" / "fabrication" / "scripts" / "bambu_studio_mcp_update.py"

# A supervisor stand-in: writes its state file as mcp-supervisor.mjs does, and on SIGHUP records it and answers
# as told: "ok" (restarted onto 0.1.1), "fail" (the new server didn't start), "ignore" (no answer), or
# "no-state" (it never writes a state file, so it must never be signalled).
FAKE_SUPERVISOR = r"""
import json, os, signal, sys, time
state_dir, mode = sys.argv[1], sys.argv[2]
path = os.path.join(state_dir, "bambu-studio-%d.json" % os.getpid())

def write(done=0, failed=0, version="0.1.0", error=None):
    os.makedirs(state_dir, exist_ok=True)
    server = {"version": version}
    if len(sys.argv) > 3:
        server["pid"] = int(sys.argv[3])
    with open(path + ".tmp", "w") as f:
        json.dump({"pid": os.getpid(), "name": "bambu-studio", "server": server,
                   "restarts": {"requested": 0, "done": done, "failed": failed, "pending": None,
                                "last_error": error}}, f)
    os.replace(path + ".tmp", path)

def hup(*_):
    with open(os.path.join(state_dir, "hups"), "a") as f:
        f.write("SIGHUP\n")
    if mode == "ok":
        write(done=1, version="0.1.1")
    elif mode == "fail":
        write(failed=1, error="npx: no matching version")

signal.signal(signal.SIGHUP, hup)
if mode != "no-state":
    write()
print("ready", flush=True)
while True:
    time.sleep(0.1)
"""

NPM_VIEW = {"dist-tags.latest": "0.1.1", "time": {"0.1.0": "2026-11-01T12:00:00.000Z",
                                                  "0.1.1": "2026-11-15T12:00:00.000Z"}}


def executable(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/usr/bin/env bash\n" + body + "\n")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


class Fakes(unittest.TestCase):
    """Fake ps, npm and npx, and the script to run against them."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.bin = self.tmp / "bin"
        self.npx_dir = self.tmp / "_npx" / "0ec6e0a6b58b6774"
        self.install("0.1.1")
        self.npm(json.dumps(NPM_VIEW))
        executable(self.bin / "npx", 'echo "npx $*" >> "$LOG"; echo "${NPX_VERSION:-0.1.1}"')

    def install(self, version):
        pkg = self.npx_dir / "node_modules" / "bambu-studio-mcp" / "package.json"
        pkg.parent.mkdir(parents=True, exist_ok=True)
        pkg.write_text(json.dumps({"name": "bambu-studio-mcp", "version": version}))

    def npm(self, answer, code=0):
        (self.tmp / "npm-answer.json").write_text(answer)
        executable(self.bin / "npm", 'cat "%s"; exit %d' % (self.tmp / "npm-answer.json", code))

    def ps(self, *rows, claude=True):
        """The process table: the script (whose pid ps reads as $PPID), its claude parent, and these rows."""
        lines = ["  $PPID   900 Tue Dec  1 16:00:00 2026 python3 -I bambu_studio_mcp_update.py"]
        if claude:
            lines.append("    900     1 Mon Nov  2 09:00:00 2026 /usr/local/bin/claude --resume")
        lines += list(rows)
        executable(self.bin / "ps", "cat <<EOF\n" + "\n".join(lines) + "\nEOF")

    def npx_server(self, started):
        return [
            "    901   900 %s npm exec bambu-studio-mcp@0 serve" % started,
            "    902   901 %s node %s/node_modules/.bin/bambu-studio-mcp serve" % (started, self.npx_dir),
        ]

    def supervised(self, supervisor, state_dir, started, child_started=None, client=900):
        """A supervisor, the npx it started, and the server npx started."""
        child_started = child_started or started
        return [
            "  %d   %d %s node /plugin/scripts/mcp-supervisor.mjs --name bambu-studio --state-dir %s -- npx -y "
            "bambu-studio-mcp@0 serve" % (supervisor, client, started, state_dir),
            "    906 %6d %s npm exec bambu-studio-mcp@0 serve" % (supervisor, child_started),
            "    907   906 %s node %s/node_modules/.bin/bambu-studio-mcp serve" % (child_started, self.npx_dir),
        ]

    def fake_supervisor(self, mode, serving=None):
        """A running fake supervisor, whose state file names `serving` as its server: (its pid, its state folder)."""
        state_dir = self.tmp / "state"
        state_dir.mkdir()
        extra = [str(serving)] if serving else []
        p = subprocess.Popen([sys.executable, "-I", "-c", FAKE_SUPERVISOR, str(state_dir), mode, *extra],
                             stdout=subprocess.PIPE, text=True)
        self.addCleanup(lambda: (p.kill(), p.wait(), p.stdout.close()))
        self.assertEqual(p.stdout.readline().strip(), "ready")
        return p.pid, state_dir

    def hups(self, state_dir):
        path = state_dir / "hups"
        return path.read_text().count("SIGHUP") if path.exists() else 0

    def run_it(self, *args, **env):
        e = {"PATH": "%s:/usr/bin:/bin" % self.bin, "HOME": str(self.tmp), "LOG": str(self.tmp / "log"), **env}
        return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], capture_output=True, text=True,
                              check=False, env=e, timeout=60)


class Update(Fakes):
    def test_current_when_it_runs_the_newest_and_started_after_it_was_published(self):
        self.ps(*self.npx_server("Tue Dec  1 16:15:56 2026"))
        r = self.run_it()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("server 901 (bambu-studio-mcp@0)", r.stdout)
        self.assertIn("current, it runs 0.1.1, npm's newest", r.stdout)

    def test_outdated_when_it_started_before_the_newest_was_published(self):
        # npx's folder already holds 0.1.1, but the process loaded 0.1.0 before the files were replaced.
        self.ps(*self.npx_server("Tue Nov 10 16:15:56 2026"))
        r = self.run_it()
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("OUTDATED, it started before 0.1.1 was published", r.stdout)
        self.assertIn("--prepare", r.stdout)
        self.assertIn("/mcp", r.stdout)
        self.assertFalse((self.tmp / "log").exists(), "report only: npx not run")

    def test_outdated_when_npx_installed_an_older_version(self):
        self.install("0.1.0")
        self.ps(*self.npx_server("Tue Dec  1 16:15:56 2026"))
        r = self.run_it()
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("OUTDATED, it runs 0.1.0; npm's newest is 0.1.1", r.stdout)

    def test_prepare_has_npx_fetch_the_new_version(self):
        self.ps(*self.npx_server("Tue Nov 10 16:15:56 2026"))
        r = self.run_it("--prepare")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("npx has bambu-studio-mcp 0.1.1", r.stdout)
        self.assertEqual((self.tmp / "log").read_text(), "npx -y bambu-studio-mcp@0 --version\n")

    def test_a_local_build_is_outdated_once_rebuilt(self):
        checkout = self.tmp / "checkout"
        (checkout / "dist").mkdir(parents=True)
        (checkout / "package.json").write_text(json.dumps({"name": "bambu-studio-mcp"}))
        built = checkout / "dist" / "bin.js"
        built.write_text("")
        self.ps("    901   900 Tue Dec  1 16:15:56 2026 node %s/dist/bin.js serve" % checkout)
        old = time.mktime(time.strptime("2026-11-01 12:00", "%Y-%m-%d %H:%M"))
        os.utime(built, (old, old))
        r = self.run_it()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("(local build)", r.stdout)
        self.assertIn("hasn't changed since it started", r.stdout)
        new = time.mktime(time.strptime("2026-12-02 12:00", "%Y-%m-%d %H:%M"))
        os.utime(built, (new, new))
        r = self.run_it()
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("changed at 2026-12-02 12:00:00, after the server started", r.stdout)

    def test_ignores_other_sessions_and_other_node_servers(self):
        self.ps(
            "    950     1 Mon Nov  2 09:00:00 2026 /usr/local/bin/claude",
            "    951   950 Tue Nov 10 16:15:56 2026 npm exec bambu-studio-mcp@0 serve",
            "    903   900 Tue Nov 10 16:15:56 2026 node /elsewhere/dist/bin.js serve",
        )
        r = self.run_it()
        self.assertEqual(r.returncode, 2)
        self.assertIn("runs no bambu-studio server", r.stderr)
        self.assertIn("/mcp", r.stderr)

    def test_needs_a_claude_code_session(self):
        self.ps(*self.npx_server("Tue Dec  1 16:15:56 2026"), claude=False)
        r = self.run_it()
        self.assertEqual(r.returncode, 2)
        self.assertIn("not run from a Claude Code session", r.stderr)

    def test_says_so_when_npm_cannot_be_reached(self):
        self.npm("npm error network", code=1)
        self.ps(*self.npx_server("Tue Dec  1 16:15:56 2026"))
        r = self.run_it()
        self.assertEqual(r.returncode, 1)
        self.assertIn("cannot read bambu-studio-mcp from npm", r.stderr)


class Supervised(Fakes):
    def test_judges_the_server_under_the_supervisor_not_the_supervisor(self):
        # The supervisor predates the release; the server it runs now doesn't.
        pid, state_dir = self.fake_supervisor("ok")
        self.ps(*self.supervised(pid, state_dir, "Tue Nov 10 16:15:56 2026", "Tue Dec  1 16:15:56 2026"))
        r = self.run_it()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("server 906 (bambu-studio-mcp@0) under supervisor %d" % pid, r.stdout)
        self.assertIn("current, it runs 0.1.1, npm's newest", r.stdout)
        self.assertNotIn("server %d " % pid, r.stdout)
        self.assertEqual(self.hups(state_dir), 0)

    def test_reports_an_outdated_supervised_server_and_signals_nothing_without_prepare(self):
        pid, state_dir = self.fake_supervisor("ok")
        self.ps(*self.supervised(pid, state_dir, "Tue Nov 10 16:15:56 2026"))
        r = self.run_it()
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("OUTDATED", r.stdout)
        self.assertIn("restart the server in place", r.stdout)
        self.assertNotIn("/mcp", r.stdout)
        self.assertEqual(self.hups(state_dir), 0)

    def test_prepare_fetches_then_restarts_it_through_its_supervisor(self):
        pid, state_dir = self.fake_supervisor("ok")
        self.ps(*self.supervised(pid, state_dir, "Tue Nov 10 16:15:56 2026"))
        r = self.run_it("--prepare")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertEqual((self.tmp / "log").read_text(), "npx -y bambu-studio-mcp@0 --version\n")
        self.assertLess(r.stdout.index("npx has bambu-studio-mcp 0.1.1"), r.stdout.index("restarted, now 0.1.1"))
        self.assertIn("server 906: restarted, now 0.1.1", r.stdout)
        self.assertIn("restarted 1 server: now 0.1.1", r.stdout)
        self.assertNotIn("/mcp", r.stdout)
        self.assertEqual(self.hups(state_dir), 1)

    def test_restarts_a_supervised_server_of_another_session_too(self):
        pid, state_dir = self.fake_supervisor("ok")
        self.ps("    950     1 Mon Nov  2 09:00:00 2026 /usr/local/bin/claude",
                *self.supervised(pid, state_dir, "Tue Nov 10 16:15:56 2026", client=950))
        r = self.run_it("--prepare")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn("under supervisor %d (another session)" % pid, r.stdout)
        self.assertIn("restarted 1 server: now 0.1.1", r.stdout)

    def test_a_failed_restart_says_why_and_leaves_the_old_server_be(self):
        # A reconnect would only start the failing version again, with nothing behind it.
        pid, state_dir = self.fake_supervisor("fail")
        self.ps(*self.supervised(pid, state_dir, "Tue Nov 10 16:15:56 2026"))
        r = self.run_it("--prepare")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("didn't start (npx: no matching version); the old one keeps serving", r.stdout)
        self.assertNotIn("/mcp", r.stdout)

    def test_a_restart_held_up_by_a_call_in_flight_is_left_to_finish(self):
        # Never "reconnect" while a call, maybe a send, is in flight.
        pid, state_dir = self.fake_supervisor("ignore")
        self.ps(*self.supervised(pid, state_dir, "Tue Nov 10 16:15:56 2026"))
        r = self.run_it("--prepare", "--wait", "1")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("not restarted within 1 s", r.stdout)
        self.assertIn("finishes by itself", r.stdout)
        self.assertNotIn("/mcp", r.stdout)
        self.assertEqual(self.hups(state_dir), 1)

    def test_one_server_per_supervisor_while_it_restarts(self):
        # For a moment the supervisor has two: the old one stopping, and the one that serves.
        def rows(pid, state_dir):
            return [*self.supervised(pid, state_dir, "Tue Nov 10 16:15:56 2026"),
                    "    908 %6d Tue Dec  1 16:15:56 2026 npm exec bambu-studio-mcp@0 serve" % pid]
        for serving, expected in ((None, 908), (906, 906)):
            with self.subTest(serving=serving):
                self.tmp = Path(tempfile.mkdtemp())
                pid, state_dir = self.fake_supervisor("ok", serving=serving)
                self.ps(*rows(pid, state_dir))
                r = self.run_it()
                self.assertEqual(r.stdout.count("server 90"), 1, r.stdout)
                self.assertIn("server %d (" % expected, r.stdout)

    def test_never_signals_a_process_whose_state_file_does_not_name_it(self):
        # SIGHUP ends a process that doesn't handle it: ps and the state file must agree on the pid.
        pid, state_dir = self.fake_supervisor("no-state")
        (state_dir / ("bambu-studio-%d.json" % pid)).write_text(json.dumps(
            {"pid": pid + 1, "name": "bambu-studio", "restarts": {"done": 0, "failed": 0}}))
        self.ps(*self.supervised(pid, state_dir, "Tue Nov 10 16:15:56 2026"))
        r = self.run_it("--prepare")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("has no state file at", r.stdout)
        self.assertIn("/mcp", r.stdout)
        self.assertEqual(self.hups(state_dir), 0)

    def test_with_the_real_supervisor(self):
        # mcp-supervisor.mjs with a fake server that says it is 0.1.0, then 0.1.1 once "npx has fetched it".
        client = Client("--name", "bambu-studio")
        self.addCleanup(client.close)
        client.set_version("0.1.0")
        client.initialize()
        client.set_version("0.1.1")
        self.assertTrue((client.state_dir / ("bambu-studio-%d.json" % client.proc.pid)).exists())
        self.ps(*self.supervised(client.proc.pid, client.state_dir, "Tue Nov 10 16:15:56 2026"))
        r = self.run_it("--prepare")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn("restarted 1 server: now 0.1.1", r.stdout)
        client.notification("notifications/tools/list_changed")
        self.assertEqual(client.call("echo")["version"], "0.1.1")


if __name__ == "__main__":
    unittest.main()
