"""The plugin's shell scripts, run for real against fake binaries: no network, no printer.

    python3 -I -m unittest discover -s tests
"""

import json
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent / "plugins" / "fabrication"
GUARD = PLUGIN / "hooks" / "scripts" / "guard-print.sh"
BAMBU = PLUGIN / "scripts" / "run-bambu-studio-mcp.sh"
SUPERVISOR = PLUGIN / "scripts" / "mcp-supervisor.mjs"
CADCRAFT = PLUGIN / "scripts" / "run-cadcraft-mcp.sh"
BLENDER = PLUGIN / "scripts" / "run-blender-mcp.sh"
FREECAD = PLUGIN / "scripts" / "run-freecad-mcp.sh"
# Where the launchers look for Blender and uv when PATH has none: present on a Mac with Homebrew.
INSTALLED_BLENDER = any(Path(p).exists() for p in ("/opt/homebrew/bin/blender", "/Applications/Blender.app/Contents/MacOS/Blender"))
INSTALLED_UV = Path("/opt/homebrew/bin/uv").exists()
SYSTEM_NODE = any(Path(p).exists() for p in ("/usr/bin/node", "/bin/node"))


def fake(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!/usr/bin/env bash\n{body}\n")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return path


def run(script, env, stdin=""):
    base = {"PATH": "/usr/bin:/bin", "HOME": env.pop("HOME", "/nonexistent")}
    return subprocess.run(["bash", str(script)], input=stdin, capture_output=True, text=True, check=False, env={**base, **env}, timeout=30)


def guard(command):
    return run(GUARD, {"PATH": "/usr/bin:/bin:/opt/homebrew/bin"}, json.dumps({"tool_input": {"command": command}}))


class GuardPrint(unittest.TestCase):
    def test_refuses_skipping_the_persons_confirmation(self):
        for cmd in [
            "npx bambu-studio-mcp send --token t --yes",
            "node dist/bin.js send --token t --slot A2 --yes",
            "bambu-studio-mcp send --yes --token t",
            "BAMBU_STUDIO_MCP_ALLOW_UNCONFIRMED=1 npx bambu-studio-mcp serve",
            "export BAMBU_STUDIO_MCP_ALLOW_UNCONFIRMED=1",
            "BAMBU_STUDIO_MCP_CONFIRM=client npx bambu-studio-mcp serve",
        ]:
            with self.subTest(cmd=cmd):
                r = guard(cmd)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("person", r.stderr)

    def test_lets_everything_else_through(self):
        for cmd in [
            "npx bambu-studio-mcp send --token t --slot A2",
            "npx bambu-studio-mcp status",
            "git commit -m 'send --yes later'",
            "ls",
            "",
        ]:
            with self.subTest(cmd=cmd):
                self.assertEqual(guard(cmd).returncode, 0)

    def test_fails_open_on_input_it_cannot_read(self):
        self.assertEqual(run(GUARD, {"PATH": "/usr/bin:/bin:/opt/homebrew/bin"}, "not json").returncode, 0)


class BambuStudioLauncher(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        fake(self.tmp / "bin" / "node", 'echo "node $*"; echo "camera=${BAMBU_STUDIO_MCP_CAMERA_HOST:-unset}" >&2')
        fake(self.tmp / "bin" / "npx", 'echo "npx $*"')
        self.path = f"{self.tmp / 'bin'}:/usr/bin:/bin"
        # The supervisor, with its state folder in TMPDIR, where its command line shows it to the update script.
        self.supervisor = f"node {SUPERVISOR} --name bambu-studio --state-dir {self.tmp}/fabrication-mcp-{os.getuid()} --"

    def launch(self, **env):
        return run(BAMBU, {"PATH": self.path, "TMPDIR": f"{self.tmp}/", **env})

    def test_runs_a_local_build_under_the_supervisor(self):
        (self.tmp / "checkout" / "dist").mkdir(parents=True)
        (self.tmp / "checkout" / "dist" / "bin.js").write_text("")
        r = self.launch(BAMBU_STUDIO_MCP_DIR=str(self.tmp / "checkout"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), f"{self.supervisor} node {self.tmp / 'checkout' / 'dist' / 'bin.js'} serve")

    def test_expands_a_tilde(self):
        (self.tmp / "home" / "mcp" / "dist").mkdir(parents=True)
        (self.tmp / "home" / "mcp" / "dist" / "bin.js").write_text("")
        r = self.launch(HOME=str(self.tmp / "home"), BAMBU_STUDIO_MCP_DIR="~/mcp")
        self.assertIn(f"{self.tmp / 'home' / 'mcp'}/dist/bin.js serve", r.stdout)

    def test_refuses_a_checkout_that_is_not_built(self):
        (self.tmp / "unbuilt").mkdir()
        r = self.launch(BAMBU_STUDIO_MCP_DIR=str(self.tmp / "unbuilt"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("make build", r.stderr)

    def test_otherwise_runs_the_published_package_under_the_supervisor(self):
        r = self.launch()
        self.assertEqual(r.stdout.strip(), f"{self.supervisor} npx -y bambu-studio-mcp@0 serve")

    def test_keeps_the_state_folder_in_tmp_without_a_tmpdir(self):
        r = run(BAMBU, {"PATH": self.path})
        self.assertIn(f"--state-dir /tmp/fabrication-mcp-{os.getuid()} --", r.stdout)

    def test_passes_the_environment_on(self):
        r = self.launch(BAMBU_STUDIO_MCP_CAMERA_HOST="printer.example")
        self.assertIn("camera=printer.example", r.stderr)

    def test_runs_the_server_without_the_supervisor_when_told_to(self):
        r = self.launch(FABRICATION_MCP_SUPERVISOR="0")
        self.assertEqual(r.stdout.strip(), "npx -y bambu-studio-mcp@0 serve")
        (self.tmp / "checkout" / "dist").mkdir(parents=True)
        (self.tmp / "checkout" / "dist" / "bin.js").write_text("")
        r = self.launch(FABRICATION_MCP_SUPERVISOR="0", BAMBU_STUDIO_MCP_DIR=str(self.tmp / "checkout"))
        self.assertEqual(r.stdout.strip(), f"node {self.tmp / 'checkout' / 'dist' / 'bin.js'} serve")

    @unittest.skipIf(SYSTEM_NODE, "Node.js is in /usr/bin or /bin")
    def test_needs_node(self):
        bare = self.tmp / "bare"
        fake(bare / "npx", 'echo "npx $*"')
        r = run(BAMBU, {"PATH": f"{bare}:/usr/bin:/bin"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("node not found", r.stderr)


class CadcraftLauncher(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def test_uses_the_configured_binary(self):
        cli = fake(self.tmp / "custom" / "cadcraft-cli", 'echo "cadcraft $*"')
        r = run(CADCRAFT, {"CADCRAFT_CLI": str(cli)})
        self.assertEqual(r.stdout.strip(), "cadcraft mcp")

    def test_finds_it_on_path(self):
        fake(self.tmp / "bin" / "cadcraft-cli", 'echo "on path $*"')
        r = run(CADCRAFT, {"PATH": f"{self.tmp / 'bin'}:/usr/bin:/bin"})
        self.assertEqual(r.stdout.strip(), "on path mcp")

    def test_falls_back_to_local_bin(self):
        fake(self.tmp / "home" / ".local" / "bin" / "cadcraft-cli", 'echo "local $*"')
        r = run(CADCRAFT, {"HOME": str(self.tmp / "home")})
        self.assertEqual(r.stdout.strip(), "local mcp")

    def test_says_so_when_it_is_missing(self):
        r = run(CADCRAFT, {"HOME": str(self.tmp / "nohome")})
        self.assertEqual(r.returncode, 1)
        self.assertIn("cadcraft_cli", r.stderr)


class BlenderLauncher(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        fake(self.tmp / "bin" / "uv", 'echo "uv $* BLENDER_PATH=${BLENDER_PATH:-unset}"')
        self.path = f"{self.tmp / 'bin'}:/usr/bin:/bin"

    def test_runs_the_pinned_official_source_never_the_pypi_name(self):
        fake(self.tmp / "bin" / "blender", "")
        r = run(BLENDER, {"PATH": self.path})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(
            r.stdout,
            r"^uv tool run --from git\+https://projects\.blender\.org/lab/blender_mcp\.git@[0-9a-f]{40}"
            r"#subdirectory=mcp blender-mcp ",
        )
        self.assertIn(f"BLENDER_PATH={self.tmp / 'bin' / 'blender'}", r.stdout)

    def test_uses_the_configured_blender(self):
        blender = fake(self.tmp / "apps" / "Blender", "")
        r = run(BLENDER, {"PATH": self.path, "BLENDER_MCP_BLENDER": str(blender)})
        self.assertIn(f"BLENDER_PATH={blender}", r.stdout)

    def test_refuses_a_configured_blender_that_is_not_there(self):
        r = run(BLENDER, {"PATH": self.path, "BLENDER_MCP_BLENDER": str(self.tmp / "missing")})
        self.assertEqual(r.returncode, 1)
        self.assertIn("blender_path", r.stderr)

    @unittest.skipIf(INSTALLED_BLENDER, "Blender is installed where the launcher looks")
    def test_starts_without_blender_and_says_so(self):
        r = run(BLENDER, {"PATH": self.path})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("BLENDER_PATH=unset", r.stdout)
        self.assertIn("Blender not found", r.stderr)

    @unittest.skipIf(INSTALLED_UV, "uv is installed where the launcher looks")
    def test_needs_uv(self):
        r = run(BLENDER, {"PATH": "/usr/bin:/bin"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("uv not found", r.stderr)


class FreecadLauncher(unittest.TestCase):
    def test_runs_the_pinned_package_through_uv_tool_run(self):
        tmp = Path(tempfile.mkdtemp())
        fake(tmp / "bin" / "uv", 'echo "uv $*"')
        r = run(FREECAD, {"PATH": f"{tmp / 'bin'}:/usr/bin:/bin"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "uv tool run freecad-mcp==0.1.27")


class Manifests(unittest.TestCase):
    def test_every_mcp_server_command_is_a_script_that_exists_or_a_tool(self):
        servers = json.loads((PLUGIN / ".mcp.json").read_text())["mcpServers"]
        self.assertEqual(sorted(servers), ["bambu-studio", "blender", "cadcraft", "freecad"])
        for name, cfg in servers.items():
            with self.subTest(server=name):
                for arg in cfg.get("args", []):
                    if arg.startswith("${CLAUDE_PLUGIN_ROOT}/"):
                        self.assertTrue((PLUGIN / arg.split("/", 1)[1]).is_file(), arg)

    def test_no_server_runs_through_uvx(self):
        # A version manager's uvx shim can run plain uv, which rejects uvx's arguments (found 2026-12-01).
        servers = json.loads((PLUGIN / ".mcp.json").read_text())["mcpServers"]
        for name, cfg in servers.items():
            with self.subTest(server=name):
                self.assertNotEqual(cfg["command"], "uvx")

    def test_scripts_are_executable_with_a_shebang(self):
        for script in list(PLUGIN.glob("scripts/*.sh")) + list(PLUGIN.glob("hooks/scripts/*.sh")):
            with self.subTest(script=script.name):
                self.assertTrue(os.access(script, os.X_OK))
                self.assertTrue(script.read_text().startswith("#!/usr/bin/env bash"))


if __name__ == "__main__":
    unittest.main()
