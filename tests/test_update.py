"""bambu_studio_mcp_update.py, run for real against fake ps, npm and npx: no network, no Claude Code.

    python3 -I -m unittest discover -s tests

The fake ps describes a process tree in which the script's own parent is a `claude` process, as it is when
Claude Code's shell tool runs it, and the server is that process's child.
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

SCRIPT = Path(__file__).resolve().parent.parent / "plugins" / "fabrication" / "scripts" / "bambu_studio_mcp_update.py"

NPM_VIEW = {"dist-tags.latest": "0.1.1", "time": {"0.1.0": "2026-11-01T12:00:00.000Z",
                                                  "0.1.1": "2026-11-15T12:00:00.000Z"}}


def executable(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/usr/bin/env bash\n" + body + "\n")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


class Update(unittest.TestCase):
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

    def run_it(self, *args, **env):
        e = {"PATH": "%s:/usr/bin:/bin" % self.bin, "HOME": str(self.tmp), "LOG": str(self.tmp / "log"), **env}
        return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], capture_output=True, text=True,
                              check=False, env=e, timeout=60)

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


if __name__ == "__main__":
    unittest.main()
